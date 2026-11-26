"""Extra proof for the video (same style as the CRT/5 EMA videos):
1) heatmap: target RR (1, 1.5, 2, 3) x stop rule (tip $5-10, fixed $5/$8/$10) -> PF over all 7 years
2) Monte Carlo: 1000 bootstrapped years of main-rule trades, account 100, 1 part risk per trade."""
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

import gvp as G

D = Path(__file__).resolve().parent
m1, m5 = G.load()
LV = pickle.loads((D / "data" / "levels.pkl").read_bytes())["A"]
rows = []
for sm in ("tip", "fixed5", "fixed8", "fixed10"):
    for rr in (1.0, 1.5, 2.0, 3.0):
        t = G.simulate(m1, m5, LV, rr=rr, stop_mode=sm, cost=0.30)
        s = G.stats(t)
        rows.append(dict(stop=sm, rr=rr, **s))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(D / "heatmap.csv", index=False)

t = pd.read_csv(D / "trades_main_hold.csv")
years = (pd.to_datetime(t.day).max() - pd.to_datetime(t.day).min()).days / 365.25
per_year = int(len(t) / years)
rng = np.random.default_rng(7)
paths = np.array([100 * np.cumprod(1 + 0.01 * rng.choice(t.R.values, per_year, replace=True)) for _ in range(1000)])
np.save(D / "mc_paths.npy", paths)
f = paths[:, -1]
print(f"MC trades/yr {per_year} | median {np.median(f):.1f} | best {f.max():.1f} | worst {f.min():.1f} | "
      f"ended above 100: {(f > 100).sum()} of 1000")
