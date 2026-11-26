"""Anant Ladha 'Reversal 5 EMA' strategy, 15m, BTC/ETH USDT-M futures 2020-01 .. 2026-09.
Rules (from video): EMA5 + EMA20. Alert/trigger candle = whole candle away from EMA5 (long: high < EMA5; short: low > EMA5).
If the next candle is also fully away it becomes the new alert. Entry long when price breaks the alert high
(variant 'touch' = stop order at alert high; variant 'close' = next candle closes above alert high, enter at that close).
SL = alert low (long) / alert high (short). Exit A ('ema20'): trail â€” exit on a 15m close beyond EMA20 against the trade
(long: close < EMA20). Exit B ('rr4'): fixed 1:4 target as claimed. Costs: 0.05% taker each side + 0.02% slippage each side.
Risk 1% of equity per trade (R-based)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
FEE = 0.0005 + 0.0002  # per side


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def run(sym, entry_mode, exit_mode, side_filter="both"):
    d = pd.read_parquet(D / "data" / f"{sym}_15m.parquet")
    o, h, l, c = (d[k].values for k in "ohlc")
    e5, e20 = ema(c, 5), ema(c, 20)
    n = len(c)
    trades = []
    alert = None  # (dir, hi, lo)
    pos = None    # dict
    for i in range(25, n):
        if pos is not None:
            dr, en, sl, tp = pos["dir"], pos["en"], pos["sl"], pos["tp"]
            ex = None
            if dr == 1:
                if l[i] <= sl:
                    ex = min(o[i], sl)
                elif tp is not None and h[i] >= tp:
                    ex = max(o[i], tp)
                elif exit_mode == "ema20" and c[i] < e20[i]:
                    ex = c[i]
            else:
                if h[i] >= sl:
                    ex = max(o[i], sl)
                elif tp is not None and l[i] <= tp:
                    ex = min(o[i], tp)
                elif exit_mode == "ema20" and c[i] > e20[i]:
                    ex = c[i]
            if ex is not None:
                risk = abs(en - pos["sl0"])
                gross = (ex - en) * dr
                cost = (en + ex) * FEE
                trades.append(dict(t=d.t.iloc[i], dir=dr, r=(gross - cost) / risk, gross_r=gross / risk,
                                   risk_pct=risk / en, bars=i - pos["i"]))
                pos = None
            continue
        # entry check on this bar using previous alert
        if alert is not None:
            dr, ahi, alo = alert
            if ahi - alo <= ahi * 0.0002:  # flat/doji alert candle -> no usable stop, skip
                dr = 0
            if dr == 1 and side_filter in ("both", "long"):
                if entry_mode == "touch" and h[i] > ahi:
                    en = max(o[i], ahi)
                    if l[i] <= alo:  # same bar also hit the stop -> full loss (worst case)
                        risk = en - alo
                        trades.append(dict(t=d.t.iloc[i], dir=1, r=(-risk - (en + alo) * FEE) / risk, gross_r=-1.0, risk_pct=risk / en, bars=0))
                    else:
                        pos = dict(dir=1, en=en, sl=alo, sl0=alo, tp=(en + 4 * (en - alo)) if exit_mode == "rr4" else None, i=i)
                elif entry_mode == "close" and c[i] > ahi:
                    en = c[i]
                    pos = dict(dir=1, en=en, sl=alo, sl0=alo, tp=(en + 4 * (en - alo)) if exit_mode == "rr4" else None, i=i)
            elif dr == -1 and side_filter in ("both", "short"):
                if entry_mode == "touch" and l[i] < alo:
                    en = min(o[i], alo)
                    if h[i] >= ahi:
                        risk = ahi - en
                        trades.append(dict(t=d.t.iloc[i], dir=-1, r=(-risk - (en + ahi) * FEE) / risk, gross_r=-1.0, risk_pct=risk / en, bars=0))
                    else:
                        pos = dict(dir=-1, en=en, sl=ahi, sl0=ahi, tp=(en - 4 * (ahi - en)) if exit_mode == "rr4" else None, i=i)
                elif entry_mode == "close" and c[i] < alo:
                    en = c[i]
                    pos = dict(dir=-1, en=en, sl=ahi, sl0=ahi, tp=(en - 4 * (ahi - en)) if exit_mode == "rr4" else None, i=i)
            if pos is not None or (len(trades) and trades[-1]["bars"] == 0 and trades[-1]["t"] == d.t.iloc[i]):
                alert = None
                if pos is not None and ((pos["dir"] == 1 and pos["en"] <= pos["sl"]) or (pos["dir"] == -1 and pos["en"] >= pos["sl"])):
                    pos = None
                continue
        # new alert from this bar
        if h[i] < e5[i]:
            alert = (1, h[i], l[i])
        elif l[i] > e5[i]:
            alert = (-1, h[i], l[i])
        else:
            alert = None
    return pd.DataFrame(trades)


def summary(t, label):
    if t.empty:
        return dict(test=label, trades=0)
    eq, peak, mdd = 1.0, 1.0, 0.0
    for r in t.r:
        eq *= 1 + 0.01 * r
        peak = max(peak, eq)
        mdd = min(mdd, eq / peak - 1)
    wins = (t.r > 0).sum()
    pf = t.r[t.r > 0].sum() / max(1e-9, -t.r[t.r < 0].sum())
    yrs = (t.t.iloc[-1] - t.t.iloc[0]) / (365.25 * 864e5)
    return dict(test=label, trades=len(t), per_day=round(len(t) / (yrs * 365.25), 1), win=wins, loss=len(t) - wins,
                avg_R=round(t.r.mean(), 3), gross_avg_R=round(t.gross_r.mean(), 3), PF=round(pf, 2),
                end_equity_x=round(eq, 3), maxDD=round(mdd, 3), med_stop_pct=round(t.risk_pct.median() * 100, 3))


rows = []
for sym in ("BTCUSDT", "ETHUSDT"):
    for em in ("touch", "close"):
        for xm in ("ema20", "rr4"):
            t = run(sym, em, xm)
            t.to_csv(D / f"trades_{sym}_{em}_{xm}.csv", index=False)
            s = summary(t, f"{sym} entry={em} exit={xm}")
            rows.append(s)
            print(s, flush=True)
            if not t.empty:
                t["year"] = pd.to_datetime(t.t, unit="ms").dt.year
                print("   by year avg_R:", t.groupby("year").r.mean().round(3).to_dict(), flush=True)
pd.DataFrame(rows).to_csv(D / "summary.csv", index=False)


