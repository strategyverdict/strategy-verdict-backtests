"""Breakdowns + random-entry control for P4 main."""
import numpy as np
import pandas as pd

import bt

m = pd.read_csv(bt.OUT / "trades_main.csv", parse_dates=["t", "t1"])
print("MAIN", bt.summ(m))
print("SOL only", bt.summ(m[m.coin == "SOL"]))
print("SOL his-style (sl_poi2)", bt.summ(pd.read_csv(bt.OUT / "trades_sl_poi2.csv", parse_dates=["t", "t1"]).query("coin=='SOL'")))
print("After video (>=2025-03-08)", bt.summ(m[m.t >= "2025-03-08"]))
print("Long", bt.summ(m[m.dir == 1]), "\nShort", bt.summ(m[m.dir == -1]))
print("\nBy year:\n", m.groupby(m.t.dt.year).agg(n=("rn", "size"), gross=("rg", "mean"), net=("rn", "mean"), tot=("rn", "sum")).round(3))
print("\nBy coin:\n", m.groupby("coin").agg(n=("rn", "size"), gross=("rg", "mean"), net=("rn", "mean"), tot=("rn", "sum")).round(3).sort_values("net"))
print("\nWin types: full SL", (m.rg <= -0.99).mean().round(3), " TP1 then BE", ((m.rg > 0.4) & (m.rg < 0.6)).mean().round(3),
      " TP1+TP2", (m.rg > 1.4).mean().round(3))
# trades per month, $ at 1% risk on $10k
mon = m.groupby(m.t.dt.to_period("M")).rn.sum()
print("\nper-month R: mean", mon.mean().round(2), "months positive", (mon > 0).sum(), "/", len(mon))

# random-entry control: same coins, same count per coin, random bar & direction, same SL distance (stop_pct) and TP plan
rng = np.random.default_rng(7)
ctrl = []
for coin, g in m.groupby("coin"):
    d = bt.load(coin, "15m")
    h, l, c = d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy()
    for _ in range(3):
        idx = rng.integers(100, len(d) - 3000, len(g))
        for i, sp, dr in zip(idx, g.stop_pct.to_numpy(), rng.choice([-1, 1], len(g))):
            e = c[i]; rp = e * sp / 100; sl = e - dr * rp; tp1 = e + dr * rp; tp2 = e + 2 * dr * rp
            res, half = None, False
            for k in range(i + 1, i + 3000):
                adv = l[k] if dr == 1 else h[k]; fav = h[k] if dr == 1 else l[k]
                if not half:
                    if (adv <= sl) if dr == 1 else (adv >= sl):
                        res = -1.0; break
                    if (fav >= tp1) if dr == 1 else (fav <= tp1):
                        half = True; sl = e
                        if (fav >= tp2) if dr == 1 else (fav <= tp2):
                            res = 1.5; break
                else:
                    if (adv <= sl) if dr == 1 else (adv >= sl):
                        res = 0.5; break
                    if (fav >= tp2) if dr == 1 else (fav <= tp2):
                        res = 1.5; break
            if res is not None:
                cost = (0.0007 + (0.0002 if res > 0 else 0.001)) * 100 / sp
                ctrl.append((res, res - cost))
ctrl = np.array(ctrl)
print("\nRANDOM-ENTRY control: n", len(ctrl), "gross", ctrl[:, 0].mean().round(3), "net", ctrl[:, 1].mean().round(3))

# chart data
mm = m.sort_values("t1")
pd.DataFrame(dict(t=mm.t1, cum_gross=mm.rg.cumsum(), cum_net=mm.rn.cumsum())).iloc[::10].to_csv(bt.OUT / "cum_main.csv", index=False)
