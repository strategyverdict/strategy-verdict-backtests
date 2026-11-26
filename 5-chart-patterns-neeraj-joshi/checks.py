import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import bt

OUT = bt.OUT
res = {}
m = pd.read_csv(OUT / "tr_1h_close.csv", parse_dates=["t"])


def boot(x, n=5000):
    r = np.random.default_rng(1)
    b = np.array([r.choice(x, len(x)).mean() for _ in range(n)])
    return [round(x.mean(), 3), round(np.percentile(b, 2.5), 3), round(np.percentile(b, 97.5), 3)]


res["boot_main"] = boot(m.rn.values)
res["boot_pat"] = {p: boot(g.rn.values) for p, g in m.groupby("pat")}
for nm in ("tr_4h_close.csv", "tr_4h_retest.csv"):
    x = pd.read_csv(OUT / nm)
    res["boot_rect_" + nm] = boot(x[x.pat == "rectangle"].rn.values)
res["by_year"] = m.groupby(m.t.dt.year).rn.agg(["size", "mean", "sum"]).round(3).reset_index().values.tolist()
res["by_pat"] = m.groupby("pat").agg(n=("rn", "size"), win=("rn", lambda v: round((v > 0).mean() * 100, 1)), g=("rg", "mean"),
                                     net=("rn", "mean")).round(3).reset_index().values.tolist()
res["by_mkt"] = m.groupby("mkt").rn.agg(["size", "mean", "sum"]).round(3).reset_index().values.tolist()


def rrep(seed):
    rg = np.random.default_rng(seed)
    out = []
    for mk, g in m.groupby("mkt"):
        h, l, c = DATA[mk]
        n = len(c)
        for sp, tR in zip(g.stop_pct.values, g.tgtR.values):
            i = rg.integers(300, n - 400); dr = rg.choice([-1, 1]); e = c[i]; rp = e * sp / 100
            sl, tp = e - dr * rp, e + dr * tR * rp
            r = None
            for k in range(i + 1, i + 300):
                if (l[k] <= sl) if dr == 1 else (h[k] >= sl):
                    r, ex = -1.0, "sl"; break
                if (h[k] >= tp) if dr == 1 else (l[k] <= tp):
                    r, ex = tR, "tp"; break
            if r is None:
                r, ex = dr * (c[k] - e) / rp, "t"
            fee = (0.0007 * e + (0.0002 if ex == "tp" else 0.001) * e) / rp if mk not in ("GOLD", "NAS") else 0.0004 * e / rp
            out.append(r - fee)
    return float(np.mean(out))


def init():
    global DATA
    DATA = {mk: tuple(bt.load(mk, "1h")[k].to_numpy(float) for k in "hlc") for mk in m.mkt.unique()}


if __name__ == "__main__":
    with ProcessPoolExecutor(8, initializer=init) as ex:
        rr = np.array(list(ex.map(rrep, range(100))))
    np.save(OUT / "rand.npy", rr)
    res["random"] = dict(mean=round(rr.mean(), 3), p95=round(np.percentile(rr, 95), 3), beat=round((rr < m.rn.mean()).mean() * 100, 1))
    R = m.sort_values("t").rn.values
    rng = np.random.default_rng(3)
    fin, dd = [], []
    for _ in range(5000):
        eq = np.cumprod(1 + 0.01 * rng.choice(R, len(R)))
        fin.append(eq[-1] - 1); dd.append((eq / np.maximum.accumulate(eq) - 1).min())
    fin, dd = np.array(fin), np.array(dd)
    np.save(OUT / "mc_fin.npy", fin); np.save(OUT / "mc_dd.npy", dd)
    res["mc"] = dict(med=round(np.median(fin) * 100, 1), p5=round(np.percentile(fin, 5) * 100, 1), p95=round(np.percentile(fin, 95) * 100, 1),
                     ddmed=round(np.median(dd) * 100, 1), dd95=round(np.percentile(dd, 5) * 100, 1), ploss=round((fin < 0).mean(), 3))
    print(json.dumps(res, default=str)[:3000])
    json.dump(res, open(OUT / "checks.json", "w"), default=str)
    rows = []
    for zz in (2.0, 3.0, 4.0):
        for tp in ("measured", 1.0, 2.0):
            s = bt.summ(bt.run(dict(bt.BASE, zz=zz, tp=tp)))
            rows.append(dict(zz=zz, tp=str(tp), **s)); print(zz, tp, s, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "heatmap.csv", index=False)
