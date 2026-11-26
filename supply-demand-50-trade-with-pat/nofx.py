"""Supply & demand ($50 video) on non-forex markets only: BTC, ETH, Gold, Nasdaq (fixed NY-DST timezone data).
Same rules as bt.py (RULES.md). Writes trades_nofx_<variant>.csv and chart_nofx.json."""
import json

import pandas as pd

import bt

bt.COST.update({"ETHUSDT": .10})
MK = ["BTCUSDT", "ETHUSDT", "XAUUSD", "NAS100"]


def load(sym, tf):
    if sym in ("BTCUSDT", "ETHUSDT"):
        d = pd.read_parquet(rf"data/crt/data/{sym}_5m.parquet")
        d.index = pd.to_datetime(d.t, unit="ms")
        d = d[["o", "h", "l", "c"]]
    else:
        d = pd.read_parquet(rf"data/orb/data/{sym}_5m.parquet")[["o", "h", "l", "c"]]
    r = d.resample(tf, label="left", closed="left")
    return pd.DataFrame({"o": r.o.first(), "h": r.h.max(), "l": r.l.min(), "c": r.c.last()}).dropna()


VARIANTS = [("MAIN 15m", "15min", {}), ("15m engulfing", "15min", {"entry": "B"}), ("15m target 1.5R", "15min", {"tgt_mode": "1.5"}),
            ("15m target 2R", "15min", {"tgt_mode": "2"}), ("15m no trend", "15min", {"trend": False}),
            ("15m morning", "15min", {"morning": True}), ("1h main", "1h", {}), ("1h 1.5R", "1h", {"tgt_mode": "1.5"}),
            ("1h 2R", "1h", {"tgt_mode": "2"}), ("1h engulfing", "1h", {"entry": "B"}), ("4h main", "4h", {}), ("4h 2R", "4h", {"tgt_mode": "2"})]
cache, rows = {}, []
for name, tf, kw in VARIANTS:
    al = []
    for m in MK:
        if (m, tf) not in cache:
            cache[(m, tf)] = load(m, tf)
        al += bt.run(m, cache[(m, tf)], **kw)
    t = pd.DataFrame(al)
    t.to_csv(bt.D / f"trades_nofx_{name.replace(' ', '_')}.csv", index=False)
    g, a = bt.stats(t, "R"), bt.stats(t)
    per = {m: bt.stats(t[t.pair == m])["exp"] for m in MK if (t.pair == m).any()}
    yrs = t.groupby(pd.to_datetime(t.t).dt.year).net.sum()
    rows.append(dict(variant=name, trades=a["n"], win=a["win"], exp_gross=g["exp"], exp_net=a["exp"], pf=a["pf"],
                     sumR=a["sumR"], mk_pos=f"{sum(v > 0 for v in per.values())}/{len(per)}", yrs_pos=f"{(yrs > 0).sum()}/{len(yrs)}"))
    print(name, per, flush=True)
s = pd.DataFrame(rows)
s.to_csv(bt.D / "summary_nofx.csv", index=False)
pd.set_option("display.width", 220)
print(s.to_string(index=False))

t = pd.read_csv(bt.D / "trades_nofx_MAIN_15m.csv", parse_dates=["t"]).sort_values("t")
step = max(1, len(t) // 160)
out = dict(d=[x.strftime("%Y-%m") for x in t.t.iloc[::step]], g=[round(v, 1) for v in t.R.cumsum().iloc[::step]],
           n=[round(v, 1) for v in t.net.cumsum().iloc[::step]],
           yrs=t.groupby(t.t.dt.year).agg(g=("R", "sum"), n=("net", "sum")).round(1).reset_index().values.tolist(),
           mk={m: [round(g.R.mean(), 3), round(g.net.mean(), 3), len(g)] for m, g in t.groupby("pair")},
           main=dict(n=len(t), hit=round(float((t.net > 0).mean()), 3), g=round(float(t.R.mean()), 3), n_=round(float(t.net.mean()), 3),
                     sum_g=round(float(t.R.sum()), 1), sum_n=round(float(t.net.sum()), 1), stop_pct=round(float(t.stop_pct.median()), 3)),
           vers=[(r["variant"], r["exp_net"]) for r in rows])
json.dump(out, open(bt.D / "chart_nofx.json", "w"))
print("main", out["main"])
print("years", out["yrs"])
