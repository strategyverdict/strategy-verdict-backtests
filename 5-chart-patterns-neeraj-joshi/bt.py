"""Neeraj Joshi '5 Chart Patterns for 2027' backtest. Patterns from zigzag swings (ATR-based), breakout on candle close.
Rules per RULES.md. python bt.py"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

CRY = Path(r"data/futures/intraday/data")
GOLD = Path(r"data/orb/data/XAUUSD_5m.parquet")
NAS = Path(r"data/orb/data/NAS100_5m.parquet")
OUT = Path(__file__).parent / "out"
COINS = "BTC ETH SOL XRP BNB ADA AVAX LINK DOT LTC BCH ETC TRX XLM NEAR ATOM FIL UNI ALGO".split()
MARKETS = COINS + ["GOLD", "NAS"]


def load(m, tf):
    if m in ("GOLD", "NAS"):
        d = pd.read_parquet(GOLD if m == "GOLD" else NAS)
        d.index = pd.to_datetime(d.index)
        agg = dict(o="first", h="max", l="min", c="last")
        if "spread" in d:
            agg["spread"] = "mean"
        d = d.resample(tf).agg(agg).dropna()
    else:
        d = pd.read_parquet(CRY / f"{m}USDT_15m.parquet")
        d["t"] = pd.to_datetime(d["t"], unit="ms")
        d = d.set_index("t")[["o", "h", "l", "c"]]
        if tf != "15min":
            d = d.resample(tf).agg(dict(o="first", h="max", l="min", c="last")).dropna()
    return d


def zigzag(h, l, atr, k):
    """confirmed swing points: list of (idx, price, type +1 high/-1 low, confirm_idx)."""
    piv = []
    d = 0
    hi_i = lo_i = 0
    for i in range(1, len(h)):
        if np.isnan(atr[i]):
            continue
        th = k * atr[i]
        if d >= 0:
            if h[i] >= h[hi_i]:
                hi_i = i
            if h[hi_i] - l[i] >= th and d != -1 or (d == 0 and h[hi_i] - l[i] >= th):
                if d >= 0:
                    piv.append((hi_i, h[hi_i], 1, i)); d = -1; lo_i = i
                    continue
        if d <= 0:
            if l[i] <= l[lo_i]:
                lo_i = i
            if h[i] - l[lo_i] >= th:
                piv.append((lo_i, l[lo_i], -1, i)); d = 1; hi_i = i
    return piv


def find_setups(d, P):
    """returns list of dict(t_ready, dir, level, stop, target, pat)."""
    o, h, l, c = (d[x].to_numpy(float) for x in "ohlc")
    tr = np.maximum(h - l, np.maximum(abs(h - np.roll(c, 1)), abs(l - np.roll(c, 1))))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    piv = zigzag(h, l, atr, P["zz"])
    S = []
    tol = P["flat"]
    for j in range(5, len(piv)):
        p = piv[j - 5:j + 1]          # 6 swings
        ready = p[-1][3]
        last4 = p[-4:]
        hs = [x for x in last4 if x[2] == 1]
        ls = [x for x in last4 if x[2] == -1]
        if len(hs) != 2 or len(ls) != 2:
            continue
        a_ = atr[ready]
        h1, h2 = hs[0][1], hs[1][1]
        l1, l2 = ls[0][1], ls[1][1]
        span = max(h1, h2) - min(l1, l2)
        prior = p[:2]                 # swings before the pattern -> pole / trend
        pole_lo, pole_hi = min(x[1] for x in prior), max(x[1] for x in prior)
        pole = pole_hi - pole_lo
        up_before = prior[-1][2] == 1 or prior[0][1] < min(l1, l2)
        dn_before = prior[-1][2] == -1 or prior[0][1] > max(h1, h2)
        # ---- 1. rising wedge (bearish) / falling wedge (bullish)
        if h2 > h1 and l2 > l1 and (h2 - h1) < (l2 - l1):
            S.append(dict(t=ready, dir=-1, lvl=l2, stop=h2, tgt_dist=h1 - l1, pat="wedge"))
        if h2 < h1 and l2 < l1 and (h1 - h2) < (l1 - l2):
            S.append(dict(t=ready, dir=1, lvl=h2, stop=l2, tgt_dist=h1 - l1, pat="wedge"))
        # ---- 3. rectangle: flat highs & flat lows
        if abs(h2 - h1) <= tol * a_ and abs(l2 - l1) <= tol * a_:
            top, bot = max(h1, h2), min(l1, l2)
            if up_before:
                S.append(dict(t=ready, dir=1, lvl=top, stop=bot, tgt_dist=top - bot, pat="rectangle"))
            if dn_before:
                S.append(dict(t=ready, dir=-1, lvl=bot, stop=top, tgt_dist=top - bot, pat="rectangle"))
        # ---- 2. flag: strong pole then small counter channel (both highs and lows slope against pole), size < half pole
        if pole > 3 * a_ and span < 0.5 * pole:
            if up_before and h2 < h1 and l2 < l1:
                S.append(dict(t=ready, dir=1, lvl=h2, stop=l2, tgt_dist=pole, pat="flag"))
            if dn_before and h2 > h1 and l2 > l1:
                S.append(dict(t=ready, dir=-1, lvl=l2, stop=h2, tgt_dist=pole, pat="flag"))
        # ---- 4. double top / double bottom: two equal extremes, neckline = swing between them
        p3 = p[-3:]
        if p3[0][2] == 1 and p3[2][2] == 1 and abs(p3[0][1] - p3[2][1]) <= tol * a_ and up_before:
            top, neck = max(p3[0][1], p3[2][1]), p3[1][1]
            S.append(dict(t=p3[2][3], dir=-1, lvl=neck, stop=top, tgt_dist=top - neck, pat="double"))
        if p3[0][2] == -1 and p3[2][2] == -1 and abs(p3[0][1] - p3[2][1]) <= tol * a_ and dn_before:
            bot, neck = min(p3[0][1], p3[2][1]), p3[1][1]
            S.append(dict(t=p3[2][3], dir=1, lvl=neck, stop=bot, tgt_dist=neck - bot, pat="double"))
        # ---- 5. head & shoulders / inverse: S1 H S2 with H the extreme, shoulders similar, neckline = two troughs
        p5 = p[-5:]
        if [x[2] for x in p5] == [1, -1, 1, -1, 1]:
            s1, n1, hd, n2, s2 = (x[1] for x in p5)
            if hd > s1 and hd > s2 and abs(s1 - s2) <= 2 * tol * a_ + 0.3 * (hd - min(n1, n2)):
                neck = min(n1, n2)
                S.append(dict(t=p5[-1][3], dir=-1, lvl=neck, stop=s2, tgt_dist=hd - max(n1, n2), pat="hns"))
        if [x[2] for x in p5] == [-1, 1, -1, 1, -1]:
            s1, n1, hd, n2, s2 = (x[1] for x in p5)
            if hd < s1 and hd < s2 and abs(s1 - s2) <= 2 * tol * a_ + 0.3 * (max(n1, n2) - hd):
                neck = max(n1, n2)
                S.append(dict(t=p5[-1][3], dir=1, lvl=neck, stop=s2, tgt_dist=min(n1, n2) - hd, pat="hns"))
    return S, (o, h, l, c, atr)


def run_market(args):
    m, P = args
    d = load(m, P["tf"])
    setups, (o, h, l, c, atr) = find_setups(d, P)
    sp = d["spread"].to_numpy() if "spread" in d else None
    n = len(c)
    trades, busy = [], -1
    setups.sort(key=lambda s: s["t"])
    for s in setups:
        if P["pats"] and s["pat"] not in P["pats"]:
            continue
        t0 = max(s["t"], busy + 1)
        dr, lvl = s["dir"], s["lvl"]
        e_i = None
        for k in range(t0, min(n - 1, s["t"] + P["win"])):
            if (c[k] > lvl) if dr == 1 else (c[k] < lvl):
                e_i = k; break
            if (c[k] < s["stop"]) if dr == 1 else (c[k] > s["stop"]):
                break
        if e_i is None:
            continue
        if P.get("retest"):                    # wait for a pullback that touches the level, then a close back beyond it
            b_i, e_i, touched = e_i, None, False
            for k in range(b_i + 1, min(n - 1, b_i + P["rwin"])):
                if (c[k] < s["stop"]) if dr == 1 else (c[k] > s["stop"]):
                    break
                if (l[k] <= lvl) if dr == 1 else (h[k] >= lvl):
                    touched = True
                if touched and ((c[k] > lvl and c[k] > o[k]) if dr == 1 else (c[k] < lvl and c[k] < o[k])):
                    e_i = k; break
            if e_i is None:
                continue
        e = c[e_i]
        stop = s["stop"] - dr * P["slbuf"] * atr[e_i]
        rp = (e - stop) * dr
        if rp <= 0 or rp / e < 0.0008:
            continue
        tgt = e + dr * (s["tgt_dist"] if P["tp"] == "measured" else P["tp"] * rp)
        res = None
        for k in range(e_i + 1, min(n, e_i + P["maxbars"])):
            if (l[k] <= stop) if dr == 1 else (h[k] >= stop):
                px = min(o[k], stop) if dr == 1 else max(o[k], stop)
                res = (px, "sl"); break
            if (h[k] >= tgt) if dr == 1 else (l[k] <= tgt):
                res = (tgt, "tp"); break
        if res is None:
            k = min(n - 1, e_i + P["maxbars"] - 1); res = (c[k], "time")
        g = dr * (res[0] - e) / rp
        if sp is not None:
            fee = (sp[e_i] + 0.0002 * e) / rp
        else:
            fee = (0.0007 * e + (0.0002 if res[1] == "tp" else 0.001) * res[0]) / rp
        trades.append(dict(mkt=m, t=d.index[e_i], pat=s["pat"], dir=dr, rg=g, rn=g - fee, exit=res[1], tgtR=abs(tgt - e) / rp,
                           stop_pct=rp / e * 100))
        busy = k
    return trades


BASE = dict(tf="1h", zz=3.0, flat=0.5, win=48, slbuf=0.2, tp="measured", maxbars=300, pats=None, retest=False, rwin=24)


def run(P, mk=MARKETS):
    with ProcessPoolExecutor(8) as ex:
        return pd.DataFrame([x for r in ex.map(run_market, [(m, P) for m in mk]) for x in r])


def summ(df):
    if df.empty:
        return dict(n=0)
    w = df.rn > 0
    pf = df.rn[w].sum() / -df.rn[~w].sum() if (~w).any() else np.inf
    return dict(n=len(df), win=round(w.mean() * 100, 1), g=round(df.rg.mean(), 3), net=round(df.rn.mean(), 3), pf=round(pf, 2),
                tgtR=round(df.tgtR.median(), 2), mk=f"{(df.groupby('mkt').rn.sum() > 0).sum()}/{df.mkt.nunique()}",
                yr=f"{(df.groupby(df.t.dt.year).rn.sum() > 0).sum()}/{df.t.dt.year.nunique()}")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rows = []
    for tf in ("15min", "1h", "4h"):
        for rt in (False, True):
            nm = f"{tf}_{'retest' if rt else 'close'}"
            df = run(dict(BASE, tf=tf, retest=rt))
            df.to_csv(OUT / f"tr_{nm}.csv", index=False)
            s = dict(v=f"ALL_{nm}", **summ(df)); rows.append(s); print(s, flush=True)
            for pt, g in df.groupby("pat"):
                s = dict(v=f"{pt}_{nm}", **summ(g)); rows.append(s); print("   ", s, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
