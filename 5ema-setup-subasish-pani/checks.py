"""Robustness checks for 5 EMA. python checks.py"""
import json

import numpy as np
import pandas as pd

import bt

O = bt.OUT

if __name__ == "__main__":
    m = pd.read_csv(O / "tr_main.csv", parse_dates=["t"]).sort_values("t")
    c = {}
    # 1. random direction on same entries/stops (200 seeds), gross mean
    rand = []
    for s in range(100):
        r = bt.run(dict(bt.BASE, rand=True, seed=s))
        rand.append(r.rg.mean())
    rand = np.array(rand)
    np.save(O / "rand.npy", rand)
    c["rand_mean"] = float(rand.mean()); c["beats_rand_pct"] = float((rand < m.rg.mean()).mean() * 100)
    print("rand", c["rand_mean"], c["beats_rand_pct"], flush=True)
    # 2. heatmap EMA period x RR, gross R/trade all markets
    hm = {}
    for e in (3, 5, 8, 13, 20):
        for rr in (1, 2, 3, 4, 5):
            r = bt.run(dict(bt.BASE, ema=e, tp=float(rr)))
            hm[f"{e}_{rr}"] = [round(r.rg.mean(), 3), round(r.rn.mean(), 3), len(r)]
            print("hm", e, rr, hm[f"{e}_{rr}"], flush=True)
    c["heatmap"] = hm
    # 3. streaks, win rate per year
    w = (m.rg > 0).to_numpy()
    st, mx = 0, 0
    for x in w:
        st = 0 if x else st + 1; mx = max(mx, st)
    c["max_loss_streak"] = mx
    c["win_by_year"] = {int(y): round((g.rg > 0).mean() * 100, 1) for y, g in m.groupby(m.t.dt.year)}
    # 4. Monte Carlo: 1% risk per trade, resample net R of NAS (index proxy) trades, 1 year = trades/yr
    nas = m[m.mkt == "NAS"].rn.to_numpy()
    per_yr = int(len(nas) / m[m.mkt == "NAS"].t.dt.year.nunique())
    rng = np.random.default_rng(1)
    fin, paths = [], []
    for i in range(5000):
        x = rng.choice(nas, per_yr)
        eq = np.cumprod(1 + 0.01 * x)
        fin.append(eq[-1] - 1)
        if i < 20:
            paths.append([round(float(v), 4) for v in eq[:: max(1, per_yr // 150)]])
    fin = np.array(fin)
    c["mc_nas_trades_per_year"] = per_yr; c["mc_p_loss"] = float((fin < 0).mean()); c["mc_median"] = float(np.median(fin))
    c["mc_paths"] = paths
    # 5. index-only gross with zero cost
    c["nas_gross"] = float(m[m.mkt == "NAS"].rg.mean()); c["nas_win"] = float((m[m.mkt == "NAS"].rg > 0).mean() * 100)
    json.dump(c, open(O / "checks.json", "w"))
    print({k: v for k, v in c.items() if k not in ("heatmap", "mc_paths")})

