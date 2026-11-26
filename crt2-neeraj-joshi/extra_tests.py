"""Extra proof for the CRT 2.0 video (main variant = 5m FVG entry + support filter):
1) year by year, 2) zero-fee check, 3) heatmap reference timeframe (30m/1h/2h/4h) x target RR (1.5/2/3) for BTC+ETH,
4) Monte Carlo: 1000 bootstrapped years of BTC trades, account 100, 1 part risk per trade."""
import numpy as np
import pandas as pd

import backtest as b

D = b.D
out = []
for sym in ("BTCUSDT", "ETHUSDT"):
    t = pd.read_csv(D / f"trades_{sym}_fvg_sup.csv", parse_dates=["t"])
    t["y"] = t.t.dt.year
    g = t.groupby("y").agg(trades=("r", "size"), win=("r", lambda x: int((x > 0).sum())), avg_R=("r", "mean"),
                           gross_R=("r_gross", "mean"))
    g["sym"] = sym
    out.append(g.reset_index())
yr = pd.concat(out)
yr.to_csv(D / "yearly.csv", index=False)
print(yr.round(3).to_string())

rows = []
for sym in ("BTCUSDT", "ETHUSDT"):
    for tf in (30, 60, 120, 240):
        data = b.load(sym, tf)
        for rr in (1.5, 2.0, 3.0):
            t = b.run(sym, "fvg", True, rr=rr, tf_min=tf, m5h=data)
            s = b.summary(t, f"{sym} {tf}m rr{rr}")
            rows.append(dict(sym=sym, tf=tf, rr=rr, trades=s["trades"], win=s.get("win", 0),
                             avg_R=s.get("avg_R", np.nan), gross_R=s.get("gross_avg_R", np.nan), PF=s.get("PF", np.nan)))
            print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(D / "heatmap.csv", index=False)

t = pd.read_csv(D / "trades_BTCUSDT_fvg_sup.csv")
per_year = int(len(t) / 6.75)
rng = np.random.default_rng(7)
paths = np.array([100 * np.cumprod(1 + 0.01 * rng.choice(t.r.values, per_year, replace=True)) for _ in range(1000)])
np.save(D / "mc_paths.npy", paths)
f = paths[:, -1]
print("MC trades/yr", per_year, "median", round(np.median(f), 1), "best", round(f.max(), 1), "worst", round(f.min(), 1),
      "above 100:", int((f > 100).sum()))
