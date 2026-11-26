"""Robustness for L4 (his full strategy): bootstrap CI, random-entry percentile (200 reps), Monte Carlo at 1% risk, heatmap."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import bt

OUT = bt.OUT
m = pd.read_csv(OUT / "tr_L4_ma200.csv", parse_dates=["t"])
res = {}

# 1) bootstrap CI of mean net R
rng = np.random.default_rng(1)
bs = np.array([rng.choice(m.rn.values, len(m)).mean() for _ in range(10000)])
res["boot"] = dict(mean=round(m.rn.mean(), 3), lo=round(np.percentile(bs, 2.5), 3), hi=round(np.percentile(bs, 97.5), 3), p_pos=round((bs > 0).mean(), 3))


# 2) random-entry control: same market, same count, random bar & direction, same stop% and tpR, same costs (crypto/gold)
def rand_rep(seed):
    rg = np.random.default_rng(seed)
    out = []
    for mk, g in m.groupby("mkt"):
        d = DATA[mk]
        h, l, c = d
        n = len(c)
        for sp, tpR in zip(g.stop_pct.values, g.tpR.values):
            i = rg.integers(500, n - 600)
            dr = rg.choice([-1, 1]); e = c[i]; rp = e * sp / 100
            sl, tp = e - dr * rp, e + dr * tpR * rp
            r = None
            for k in range(i + 1, i + 500):
                if (l[k] <= sl) if dr == 1 else (h[k] >= sl):
                    r = -1.0; ex = "sl"; break
                if (h[k] >= tp) if dr == 1 else (l[k] <= tp):
                    r = tpR; ex = "tp"; break
            if r is None:
                r = dr * (c[k] - e) / rp; ex = "time"
            fee = (0.0007 * e + (0.0002 if ex == "tp" else 0.001) * e) / rp if mk != "GOLD" else 0.0004 * e / rp
            out.append(r - fee)
    return float(np.mean(out))


def init():
    global DATA
    DATA = {mk: tuple(bt.load(mk)[k].to_numpy(float) for k in "hlc") for mk in m.mkt.unique()}


if __name__ == "__main__":
    rr = np.load(OUT / "random_means.npy")
    res["random"] = dict(mean=round(rr.mean(), 3), p95=round(np.percentile(rr, 95), 3), beat_pct=round((rr < m.rn.mean()).mean() * 100, 1))
    np.save(OUT / "random_means.npy", rr)

    # 3) Monte Carlo at 1% risk: reshuffle trade order 10k times
    R = m.rn.values
    fin, dd = [], []
    for _ in range(10000):
        eq = np.cumprod(1 + 0.01 * rng.choice(R, len(R)))
        fin.append(eq[-1] - 1); dd.append((eq / np.maximum.accumulate(eq) - 1).min())
    fin, dd = np.array(fin), np.array(dd)
    res["mc"] = dict(final_med=round(np.median(fin) * 100, 1), final_p5=round(np.percentile(fin, 5) * 100, 1), final_p95=round(np.percentile(fin, 95) * 100, 1),
                     dd_med=round(np.median(dd) * 100, 1), dd_p95=round(np.percentile(dd, 5) * 100, 1), p_loss=round((fin < 0).mean(), 3))
    np.save(OUT / "mc_final.npy", fin); np.save(OUT / "mc_dd.npy", dd)
    yrs = (m.t.max() - m.t.min()).days / 365
    res["per_year_trades"] = round(len(m) / yrs, 1)
    res["by_year"] = m.groupby(m.t.dt.year).rn.agg(["size", "mean", "sum"]).round(3).reset_index().values.tolist()
    res["by_mkt"] = m.groupby("mkt").rn.agg(["size", "mean", "sum"]).round(3).reset_index().values.tolist()
    res["long_short"] = m.groupby("dir").rn.agg(["size", "mean"]).round(3).reset_index().values.tolist()
    res["first_half_vs_second"] = [round(m[m.t < "2024-06-01"].rn.mean(), 3), round(m[m.t >= "2024-06-01"].rn.mean(), 3)]
    print(json.dumps(res, indent=1, default=str))
    json.dump(res, open(OUT / "checks.json", "w"), indent=1, default=str)

    # 4) heatmap: window x target
    rows = []
    for win in (24, 48, 96, 192):
        for tp in ("ma200", 1.0, 1.5, 2.0, 3.0):
            df = bt.run(dict(bt.BASE, win=win, tp=tp))
            s = bt.summ(df); rows.append(dict(W=win, TP=str(tp), **s)); print(win, tp, s, flush=True)
    for lb in (3, 8):
        df = bt.run(dict(bt.BASE, lbl=lb, lbr=lb)); s = bt.summ(df); rows.append(dict(W=96, TP=f"ma200_piv{lb}", **s)); print(lb, s, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "heatmap.csv", index=False)
