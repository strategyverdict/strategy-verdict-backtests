"""Run the pre-registered audit. Step 1 (default): DEV + VAL for main rule and variants, random control on DEV+VAL.
Step 2 (python run.py hold): unseal HOLD only if rules 1-2 passed for the MAIN rule."""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import gvp as G

D = Path(__file__).resolve().parent
cache = D / "data" / "levels.pkl"
m1, m5 = G.load()
if cache.exists():
    LV = pickle.loads(cache.read_bytes())
else:
    LV = {"A": G.levels(m1), "B": G.levels(m1, prev_day=True)}
    cache.write_bytes(pickle.dumps(LV))
print("days with levels:", len(LV["A"]), "| data", m5.utc.min(), "->", m5.utc.max())

hold = sys.argv[1:] == ["hold"]
names = ["DEV", "VAL"] + (["HOLD"] if hold else [])
rows = []
variants = [("MAIN A tip 1:1.5 cost.30", "A", 1.5, "tip", 0.30), ("A tip 1:1.5 cost0", "A", 1.5, "tip", 0.0),
            ("A tip 1:2", "A", 2.0, "tip", 0.30), ("A tip 1:3", "A", 3.0, "tip", 0.30),
            ("A fixed8 1:1.5", "A", 1.5, "fixed8", 0.30), ("B tip 1:1.5", "B", 1.5, "tip", 0.30)]
main_tr = None
for label, lvk, rr, sm, cost in variants:
    t = G.simulate(m1, m5, LV[lvk], rr=rr, stop_mode=sm, cost=cost)
    if label.startswith("MAIN"):
        main_tr = t
        t.to_csv(D / ("trades_main_hold.csv" if hold else "trades_main_devval.csv"), index=False)
    for nm in names:
        s = G.stats(G.split(t, nm))
        rows.append(dict(variant=label, split=nm, **s))
res = pd.DataFrame(rows)
print(res.to_string(index=False))

if not hold:
    # random control on DEV+VAL: same days & directions & count, entry = random 5m bar after 10:30 UTC
    dv = pd.concat([G.split(main_tr, "DEV"), G.split(main_tr, "VAL")])
    plan = {d: list(g.dir.values) for d, g in dv.groupby("day")}
    rng = np.random.default_rng(7)
    tot = []
    for rep in range(200):
        def fn(day, g, s0, plan=plan):
            if day not in plan:
                return []
            k = len(plan[day])
            idx = sorted(rng.choice(np.arange(s0 + 1, len(g) - 1), size=min(k, len(g) - s0 - 2), replace=False))
            return [(int(i), int(dd)) for i, dd in zip(idx, plan[day])]
        rt = G.simulate(m1, m5, {d: LV["A"][d] for d in plan}, rr=1.5, stop_mode="tip", cost=0.30, entry_fn=fn)
        tot.append(rt.R.sum())
        if rep % 20 == 0:
            print("random rep", rep, round(rt.R.sum(), 1), flush=True)
    tot = np.array(tot)
    print(f"RANDOM CONTROL DEV+VAL: main total R {dv.R.sum():.1f} | random p50 {np.median(tot):.1f} p95 {np.percentile(tot, 95):.1f} "
          f"| main beats {100 * (dv.R.sum() > tot).mean():.0f}% of random runs")
res.to_csv(D / ("results_hold.csv" if hold else "results_devval.csv"), index=False)
