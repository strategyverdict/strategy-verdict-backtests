"""Same random control as run.py (seed 7, 200 runs, DEV+VAL days/directions), but saves every run's total R for the video."""
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

import gvp as G

D = Path(__file__).resolve().parent
m1, m5 = G.load()
LV = pickle.loads((D / "data" / "levels.pkl").read_bytes())["A"]
t = pd.read_csv(D / "trades_main_devval.csv")
dv = pd.concat([G.split(t, "DEV"), G.split(t, "VAL")])
plan = {pd.Timestamp(d).date(): list(g.dir.values) for d, g in dv.groupby("day")}
rng = np.random.default_rng(7)
tot = []
for rep in range(200):
    def fn(day, g, s0):
        if day not in plan:
            return []
        k = len(plan[day])
        idx = sorted(rng.choice(np.arange(s0 + 1, len(g) - 1), size=min(k, len(g) - s0 - 2), replace=False))
        return [(int(i), int(dd)) for i, dd in zip(idx, plan[day])]
    rt = G.simulate(m1, m5, {d: LV[d] for d in plan if d in LV}, rr=1.5, stop_mode="tip", cost=0.30, entry_fn=fn)
    tot.append(rt.R.sum())
np.save(D / "random_totals.npy", np.array(tot))
print("main", round(dv.R.sum(), 1), "random median", round(np.median(tot), 1), "p95", round(np.percentile(tot, 95), 1),
      "beats", round(100 * (dv.R.sum() > np.array(tot)).mean()))
