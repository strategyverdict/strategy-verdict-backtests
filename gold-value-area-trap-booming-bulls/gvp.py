"""Gold 'Value Area Trap' audit engine (rules in PROTOCOL.md). python gvp.py [hold]
Builds per-day VAH/VAL from M1 tick volume (day open -> 10:30 UTC), trades 5-minute close-backs into the value area
after 10:30 UTC, manages each trade on M1 (stop first if both hit), max 2 trades/day (2nd only after a stop)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
ROWS, VA_PCT = 24, 0.70


def load():
    out = {}
    for tf in ("M1", "M5"):
        d = pd.read_parquet(D / "data" / f"main_XAUUSD_{tf}.parquet")
        # server time = New York + 7h  -> UTC
        ny = (d.time - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
        d = d[ny.notna()].copy()
        d["utc"] = ny[ny.notna()].dt.tz_convert("UTC").dt.tz_localize(None)
        # trading day = NY date of (time + 6h): 18:00 NY starts the next day
        d["tday"] = (ny[ny.notna()] + pd.Timedelta(hours=6)).dt.date
        out[tf] = d.reset_index(drop=True)
    return out["M1"], out["M5"]


def value_area(m1):
    lo, hi = m1.low.min(), m1.high.max()
    if hi <= lo:
        return None
    edges = np.linspace(lo, hi, ROWS + 1)
    vol = np.zeros(ROWS)
    for l, h, v in zip(m1.low.values, m1.high.values, m1.tick_volume.values):
        a, b = np.searchsorted(edges, l, "right") - 1, np.searchsorted(edges, h, "left")
        a, b = max(a, 0), min(max(b, a + 1), ROWS)
        if h <= l:
            vol[a] += v
            continue
        for k in range(a, b):                         # share by overlap of [l,h] with the row
            ov = min(h, edges[k + 1]) - max(l, edges[k])
            if ov > 0:
                vol[k] += v * ov / (h - l)
    poc = int(np.argmax(vol))
    up, dn, tot, need = poc, poc, vol[poc], VA_PCT * vol.sum()
    while tot < need and (up < ROWS - 1 or dn > 0):
        va = vol[up + 1] if up < ROWS - 1 else -1
        vb = vol[dn - 1] if dn > 0 else -1
        if va >= vb:
            up += 1; tot += va
        else:
            dn -= 1; tot += vb
    return edges[up + 1], edges[dn]                   # VAH, VAL


def levels(m1, prev_day=False):
    lv = {}
    days = sorted(m1.tday.unique())
    by = {k: g for k, g in m1.groupby("tday")}
    for i, day in enumerate(days):
        g = by[day]
        cut = pd.Timestamp(day) + pd.Timedelta(hours=10, minutes=30)
        w = g[g.utc < cut]
        if prev_day and i > 0:
            w = pd.concat([by[days[i - 1]], w])
        if len(w) < 300:                               # need a real session (holidays / short days skipped)
            continue
        r = value_area(w)
        if r:
            lv[day] = r
    return lv


def simulate(m1, m5, lv, rr=1.5, stop_mode="tip", cost=0.30, entry_fn=None, rng=None):
    """entry_fn(day, bars_after) -> list of (bar_index, direction) to use instead of the VA signal (random control)."""
    m1_by = {k: g for k, g in m1.groupby("tday")}
    trades = []
    for day, g in m5.groupby("tday"):
        if day not in lv:
            continue
        vah, val = lv[day]
        cut = pd.Timestamp(day) + pd.Timedelta(hours=10, minutes=30)
        g = g.reset_index(drop=True)
        start = g.index[g.utc >= cut - pd.Timedelta(minutes=5)]
        if len(start) == 0:
            continue
        s0 = start[0]                                 # the 10:25 bar (closes at 10:30) = "the 16:00 close"
        c, h, l, o = g.close.values, g.high.values, g.low.values, g.open.values
        mm = m1_by.get(day)
        taken, i = 0, s0 + 1
        sig_list = entry_fn(day, g, s0) if entry_fn else None
        while i < len(g) - 1 and taken < 2:
            d = 0
            if sig_list is not None:
                if sig_list and sig_list[0][0] == i:
                    d = sig_list.pop(0)[1]
                elif sig_list and sig_list[0][0] < i:
                    sig_list.pop(0); continue
            else:
                if c[i - 1] > vah and c[i] <= vah:
                    d = -1
                elif c[i - 1] < val and c[i] >= val:
                    d = 1
            if d == 0:
                i += 1; continue
            entry = o[i + 1]
            if stop_mode.startswith("fixed"):
                dist = float(stop_mode[5:])
            else:
                j = i - 1
                if d == -1:
                    while j > 0 and c[j - 1] > vah:
                        j -= 1
                    tip = h[j:i + 1].max()
                    dist = tip - entry + 1.0
                else:
                    while j > 0 and c[j - 1] < val:
                        j -= 1
                    tip = l[j:i + 1].min()
                    dist = entry - tip + 1.0
                dist = float(np.clip(dist, 5.0, 10.0))
            stop, tgt = entry - d * dist, entry + d * dist * rr
            t_in = g.utc[i + 1]
            seg = mm[(mm.utc >= t_in)]
            res, t_out, px = None, None, None
            for t1, hh, ll in zip(seg.utc.values, seg.high.values, seg.low.values):
                hit_s = (ll <= stop) if d == 1 else (hh >= stop)
                hit_t = (hh >= tgt) if d == 1 else (ll <= tgt)
                if hit_s:
                    res, t_out, px = "S", t1, stop; break
                if hit_t:
                    res, t_out, px = "T", t1, tgt; break
            if res is None:
                res, t_out, px = "E", seg.utc.values[-1] if len(seg) else g.utc.values[-1], (seg.close.values[-1] if len(seg) else c[-1])
            r = (d * (px - entry) - cost) / dist
            trades.append(dict(day=day, dir=d, entry=entry, stop=stop, tgt=tgt, dist=dist, res=res, R=r, t_in=t_in, t_out=t_out))
            taken += 1
            if res == "T":
                break
            # continue scanning after the exit
            k = np.searchsorted(g.utc.values, np.datetime64(t_out), "right")
            i = max(i + 2, int(k))
            if sig_list is None and i < len(g):
                pass
    return pd.DataFrame(trades)


def stats(t):
    if len(t) == 0:
        return dict(n=0, pf=np.nan, win=np.nan, R=0.0, avgR=np.nan, maxdd=0.0)
    r = t.R.values
    w, l = r[r > 0].sum(), -r[r <= 0].sum()
    eq = np.cumsum(r)
    dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
    return dict(n=len(r), pf=round(w / l, 2) if l else np.inf, win=round(100 * (r > 0).mean(), 1), R=round(r.sum(), 1),
                avgR=round(r.mean(), 3), maxdd=round(dd, 1))


SPLITS = {"DEV": ("2020-01-01", "2023-12-31"), "VAL": ("2024-01-01", "2024-12-31"), "HOLD": ("2025-01-01", "2026-12-31")}


def split(t, name):
    a, b = SPLITS[name]
    if len(t) == 0:
        return t
    dd = pd.to_datetime(t.day)
    return t[(dd >= a) & (dd <= b)]
