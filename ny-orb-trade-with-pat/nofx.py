"""Addendum 3: reel version + session-rule check on BTC, ETH, Gold (no forex). PAT-EXACT runs via pat.py separately."""
import numpy as np
import pandas as pd

import bt

MK = ["BTCUSDT", "ETHUSDT", "XAUUSD"]
data = {m: bt.load(m) for m in MK}

# reel version: 9:30 ET range, 1.5R, no session filter
t = pd.DataFrame([x for m in MK for x in bt.run(m, data[m])])
t["day"] = pd.to_datetime(t.day)
t.to_csv(bt.D / "nofx_reel_trades.csv", index=False)
print("REEL VERSION", bt.stats(t), "gross", bt.stats(t, "R"))
for m in MK:
    print("  ", m, bt.stats(t[t.pair == m]))
print("  years", t.groupby(t.day.dt.year).net.sum().round(1).to_dict())
last = t[t.day >= "2025-10-01"]
print("  last12", bt.stats(last), "ret1pct", bt.eq(last))

# session rule: does NY reverse London?
res = []
for m in MK:
    d = data[m]
    mm = d.mins
    L = d[(mm >= 120) & (mm < 480)].groupby("day").agg(o=("o", "first"), c=("c", "last"))
    N = d[(mm >= 570) & (mm < 960)].groupby("day").agg(o=("o", "first"), c=("c", "last"))
    j = L.join(N, how="inner", lsuffix="L", rsuffix="N")
    a, b = np.sign(j.cL - j.oL), np.sign(j.cN - j.oN)
    k = (a != 0) & (b != 0)
    res.append((m, round((a[k] != b[k]).mean() * 100, 1), int(k.sum())))
print("SESSION REVERSAL", res, "avg", round(np.mean([r[1] for r in res]), 1), "days", sum(r[2] for r in res))
