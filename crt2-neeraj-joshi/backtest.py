"""Neeraj Joshi 'CRT 2.0' backtest (Binance USDT-M perp, Jan 2020 - Sep 2026).

Rules (from his video, screen text + voice):
  1h chart. Uptrend (close > EMA50 and EMA50 rising) -> longs only; downtrend mirror -> shorts only.
  Reference = a red candle (long) / green candle (short); mark its high H and low L.
  One of the next MAXW candles sweeps L (low < L) and closes back inside (L < close < H) -> setup.
  Invalidation: the sweep candle also takes H (high > H) -> cancel.
  Optional support filter: reference low within 0.5 ATR of an earlier swing low (5-bar fractal, last 120 bars)
  (short: reference high near an earlier swing high).
  Entry  'close': market at the sweep candle close (old CRT).
         'fvg'  : 5m bullish FVG formed inside the sweep wick during the sweep hour
                  (zone between 5m high[i-2] and low[i], fully below the sweep candle body);
                  limit buy at the zone top, valid for the next 6 hours, else no trade.
  Stop  : sweep candle wick low (long) / high (short).
  Target: RR x risk (default 2).
Fills on 5m bars; if stop and target touch the same 5m bar -> stop.
Costs per side: market/stop 0.05% taker + 0.02% slippage; limit (fvg entry, target) 0.02% maker.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
TAKER, SLIP, MAKER = 0.0005, 0.0002, 0.0002
MAXW = 3


def load(sym, tf_min=60):
    m5 = pd.read_parquet(D / "data" / f"{sym}_5m.parquet")
    m5.index = pd.to_datetime(m5.t, unit="ms")
    h = m5.resample(f"{tf_min}min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
    return m5, h


def run(sym, entry="fvg", support=True, rr=2.0, tf_min=60, m5h=None):
    m5, h = m5h if m5h is not None else load(sym, tf_min)
    ema = h.c.ewm(span=50, adjust=False).mean()
    up = (h.c > ema) & (ema > ema.shift(3))
    dn = (h.c < ema) & (ema < ema.shift(3))
    tr = pd.concat([h.h - h.l, (h.h - h.c.shift()).abs(), (h.l - h.c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    # support / resistance zones = earlier swing lows / highs (5-bar fractals) from the last 120 bars
    pl = (h.l < h.l.shift(1)) & (h.l < h.l.shift(2)) & (h.l <= h.l.shift(-1)) & (h.l <= h.l.shift(-2))
    ph = (h.h > h.h.shift(1)) & (h.h > h.h.shift(2)) & (h.h >= h.h.shift(-1)) & (h.h >= h.h.shift(-2))
    pl_v, ph_v = np.where(pl, h.l, np.nan), np.where(ph, h.h, np.nan)
    atr_v = atr.values

    def near_level(i, side):
        lo_i, hi_i = max(0, i - 120), i - 5          # pivot confirmed 2 bars later -> use only i-5 and older
        lv = pl_v[lo_i:hi_i] if side == 1 else ph_v[lo_i:hi_i]
        lv = lv[~np.isnan(lv)]
        x = L[i] if side == 1 else Hh[i]
        return len(lv) > 0 and np.min(np.abs(lv - x)) <= 0.5 * atr_v[i]
    O, Hh, L, C = h.o.values, h.h.values, h.l.values, h.c.values
    idx = h.index
    m5t = m5.index.values
    M_h, M_l = m5.h.values, m5.l.values
    trades = []
    busy_until = None
    i = 60
    n = len(h)
    while i < n - 2:
        t0 = idx[i]
        if busy_until is not None and t0 < busy_until:
            i += 1
            continue
        side = 0
        if up.iloc[i] and C[i] < O[i]:
            side = 1
        elif dn.iloc[i] and C[i] > O[i]:
            side = -1
        if side == 0 or np.isnan(atr.iloc[i]):
            i += 1
            continue
        if support and not near_level(i, side):
            i += 1
            continue
        RH, RL = Hh[i], L[i]
        found = None
        for j in range(i + 1, min(i + 1 + MAXW, n - 1)):
            if side == 1:
                if Hh[j] > RH:          # took the other side -> invalid
                    break
                if L[j] < RL and RL < C[j] < RH:
                    found = j
                    break
            else:
                if L[j] < RL:
                    break
                if Hh[j] > RH and RL < C[j] < RH:
                    found = j
                    break
        if found is None:
            i += 1
            continue
        j = found
        sweep_ext = L[j] if side == 1 else Hh[j]
        stop = sweep_ext * (1 - 0.0001) if side == 1 else sweep_ext * (1 + 0.0001)
        bar_end = idx[j] + pd.Timedelta(minutes=tf_min)
        a = np.searchsorted(m5t, np.datetime64(idx[j]))
        b = np.searchsorted(m5t, np.datetime64(bar_end))
        if entry == "close":
            px = C[j]
            ent_cost = TAKER + SLIP
            start = b
        else:
            body_lo, body_hi = min(O[j], C[j]), max(O[j], C[j])
            px = None
            for k in range(a + 2, b):
                if side == 1 and M_l[k] > M_h[k - 2] and M_l[k] <= body_lo:   # bullish FVG in lower wick
                    px = M_l[k]
                if side == -1 and M_h[k] < M_l[k - 2] and M_h[k] >= body_hi:  # bearish FVG in upper wick
                    px = M_h[k]
            if px is None:
                i = j + 1
                continue
            # limit must be filled within 6h after the sweep candle closes
            lim_end = np.searchsorted(m5t, np.datetime64(bar_end + pd.Timedelta(hours=6)))
            start = None
            for k in range(b, min(lim_end, len(m5t))):
                if side == 1 and M_l[k] <= stop:
                    break
                if side == -1 and M_h[k] >= stop:
                    break
                if (side == 1 and M_l[k] <= px) or (side == -1 and M_h[k] >= px):
                    start = k
                    break
            if start is None:
                i = j + 1
                continue
            ent_cost = MAKER
        risk = abs(px - stop)
        if risk <= 0 or (side == 1 and px <= stop) or (side == -1 and px >= stop):
            i = j + 1
            continue
        tgt = px + side * rr * risk
        exit_px, why, k_exit = None, None, None
        first = True
        for k in range(start, len(m5t)):
            hit_sl = M_l[k] <= stop if side == 1 else M_h[k] >= stop
            hit_tp = M_h[k] >= tgt if side == 1 else M_l[k] <= tgt
            if entry == "fvg" and first:
                hit_tp = False if hit_sl else hit_tp   # entry bar: stop first if both
            first = False
            if hit_sl:
                exit_px, why, k_exit = stop, "SL", k
                break
            if hit_tp:
                exit_px, why, k_exit = tgt, "TP", k
                break
        if exit_px is None:
            break
        ex_cost = TAKER + SLIP if why == "SL" else MAKER
        gross = side * (exit_px - px) / risk
        cost_r = (ent_cost * px + ex_cost * exit_px) / risk
        trades.append(dict(t=idx[j], side=side, entry=px, stop=stop, target=tgt, exit=exit_px, why=why,
                           r_gross=gross, r=gross - cost_r, stop_pct=risk / px))
        busy_until = pd.Timestamp(m5t[k_exit])
        i = j + 1
    return pd.DataFrame(trades)


def summary(t, name):
    if len(t) == 0:
        return dict(test=name, trades=0)
    w = int((t.r > 0).sum())
    pf = t.r[t.r > 0].sum() / max(1e-9, -t.r[t.r < 0].sum())
    return dict(test=name, trades=len(t), win=w, loss=len(t) - w, avg_R=round(t.r.mean(), 3),
                gross_avg_R=round(t.r_gross.mean(), 3), PF=round(pf, 2), total_R=round(t.r.sum(), 1),
                med_stop_pct=round(100 * t.stop_pct.median(), 3), per_month=round(len(t) / 81, 1))


if __name__ == "__main__":
    rows = []
    for sym in ("BTCUSDT", "ETHUSDT"):
        data = load(sym)
        for entry in ("fvg", "close"):
            for sup in (True, False):
                t = run(sym, entry, sup, m5h=data)
                name = f"{sym} entry={entry} support={'on' if sup else 'off'}"
                t.to_csv(D / f"trades_{sym}_{entry}_{'sup' if sup else 'nosup'}.csv", index=False)
                s = summary(t, name)
                rows.append(s)
                print(s, flush=True)
    pd.DataFrame(rows).to_csv(D / "summary.csv", index=False)
