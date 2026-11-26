"""Trade with Pat '$50' supply & demand backtest (RULES.md). python bt.py"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
K, FR, ZMAX = 1.2, 3, 100
COST = {"EURUSD": .010, "USDJPY": .010, "GBPUSD": .013, "AUDUSD": .013, "USDCAD": .013, "GBPJPY": .020,
        "XAUUSD": .012, "NAS100": .010, "BTCUSDT": .10}
FX = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "GBPJPY"]


def load(sym, tf):
    if sym == "BTCUSDT":
        d = pd.read_parquet(r"data/crt/data/BTCUSDT_5m.parquet")
        d.index = pd.to_datetime(d.t, unit="ms")
        d = d[["o", "h", "l", "c"]]
    else:
        d = pd.read_parquet(rf"data/orb/data/{sym}_5m.parquet")[["o", "h", "l", "c"]]
    r = d.resample(tf, label="left", closed="left")
    d = pd.DataFrame({"o": r.o.first(), "h": r.h.max(), "l": r.l.min(), "c": r.c.last()}).dropna()
    return d


def run(sym, d, entry="A", tgt_mode="impulse", trend=True, morning=False):
    o, h, l, c = (d[k].to_numpy() for k in "ohlc")
    n = len(c)
    body = np.abs(c - o)
    med = pd.Series(body).rolling(50, min_periods=30).median().shift(1).to_numpy()
    ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
    mins = (ny.hour * 60 + ny.minute).to_numpy()
    # fractal swings, confirmed FR bars later
    sh = np.zeros(n, bool); sl = np.zeros(n, bool)
    for i in range(FR, n - FR):
        w = slice(i - FR, i + FR + 1)
        sh[i] = h[i] == h[w].max()
        sl[i] = l[i] == l[w].min()
    out = []
    shs, sls = [], []          # confirmed swings (index, price)
    busy_until = -1
    i = 60
    pend = []                  # active zones: dict
    while i < n:
        j = i - FR
        if j >= 0 and sh[j]:
            shs.append((j, h[j]))
        if j >= 0 and sl[j]:
            sls.append((j, l[j]))
        # 1) new impulse ending at i (3 big candles i-2..i)
        if len(shs) >= 2 and len(sls) >= 2 and not np.isnan(med[i]):
            for s in (1, -1):
                k0 = i - 2
                if not all(s * (c[k] - o[k]) > 0 and body[k] >= K * med[k] for k in (k0, k0 + 1, i)):
                    continue
                fvg = (l[i] > h[k0]) if s == 1 else (h[i] < l[k0])
                if not fvg:
                    continue
                ref = shs[-1][1] if s == 1 else sls[-1][1]
                if not (s * (c[i] - ref) > 0):
                    continue
                if trend:
                    up = shs[-1][1] > shs[-2][1] and sls[-1][1] > sls[-2][1] and c[i] > sls[-1][1]
                    dn = shs[-1][1] < shs[-2][1] and sls[-1][1] < sls[-2][1] and c[i] < shs[-1][1]
                    if (s == 1 and not up) or (s == -1 and not dn):
                        continue
                ob = None
                for k in range(k0 - 1, max(k0 - 6, -1), -1):
                    if s * (c[k] - o[k]) < 0:
                        ob = k
                        break
                if ob is None:
                    continue
                zl, zh = l[ob], h[ob]
                ext = h[k0:i + 1].max() if s == 1 else l[k0:i + 1].min()
                pend.append(dict(s=s, zl=zl, zh=zh, ext=ext, born=i, touched=False))
        # 2) manage zones / entries (only if flat)
        keep = []
        for z in pend:
            s = z["s"]
            if i <= z["born"] or i - z["born"] > ZMAX:
                if i - z["born"] <= ZMAX:
                    keep.append(z)
                continue
            far, near = (z["zl"], z["zh"]) if s == 1 else (z["zh"], z["zl"])
            if s * (c[i] - far) < 0:                       # closed beyond the zone -> invalid
                continue
            touch = (l[i] <= near) if s == 1 else (h[i] >= near)
            if touch:
                z["touched"] = True
            go = False
            if i > busy_until and (not morning or 420 <= mins[i] < 720):
                if entry == "A":
                    go = touch and s * (c[i] - near) > 0
                else:
                    go = (z["touched"] and s * (c[i] - o[i]) > 0 and s * (c[i - 1] - o[i - 1]) < 0
                          and body[i] > body[i - 1] and s * (c[i] - far) > 0)
            if not go:
                keep.append(z)
                continue
            entry_px = c[i]
            stop = far - s * 0.1 * abs(z["zh"] - z["zl"])
            risk = s * (entry_px - stop)
            if risk <= 0:
                continue
            if tgt_mode == "impulse":
                tgt = z["ext"]
                if s * (tgt - entry_px) < 1.0 * risk:
                    continue
            else:
                tgt = entry_px + s * float(tgt_mode) * risk
            res, x = None, None
            for q in range(i + 1, n):
                if (l[q] <= stop) if s == 1 else (h[q] >= stop):
                    res, x = -1.0, q
                    break
                if (h[q] >= tgt) if s == 1 else (l[q] <= tgt):
                    res, x = s * (tgt - entry_px) / risk, q
                    break
            if res is None:
                continue
            out.append(dict(pair=sym, t=d.index[i], exit=d.index[x], dir=s, entry=entry_px, risk=risk, R=res,
                            net=res - COST[sym] / 100 * entry_px / risk, stop_pct=risk / entry_px * 100))
            busy_until = x
        pend = keep
        i += 1
    return out


def stats(t, col="net"):
    r = t[col]
    w, ls = r[r > 0].sum(), -r[r < 0].sum()
    return dict(n=int(len(r)), win=round((r > 0).mean() * 100, 1) if len(r) else 0, exp=round(r.mean(), 3) if len(r) else 0,
                pf=round(w / ls, 2) if ls else np.nan, sumR=round(r.sum(), 1))


if __name__ == "__main__":
    import sys
    mk = FX + ["XAUUSD", "NAS100", "BTCUSDT"]
    variants = [("MAIN 15m A impulse trend", "15min", {}),
                ("15m B engulfing", "15min", {"entry": "B"}),
                ("15m tgt 1.5R", "15min", {"tgt_mode": "1.5"}),
                ("15m tgt 2R", "15min", {"tgt_mode": "2"}),
                ("15m no trend filter", "15min", {"trend": False}),
                ("15m morning only", "15min", {"morning": True}),
                ("1h A impulse trend", "1h", {})]
    cache, rows = {}, []
    for name, tf, kw in variants:
        allt = []
        for m in mk:
            key = (m, tf)
            if key not in cache:
                cache[key] = load(m, tf)
            allt += run(m, cache[key], **kw)
        t = pd.DataFrame(allt)
        t.to_csv(D / f"trades_{name.split()[0]}_{name.split()[1]}_{'_'.join(name.split()[2:])}.csv".replace(' ', ''), index=False)
        g, a = stats(t, "R"), stats(t)
        per = {m: stats(t[t.pair == m])["exp"] for m in mk if (t.pair == m).any()}
        last = t[pd.to_datetime(t.t) >= "2025-11-01"]
        yrs = t.groupby(pd.to_datetime(t.t).dt.year).net.sum()
        rows.append(dict(variant=name, trades=a["n"], win=a["win"], exp_gross=g["exp"], exp_net=a["exp"], pf_net=a["pf"],
                         mk_pos=f"{sum(v > 0 for v in per.values())}/{len(per)}", yrs_pos=f"{(yrs > 0).sum()}/{len(yrs)}",
                         last12_exp=stats(last)["exp"], stop_pct=round(t.stop_pct.median(), 3)))
        print(name, a, {k: v for k, v in per.items()}, flush=True)
    s = pd.DataFrame(rows)
    s.to_csv(D / "summary.csv", index=False)
    pd.set_option("display.width", 250)
    print(s.to_string(index=False))
