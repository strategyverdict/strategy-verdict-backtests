"""Extra proof for the video: (1) timeframe heatmap (15m/30m/1h/4h x exit EMA20/1:4, entry=close, BTC+ETH, real fees),
(2) Monte Carlo: bootstrap one year of BTC trades (close entry, 1:4 exit) x1000, account starts at 100, 1% risk/trade."""
import numpy as np
import pandas as pd

import backtest as b

D = b.D


def resample(sym, rule):
    d = pd.read_parquet(D / "data" / f"{sym}_15m.parquet")
    d.index = pd.to_datetime(d.t, unit="ms")
    r = d.resample(rule).agg(dict(t="first", o="first", h="max", l="min", c="last", v="sum")).dropna()
    r.to_parquet(D / "data" / f"{sym}_{rule}.parquet")


rows = []
for sym in ("BTCUSDT", "ETHUSDT"):
    for rule in ("30min", "1h", "4h"):
        resample(sym, rule)
orig = b.run
for sym in ("BTCUSDT", "ETHUSDT"):
    for tf in ("15m", "30min", "1h", "4h"):
        for xm in ("ema20", "rr4"):
            src = D / "data" / f"{sym}_{tf}.parquet"
            tmp = D / "data" / f"{sym}_15m.parquet"
            if tf != "15m":
                real = pd.read_parquet(tmp)
                pd.read_parquet(src).reset_index(drop=True).to_parquet(D / "data" / "_swap.parquet")
                tmp.rename(D / "data" / "_orig15.parquet")
                (D / "data" / "_swap.parquet").rename(tmp)
            try:
                t = b.run(sym, "close", xm)
            finally:
                if tf != "15m":
                    tmp.unlink()
                    (D / "data" / "_orig15.parquet").rename(tmp)
            s = b.summary(t, f"{sym} {tf} {xm}")
            rows.append(dict(sym=sym, tf=tf, exit=xm, trades=s["trades"], win=s["win"], loss=s["loss"], avg_R=s["avg_R"], PF=s["PF"]))
            print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(D / "heatmap.csv", index=False)

t = pd.read_csv(D / "trades_BTCUSDT_close_rr4.csv")
per_year = int(len(t) / 6.75)
rng = np.random.default_rng(7)
finals = []
for _ in range(1000):
    eq = 100.0
    for r in rng.choice(t.r.values, per_year, replace=True):
        eq *= 1 + 0.01 * r
    finals.append(eq)
finals = np.array(finals)
print("MC trades/yr", per_year, "median end", round(np.median(finals), 1), "best", round(finals.max(), 1),
      "worst", round(finals.min(), 1), "runs above 100:", int((finals > 100).sum()), "of 1000")
np.save(D / "mc_finals.npy", finals)
