import pandas as pd, numpy as np, json
from pathlib import Path
d = pd.read_parquet(Path(__file__).parent / "data" / "BTCUSDT_1h.parquet").reset_index(drop=True)
d["pk"] = pd.to_datetime(d.t, unit="ms") + pd.Timedelta(hours=5)
wd = d.pk.dt.day_of_week.values; hr = d.pk.dt.hour.values; g = (d.c > d.o).values.astype(float)
cell = wd*24 + hr
rng = np.random.default_rng(1); mins=[]; maxs=[]
for s in range(500):
    gs = rng.permutation(g); m = np.bincount(cell, gs, 168)/np.bincount(cell, None, 168)
    mins.append(m.min()*100); maxs.append(m.max()*100)
real = np.bincount(cell, g, 168)/np.bincount(cell, None, 168)*100
out = dict(real_min=round(real.min(),1), real_max=round(real.max(),1), cells_per=int(np.bincount(cell).mean()),
  coin_min_median=round(np.median(mins),1), coin_max_median=round(np.median(maxs),1),
  share_coin_spread_ge_real=round(100*np.mean(np.array(maxs)-np.array(mins) >= real.max()-real.min()),1))
print(out); json.dump(out, open(Path(__file__).parent / "out" / "noise.json","w"), indent=1)
