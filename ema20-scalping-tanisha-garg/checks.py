import json

import numpy as np
import pandas as pd

import bt

OUT = bt.OUT
m = pd.read_csv(OUT / "tr_main_tp3_emaclose.csv", parse_dates=["t"])
res = {}
r = np.random.default_rng(1)


def boot(x, n=4000):
    b = np.array([r.choice(x, len(x)).mean() for _ in range(n)])
    return [round(float(x.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3)]


res["boot_gross_all"] = boot(m.rg.values)
res["boot_gross_nas"] = boot(m[m.mkt == "NAS"].rg.values)
res["by_year"] = m.groupby(m.t.dt.year).agg(n=("rn", "size"), g=("rg", "mean"), net=("rn", "mean")).round(3).reset_index().values.tolist()
res["by_mkt"] = m.groupby("mkt").agg(n=("rn", "size"), win=("rn", lambda v: round((v > 0).mean() * 100, 1)), g=("rg", "mean"),
                                     net=("rn", "mean"), fee=("fee_R", "median"), risk=("risk_pct", "median")).round(3).reset_index().values.tolist()
res["exits"] = m.exit.value_counts(normalize=True).round(3).to_dict()
# per-trade fees cost share
res["fee_median_R"] = round(float(m.fee_R.median()), 3)
# Monte Carlo at 1% risk on NAS (closest to Nifty) and all
for nm, x in (("nas", m[m.mkt == "NAS"].rn.values), ("all", m.rn.values)):
    fin, dd = [], []
    for _ in range(3000):
        eq = np.cumprod(np.maximum(1 + 0.01 * r.choice(x, len(x)), 0))
        fin.append(eq[-1] - 1); dd.append((eq / np.maximum.accumulate(eq) - 1).min())
    fin, dd = np.array(fin), np.array(dd)
    res["mc_" + nm] = dict(med=round(float(np.median(fin) * 100), 1), ploss=round(float((fin < 0).mean()), 3), ddmed=round(float(np.median(dd) * 100), 1))
    np.save(OUT / f"mc_fin_{nm}.npy", fin); np.save(OUT / f"mc_dd_{nm}.npy", dd)
# random-direction control: same entries/exits geometry, direction flipped at random -> gross
flip = r.choice([-1, 1], (200, len(m)))
rand = (flip * m.rg.values).mean(1)
res["random_dir"] = dict(mean=round(float(rand.mean()), 3), p95=round(float(np.percentile(rand, 95)), 3),
                         beat=round(float((rand < m.rg.mean()).mean() * 100), 1))
np.save(OUT / "rand.npy", rand)
# NAS fee sensitivity (Nifty-like low cost): gross minus small fee
for fee_pct in (0.0, 0.01, 0.02, 0.03):
    x = m[m.mkt == "NAS"]
    res[f"nas_fee_{fee_pct}"] = round(float((x.rg - fee_pct / x.risk_pct).mean()), 3)
print(json.dumps(res, default=str, indent=0))
json.dump(res, open(OUT / "checks.json", "w"), default=str)
