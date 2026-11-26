"""Gold Morning Star backtest (RULES.md). Signals on 1h; intrabar order from 5m when available."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
COST = 0.012 / 100          # round trip, fraction of price
SWAP = 0.0015 / 100         # per day held


def load_1h(src):
    if src == "duka":
        d = pd.read_parquet(r"data/forex/data/XAUUSD_1h.parquet")[["o", "h", "l", "c"]]
    else:
        m = pd.read_parquet(r"data/orb/data/XAUUSD_5m.parquet")
        r = m.resample("1h", label="left", closed="left")
        d = pd.DataFrame({"o": r.o.first(), "h": r.h.max(), "l": r.l.min(), "c": r.c.last()}).dropna()
    return d


M5 = None


def first_hit(t0, t1, s, stop, tgt):
    """Which of stop/target is hit first inside the 1h candle starting at t0, using 5m data. None if unknown."""
    if M5 is None:
        return None
    seg = M5.loc[t0:t1 - pd.Timedelta(minutes=5)]
    if seg.empty:
        return None
    for _, r in seg.iterrows():
        hs = r.l <= stop if s == 1 else r.h >= stop
        ht = r.h >= tgt if s == 1 else r.l <= tgt
        if hs and ht:
            return "stop"
        if hs:
            return "stop"
        if ht:
            return "tgt"
    return None


def entry_bar(t0, s, trig, stop, tgt):
    """Inside the entry hour (5m): first 5m bar crossing the trigger, then stop/target after that.
    Returns 'stop', 'tgt', 'none' (no exit this hour), or None if no 5m data."""
    if M5 is None:
        return None
    seg = M5.loc[t0:t0 + pd.Timedelta(minutes=55)]
    if seg.empty:
        return None
    live = False
    for _, r in seg.iterrows():
        if not live:
            if (r.h > trig) if s == 1 else (r.l < trig):
                live = True
                # same 5m bar: only count the stop if the bar closed beyond it (conservative but not absurd)
                if (r.c <= stop) if s == 1 else (r.c >= stop):
                    return "stop"
                if (r.h >= tgt) if s == 1 else (r.l <= tgt):
                    return "tgt" if ((r.c >= tgt) if s == 1 else (r.c <= tgt)) else "none"
            continue
        hs = r.l <= stop if s == 1 else r.h >= stop
        ht = r.h >= tgt if s == 1 else r.l <= tgt
        if hs:
            return "stop"
        if ht:
            return "tgt"
    return "none"


def run(d, ma="sma", small=0.5, valid=1, rr=2.0, tie="stop"):
    o, h, l, c = (d[k].to_numpy() for k in "ohlc")
    t = d.index
    if ma == "sma":
        m14, m200 = d.c.rolling(14).mean().to_numpy(), d.c.rolling(200).mean().to_numpy()
    else:
        m14, m200 = d.c.ewm(span=14, adjust=False).mean().to_numpy(), d.c.ewm(span=200, adjust=False).mean().to_numpy()
    body = np.abs(c - o)
    out, i, n = [], 202, len(c)
    while i < n - 1:
        k = i                                    # candle 3 index
        s = 0
        b1, b2 = body[k - 2], body[k - 1]
        if b1 > 0 and b2 <= small * b1:
            mid1 = (o[k - 2] + c[k - 2]) / 2
            if c[k - 2] < o[k - 2] and c[k] > o[k] and c[k] > mid1 and c[k] > m14[k] and c[k] > m200[k]:
                s = 1
            elif c[k - 2] > o[k - 2] and c[k] < o[k] and c[k] < mid1 and c[k] < m14[k] and c[k] < m200[k]:
                s = -1
        if s == 0:
            i += 1
            continue
        trig = h[k] if s == 1 else l[k]
        stop = l[k - 2:k + 1].min() if s == 1 else h[k - 2:k + 1].max()
        # wait for the trigger
        e = None
        for j in range(k + 1, min(k + 1 + valid, n)):
            if (h[j] > trig) if s == 1 else (l[j] < trig):
                entry = max(o[j], trig) if s == 1 else min(o[j], trig)
                e = j
                break
        if e is None:
            i += 1
            continue
        risk = s * (entry - stop)
        if risk <= 0:
            i += 1
            continue
        tgt = entry + s * rr * risk
        res, x = None, None
        for j in range(e, n):
            lo_hit = (l[j] <= stop) if s == 1 else (h[j] >= stop)
            hi_hit = (h[j] >= tgt) if s == 1 else (l[j] <= tgt)
            if j == e:                           # entry candle: only moves AFTER the trigger count
                if lo_hit or hi_hit:
                    w = entry_bar(t[j], s, trig, stop, tgt)
                    if w is None:                # no 5m data (pre-2019): stop first if touched (conservative)
                        res = "stop" if lo_hit else ("tgt" if hi_hit and c[j] * s >= tgt * s else None)
                    elif w != "none":
                        res = w
            elif lo_hit and hi_hit:
                res = first_hit(t[j], t[j] + pd.Timedelta(hours=1), s, stop, tgt) or tie
            elif lo_hit:
                res = "stop"
            elif hi_hit:
                res = "tgt"
            if res:
                x = j
                break
        if res is None:
            break
        R = rr if res == "tgt" else -1.0
        days = (t[x] - t[e]).total_seconds() / 86400
        cost_R = (COST * entry + SWAP * entry * days) / risk
        out.append(dict(t=t[e], exit=t[x], dir=s, entry=entry, stop=stop, risk=risk, R=R, net=R - cost_R,
                        net0=R, net2=R - 2 * cost_R, stop_pct=risk / entry * 100))
        i = x + 1
    return pd.DataFrame(out)


def stats(t, col="net"):
    r = t[col]
    w, ls = r[r > 0].sum(), -r[r < 0].sum()
    return dict(n=len(r), win=round((r > 0).mean() * 100, 1), exp=round(r.mean(), 3),
                pf=round(w / ls, 2) if ls else np.nan)


def eq(t, risk=0.01, col="net"):
    e = (1 + risk * t[col]).cumprod()
    return round((e.iloc[-1] - 1) * 100, 1), round(((e / e.cummax()) - 1).min() * 100, 1)


if __name__ == "__main__":
    rows = []
    globals()["M5"] = pd.read_parquet(r"data/orb/data/XAUUSD_5m.parquet")[["o", "h", "l", "c"]]
    for src in ("duka", "hist"):
        d = load_1h(src)
        variants = [("MAIN sma, small50, next1", {}), ("ema", {"ma": "ema"}), ("small33", {"small": 0.33}),
                    ("trigger valid 3", {"valid": 3}), ("tie=target first", {"tie": "tgt"})]
        for name, kw in variants:
            t = run(d, **kw)
            t.to_csv(D / f"trades_{src}_{name.split()[0]}.csv", index=False)
            for win, a in (("last 5y", "2021-11-01"), ("all", "2000-01-01")):
                x = t[t.t >= a]
                s0, s1, s2 = stats(x, "net0"), stats(x), stats(x, "net2")
                ret, dd = eq(x)
                yrs = x.groupby(x.t.dt.year).net.sum()
                rows.append(dict(src=src, variant=name, window=win, trades=s1["n"], win=s1["win"], exp_0cost=s0["exp"],
                                 exp_net=s1["exp"], pf_net=s1["pf"], exp_x2=s2["exp"], ret_1pct=ret, maxdd_1pct=dd,
                                 yrs_pos=f"{(yrs > 0).sum()}/{len(yrs)}", stop_pct=round(x.stop_pct.median(), 2)))
            print(src, name, "done", flush=True)
    s = pd.DataFrame(rows)
    s.to_csv(D / "summary.csv", index=False)
    pd.set_option("display.width", 250)
    print(s.to_string(index=False))
