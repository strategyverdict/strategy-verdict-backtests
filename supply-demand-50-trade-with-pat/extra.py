"""Extra timeframe/target variants (fairness) + chart data for the MAIN and 1h versions."""
import json

import pandas as pd

import bt

mk = bt.FX + ["XAUUSD", "NAS100", "BTCUSDT"]
rows = []
for name, tf, kw in [("1h tgt 1.5R", "1h", {"tgt_mode": "1.5"}), ("1h tgt 2R", "1h", {"tgt_mode": "2"}),
                     ("1h B engulfing", "1h", {"entry": "B"}), ("4h A impulse", "4h", {}), ("4h tgt 2R", "4h", {"tgt_mode": "2"})]:
    al = []
    for m in mk:
        al += bt.run(m, bt.load(m, tf), **kw)
    t = pd.DataFrame(al)
    t.to_csv(bt.D / f"trades_{name.replace(' ', '_')}.csv", index=False)
    g, a = bt.stats(t, "R"), bt.stats(t)
    per = {m: bt.stats(t[t.pair == m])["exp"] for m in mk if (t.pair == m).any()}
    yrs = t.groupby(pd.to_datetime(t.t).dt.year).net.sum()
    rows.append(dict(variant=name, trades=a["n"], win=a["win"], exp_gross=g["exp"], exp_net=a["exp"], pf=a["pf"],
                     mk_pos=f"{sum(v > 0 for v in per.values())}/{len(per)}", yrs_pos=f"{(yrs > 0).sum()}/{len(yrs)}"))
    print(name, per, flush=True)
pd.set_option("display.width", 200)
print(pd.DataFrame(rows).to_string(index=False))

# chart data: MAIN (15m) and 1h
out = {}
for key, f in (("main", "trades_MAIN_15m_A_impulse_trend.csv"), ("h1", "trades_1h_A_impulse_trend.csv")):
    t = pd.read_csv(bt.D / f, parse_dates=["t"]).sort_values("t")
    s = t.iloc[:: max(1, len(t) // 160)]
    out[key] = dict(d=[x.strftime("%Y-%m") for x in s.t], g=[round(v, 1) for v in t.R.cumsum().iloc[:: max(1, len(t) // 160)]],
                    n=[round(v, 1) for v in t.net.cumsum().iloc[:: max(1, len(t) // 160)]],
                    yrs=t.groupby(t.t.dt.year).agg(g=("R", "sum"), n=("net", "sum")).round(1).reset_index().values.tolist(),
                    mk={m: [round(g.R.mean(), 3), round(g.net.mean(), 3), len(g)] for m, g in t.groupby("pair")})
json.dump(out, open(bt.D / "chart.json", "w"))
print("chart ok")
