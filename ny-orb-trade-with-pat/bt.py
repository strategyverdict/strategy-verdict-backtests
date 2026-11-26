"""Backtest of the reel's ORB + displacement + demand/FVG pullback strategy (rules in RULES.md)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "GBPJPY"]
COST = {"EURUSD": .010, "USDJPY": .010, "GBPUSD": .013, "AUDUSD": .013, "USDCAD": .013, "GBPJPY": .020, "XAUUSD": .012, "NAS100": .010, "BTCUSDT": .10, "ETHUSDT": .10}
K = 1.2          # "big candle" = body >= K x median body of previous 50 candles


def load(sym):
    d = pd.read_parquet(D / "data" / f"{sym}_5m.parquet")
    d.index = d.index.tz_localize("UTC").tz_convert("America/New_York")
    body = (d.c - d.o).abs()
    d["med"] = body.rolling(50, min_periods=30).median().shift(1)
    d["day"] = d.index.date
    d["mins"] = d.index.hour * 60 + d.index.minute
    return d


def bias_map(d):
    """Step 2 (Pat): Asia 19:00(prev)-02:00 ET, London 02:00-08:00 ET. NY reverses London,
    unless London swept both Asia high and low -> continuation. Returns {date: +1 long only / -1 short only}."""
    ny = d.index
    sess_day = (ny + pd.Timedelta(hours=5)).date            # 19:00 ET belongs to the next trading day
    mins = d["mins"].to_numpy()
    asia = (mins >= 19 * 60) | (mins < 120)
    lond = (mins >= 120) & (mins < 480)
    f = pd.DataFrame({"sd": sess_day, "h": d.h.to_numpy(), "l": d.l.to_numpy(), "o": d.o.to_numpy(),
                      "c": d.c.to_numpy(), "a": asia, "L": lond})
    A = f[f.a].groupby("sd").agg(ah=("h", "max"), al=("l", "min"))
    Lg = f[f.L].groupby("sd").agg(lh=("h", "max"), ll=("l", "min"), lo=("o", "first"), lc=("c", "last"))
    j = A.join(Lg, how="inner")
    ldir = np.sign(j.lc - j.lo)
    both = (j.lh > j.ah) & (j.ll < j.al)
    b = np.where(both, ldir, -ldir)
    return {k: v for k, v in zip(j.index, b) if v != 0}


def run(sym, d, open_min=570, tp=1.5, cutoff=720, close_min=960, session=False):
    out = []
    bias = bias_map(d) if session else None
    for day, g in d.groupby("day", sort=False):
        if session and day not in bias:
            continue
        want = bias[day] if session else 0
        o, h, l, c, med, m = (g[k].to_numpy() for k in ("o", "h", "l", "c", "med", "mins"))
        orb = np.where((m >= open_min) & (m < open_min + 15))[0]
        if len(orb) != 3:
            continue
        hi, lo = h[orb].max(), l[orb].min()
        start = orb[-1] + 1
        n = len(g)
        trade = None
        i = start
        big = lambda k, s: s * (c[k] - o[k]) > 0 and abs(c[k] - o[k]) >= K * med[k]
        while i + 2 < n and m[i] < cutoff and trade is None:
            step = 1
            for s in (1, -1):
                if want and s != want:
                    continue
                if all(big(i + k, s) for k in range(3)) and s * (c[i + 2] - (hi if s == 1 else lo)) > 0:
                    trade = setup(s, i, o, h, l, c, med, m, cutoff, close_min, tp)
                    step = 3                                    # a failed setup: look for the next move
                    break
            i += step
        if trade is not None:
            trade.update(pair=sym, day=day)
            trade["net"] = trade["R"] - COST[sym] / 100 * trade["entry"] / trade["risk"]
            out.append(trade)
    return out


def setup(s, i, o, h, l, c, med, m, cutoff, close_min, tp):
    n = len(c)
    if i == 0:
        return None
    if s == 1:
        z_lo, z_hi = min(l[i - 1], l[i]), o[i]
        top = l[i + 2] if l[i + 2] > h[i] else z_hi           # FVG top if it exists, else zone top
    else:
        z_lo, z_hi = max(h[i - 1], h[i]), o[i]                # for shorts: z_lo is the far edge (above)
        top = h[i + 2] if h[i + 2] < l[i] else z_hi
    if s * (z_hi - z_lo) <= 0:
        return None
    stop = z_lo - s * 0.1 * abs(z_hi - z_lo)
    touched = False
    for j in range(i + 3, n):
        if m[j] >= cutoff:
            return None
        if s * (c[j] - z_lo) < 0:                             # closed beyond the zone -> cancel
            return None
        if (l[j] <= top) if s == 1 else (h[j] >= top):
            touched = True
        if touched and s * (c[j] - o[j]) > 0 and abs(c[j] - o[j]) >= K * med[j]:
            entry = c[j]
            risk = s * (entry - stop)
            if risk <= 0:
                return None
            tgt = entry + s * tp * risk
            for k in range(j + 1, n):
                if (l[k] <= stop) if s == 1 else (h[k] >= stop):
                    return dict(dir=s, entry=entry, risk=risk, R=-1.0)
                if (h[k] >= tgt) if s == 1 else (l[k] <= tgt):
                    return dict(dir=s, entry=entry, risk=risk, R=tp)
                if m[k] >= close_min:
                    return dict(dir=s, entry=entry, risk=risk, R=s * (c[k] - entry) / risk)
            return dict(dir=s, entry=entry, risk=risk, R=s * (c[-1] - entry) / risk)
    return None


def stats(t, col="net"):
    r = t[col]
    w = r[r > 0].sum()
    ls = -r[r < 0].sum()
    return dict(n=len(r), win=round((r > 0).mean() * 100, 1), exp=round(r.mean(), 3),
                pf=round(w / ls, 2) if ls else np.nan, sumR=round(r.sum(), 1))


def eq(t, risk=0.01):
    e = (1 + risk * t.sort_values("day")["net"]).cumprod()
    dd = (e / e.cummax() - 1).min()
    return round((e.iloc[-1] - 1) * 100, 1), round(dd * 100, 1)


if __name__ == "__main__":
    data = {p: load(p) for p in PAIRS}
    rows = []
    variants = [("09:30 ET, 1.5R (main)", {}), ("09:30 ET, 2R", {"tp": 2}),
                ("08:00 ET, 1.5R", {"open_min": 480}), ("08:00 ET, 2R", {"open_min": 480, "tp": 2})]
    if "--session" in sys.argv:
        variants = [(n.replace(" (main)", "") + " + session", {**k, "session": True}) for n, k in variants]
    for name, kw in variants:
        t = pd.DataFrame([x for p in PAIRS for x in run(p, data[p], **kw)])
        t["day"] = pd.to_datetime(t.day)
        tag = name.split(',')[0].replace(':', '') + ("_session" if kw.get("session") else "")
        t.to_csv(D / f"trades_{tag}_{kw.get('tp', 1.5)}R.csv", index=False)
        t2 = t.copy()
        t2["net"] = t2.R - 2 * (t2.R - t2.net)
        last = t[t.day >= "2025-11-01"]
        g = stats(t, "R")
        a = stats(t)
        pos = sum(stats(t[t.pair == p])["exp"] > 0 for p in PAIRS)
        rows.append(dict(variant=name, trades=a["n"], win=a["win"], exp_gross=g["exp"], exp_net=a["exp"],
                         pf_net=a["pf"], exp_x2cost=stats(t2)["exp"], pairs_pos=f"{pos}/6",
                         last12_n=len(last), last12_win=stats(last)["win"], last12_exp=stats(last)["exp"],
                         ret_1pct_last12=eq(last)[0], dd_1pct_last12=eq(last)[1]))
        print(name, flush=True)
        print(pd.DataFrame({p: stats(t[t.pair == p]) for p in PAIRS}).T.to_string(), flush=True)
        print(t.groupby(t.day.dt.year).net.agg(["count", "mean", "sum"]).round(3).T.to_string(), "\n", flush=True)
    s = pd.DataFrame(rows)
    s.to_csv(D / ("summary_session.csv" if "--session" in sys.argv else "summary.csv"), index=False)
    print(s.to_string(index=False))
