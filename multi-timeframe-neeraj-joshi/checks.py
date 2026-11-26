"""Robustness checks for Neeraj MTF. python checks.py"""
import json

import numpy as np
import pandas as pd

import bt

O = bt.OUT

if __name__ == "__main__":
    m = pd.read_csv(O / "tr_main.csv", parse_dates=["t"]).sort_values("t")
    c = {}
    # bootstrap CI of gross & net mean
    rng = np.random.default_rng(0)
    bs = [rng.choice(m.rg.to_numpy(), len(m)).mean() for _ in range(2000)]
    c["gross_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    bs = [rng.choice(m.rn.to_numpy(), len(m)).mean() for _ in range(2000)]
    c["net_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    # random direction, same entries/stops
    rand = []
    for s in range(60):
        r = bt.run(dict(bt.BASE, rand=True, seed=s))
        rand.append(r.rg.mean())
        print("rand", s, round(rand[-1], 4), flush=True)
    rand = np.array(rand)
    np.save(O / "rand.npy", rand)
    c["rand_mean"] = float(rand.mean()); c["beats_rand_pct"] = float((rand < m.rg.mean()).mean() * 100)
    # heatmap: bias timeframe x target
    hm = {}
    for tfb in ("none", "1h", "4h", "1D"):
        for rr in (1, 2, 3):
            P = dict(bt.BASE, tp=float(rr))
            if tfb == "none":
                P["bias"] = "none"
            else:
                P["tfb"] = tfb
            r = bt.run(P)
            hm[f"{tfb}_{rr}"] = [round(r.rg.mean(), 3), round(r.rn.mean(), 3), len(r)]
            print("hm", tfb, rr, hm[f"{tfb}_{rr}"], flush=True)
    c["heatmap"] = hm
    # years
    c["years"] = {int(y): [len(g), round(g.rg.mean(), 3), round(g.rn.mean(), 3)] for y, g in m.groupby(m.t.dt.year)}
    w = (m.rg > 0).to_numpy()
    st = mx = 0
    for x in w:
        st = 0 if x else st + 1; mx = max(mx, st)
    c["max_loss_streak"] = mx
    # Monte Carlo: 1% risk, one year of trades on BTC+ETH+GOLD+NAS (his markets)
    sub = m[m.mkt.isin(["BTC", "ETH", "GOLD", "NAS"])]
    per_yr = int(len(sub) / sub.t.dt.year.nunique())
    x0 = sub.rn.to_numpy()
    fin, paths = [], []
    for i in range(5000):
        eq = np.cumprod(1 + 0.01 * rng.choice(x0, per_yr))
        fin.append(eq[-1] - 1)
        if i < 20:
            paths.append([round(float(v), 4) for v in eq[:: max(1, per_yr // 120)]])
    fin = np.array(fin)
    c["mc_trades_per_year"] = per_yr; c["mc_p_loss"] = float((fin < 0).mean()); c["mc_median"] = float(np.median(fin))
    c["mc_p5"] = float(np.percentile(fin, 5)); c["mc_p95"] = float(np.percentile(fin, 95))
    c["mc_paths"] = paths
    json.dump(c, open(O / "checks.json", "w"))
    print({k: v for k, v in c.items() if k not in ("mc_paths",)})
