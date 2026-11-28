# Video 1 "Candle aur Chart" tests on BTCUSDT perp 2020-01 .. 2026-09
import pandas as pd, numpy as np, json
from pathlib import Path
DATA = Path(__file__).parent / "data"
OUT = Path(__file__).parent / "out"
h1 = pd.read_parquet(DATA/"BTCUSDT_1h.parquet").reset_index(drop=True)
m5 = pd.read_parquet(DATA/"BTCUSDT_5m.parquet").reset_index(drop=True)
for d in (h1, m5): d["dt"] = pd.to_datetime(d.t, unit="ms")
def rs(d, rule):
    x = d.set_index("dt").resample(rule, label="left", closed="left").agg(o=("o","first"),h=("h","max"),l=("l","min"),c=("c","last"),v=("v","sum")).dropna()
    return x.reset_index()
TF = {"5m": m5, "15m": rs(m5,"15min"), "1h": h1, "4h": rs(h1,"4h"), "1d": rs(h1,"1D")}
FEE = 0.0010  # round trip 0.10% (taker fees both sides + slippage)
res = {"period": [str(h1.dt.iloc[0]), str(h1.dt.iloc[-1])], "tf": {}}
for k, d in TF.items():
    g = (d.c > d.o).values; r = d.c.pct_change().shift(-1).values  # next candle return close->close
    nxt = np.r_[g[1:], False]
    n = len(d) - 1
    def p(mask): m = mask[:-1]; return round(100*nxt[:-1][m].mean(), 1), int(m.sum())
    g2 = np.r_[False, g[1:] & g[:-1]]; g3 = np.r_[False, False, g[2:] & g[1:-1] & g[:-2]]
    body = (d.c - d.o).abs() / d.o
    big = g & (body > body.quantile(0.9)).values
    tr = r[:-1][g[:-1]]  # buy close of green candle, sell next close
    res["tf"][k] = dict(candles=int(len(d)), p_green=round(100*g.mean(),1),
        after_green=p(g), after_red=p(~g), after_2green=p(g2), after_3green=p(g3), after_big_green=p(big),
        follow_trades=int(len(tr)), follow_gross_pct=round(100*np.nanmean(tr),4), follow_net_pct=round(100*(np.nanmean(tr)-FEE),4),
        follow_cum_gross=round(100*np.nansum(tr),1), follow_cum_net=round(100*np.nansum(tr-FEE),1))
# heatmaps on 1h in Pakistan time (UTC+5)
d = h1.copy(); d["pk"] = d.dt + pd.Timedelta(hours=5)
d["wd"] = d.pk.dt.dayofweek; d["hr"] = d.pk.dt.hour
d["g"] = (d.c > d.o).astype(float); d["rng"] = 100*(d.h - d.l)/d.o
d["g_next"] = d.g.shift(-1)
hm_green = d.pivot_table(index="wd", columns="hr", values="g", aggfunc="mean").mul(100).round(1)
hm_follow = d[d.g==1].pivot_table(index="wd", columns="hr", values="g_next", aggfunc="mean").mul(100).round(1)
hm_rng = d.pivot_table(index="wd", columns="hr", values="rng", aggfunc="mean").round(3)
rng_hr = d.groupby("hr").rng.mean().round(3); rng_wd = d.groupby("wd").rng.mean().round(3)
rng_yr = d.groupby(d.pk.dt.year).rng.mean().round(3)
follow_yr = d[d.g==1].groupby(d.pk.dt.year).g_next.mean().mul(100).round(1)
res["heat_green_minmax"] = [float(hm_green.min().min()), float(hm_green.max().max())]
res["heat_follow_minmax"] = [float(hm_follow.min().min()), float(hm_follow.max().max())]
res["rng_by_hour_pk"] = rng_hr.to_dict(); res["rng_by_weekday"] = rng_wd.to_dict(); res["rng_by_year"] = {int(k):v for k,v in rng_yr.items()}
res["follow_by_year_1h"] = {int(k):v for k,v in follow_yr.items()}
# wick stats 1h
up = (d.h - d[["o","c"]].max(axis=1)); lo = (d[["o","c"]].min(axis=1) - d.l); bd = (d.c-d.o).abs()
res["wick_bigger_than_body_share_1h"] = round(100*((up+lo) > bd).mean(),1)
# example daily candle: biggest green day + an ordinary day
dd = TF["1d"].copy(); dd["chg"] = 100*(dd.c/dd.o-1)
res["biggest_green_day"] = dd.loc[dd.chg.idxmax(), ["dt","o","h","l","c","chg"]].astype(str).to_dict()
res["biggest_red_day"] = dd.loc[dd.chg.idxmin(), ["dt","o","h","l","c","chg"]].astype(str).to_dict()
res["daily_abs_move_median"] = round(dd.chg.abs().median(),2)
for n_, m_ in [("green",hm_green),("follow",hm_follow),("range",hm_rng)]: m_.to_csv(OUT/f"heat_{n_}.csv")
json.dump(res, open(OUT/"results.json","w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
