"""Fast checks: random-direction from log (seeds done), market x year heatmap, Monte Carlo, bootstrap."""
import json
import re

import numpy as np
import pandas as pd

O = r"data/mtf/out"
m = pd.read_csv(f"{O}\\tr_main.csv", parse_dates=["t"]).sort_values("t")
c = {}
rand = np.loadtxt(f"{O}\\rand.txt")
np.save(f"{O}\\rand.npy", rand)
c["rand_n"] = len(rand); c["rand_mean"] = float(rand.mean()); c["ours_gross"] = float(m.rg.mean())
c["beats_rand_pct"] = float((rand < m.rg.mean()).mean() * 100)
rng = np.random.default_rng(0)
bs = [rng.choice(m.rg.to_numpy(), len(m)).mean() for _ in range(2000)]
c["gross_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
hm = m.groupby(["mkt", m.t.dt.year]).rn.mean().unstack()
c["heat_mkts"] = list(hm.index); c["heat_years"] = [int(y) for y in hm.columns]
c["heat"] = [[None if pd.isna(v) else round(float(v), 3) for v in row] for row in hm.to_numpy()]
cells = hm.to_numpy().ravel(); cells = cells[~np.isnan(cells)]
c["heat_cells"] = int(len(cells)); c["heat_up"] = int((cells > 0).sum())
w = (m.rg > 0).to_numpy(); st = mx = 0
for x in w:
    st = 0 if x else st + 1; mx = max(mx, st)
c["max_loss_streak"] = mx
c["loss_share"] = float((m.rg <= 0).mean())
sub = m[m.mkt.isin(["BTC", "ETH", "GOLD", "NAS"])]
per_yr = int(len(sub) / 5)
x0 = sub.rn.to_numpy()
fin, paths = [], []
for i in range(5000):
    eq = np.cumprod(1 + 0.01 * rng.choice(x0, per_yr))
    fin.append(eq[-1] - 1)
    if i < 20:
        paths.append([round(float(v), 4) for v in eq[:: max(1, per_yr // 120)]])
fin = np.array(fin)
c.update(mc_trades_per_year=per_yr, mc_p_loss=float((fin < 0).mean()), mc_median=float(np.median(fin)), mc_paths=paths)
json.dump(c, open(f"{O}\\checks.json", "w"))
print({k: v for k, v in c.items() if k not in ("mc_paths", "heat")})
