"""Tanisha Garg 5-minute 20 EMA scalping. Rules: RULES.md. python bt.py"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

D5 = Path(r"data/orb/data")
OUT = Path(__file__).parent / "out"
MARKETS = {"NAS": "NAS100", "GOLD": "XAUUSD", "BTC": "BTCUSDT", "ETH": "ETHUSDT"}


def load(m, tf):
    d = pd.read_parquet(D5 / f"{MARKETS[m]}_5m.parquet")
    d.index = pd.to_datetime(d.index)
    if tf != "5min":
        d = d.resample(tf).agg(dict(o="first", h="max", l="min", c="last", spread="mean")).dropna()
    return d


def run_market(args):
    m, P = args
    d = load(m, P["tf"])
    if m == "NAS" and P["session"]:
        ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
        mins = ny.hour * 60 + ny.minute
        d = d[(mins >= 570) & (mins < 960)]
        day = ny[(mins >= 570) & (mins < 960)].date
    else:
        day = None
    o, h, l, c = (d[k].to_numpy(float) for k in "ohlc")
    sp = d["spread"].to_numpy(float)
    ema = pd.Series(c).ewm(span=20, adjust=False).mean().to_numpy()
    n = len(c)
    crypto = m in ("BTC", "ETH")
    trades = []
    t = 21
    while t < n - 3:
        dr = 0
        if c[t] > o[t] and c[t] > ema[t] and (o[t] < ema[t] or c[t - 1] < ema[t - 1]):
            dr = 1
        elif c[t] < o[t] and c[t] < ema[t] and (o[t] > ema[t] or c[t - 1] > ema[t - 1]):
            dr = -1
        if dr == 0:
            t += 1
            continue
        # step 2: opposite-colour candle within next 2 that doesn't close beyond EMA
        ref = None
        for k in (t + 1, t + 2):
            if (c[k] < ema[k]) if dr == 1 else (c[k] > ema[k]):
                break
            if (c[k] < o[k]) if dr == 1 else (c[k] > o[k]):
                ref = k
                break
        if ref is None:
            t += 1
            continue
        lvl = h[ref] if dr == 1 else l[ref]
        e_i = None
        for k in range(ref + 1, min(n - 1, ref + 1 + P["valid"])):
            if day is not None and day[k] != day[ref]:
                break
            if (h[k] >= lvl) if dr == 1 else (l[k] <= lvl):
                e_i = k
                break
            if (c[k] < ema[k]) if dr == 1 else (c[k] > ema[k]):
                break
        if e_i is None:
            t = ref + 1
            continue
        e = max(o[e_i], lvl) if dr == 1 else min(o[e_i], lvl)
        stop_lvl = ema[e_i - 1]
        rp = (e - stop_lvl) * dr
        if rp <= 0 or rp / e < P["minrisk"]:
            t = e_i + 1
            continue
        tp = e + dr * P["tp"] * rp if P["tp"] else None
        res = None
        start = e_i if P["hard"] else e_i + 1
        for k in range(e_i, min(n, e_i + P["maxbars"])):
            if day is not None and day[k] != day[e_i]:
                res = (c[k - 1], "eod", k - 1); break
            if P["hard"] and k > e_i and ((l[k] <= stop_lvl) if dr == 1 else (h[k] >= stop_lvl)):
                px = min(o[k], stop_lvl) if dr == 1 else max(o[k], stop_lvl)
                res = (px, "sl", k); break
            if tp is not None and k > e_i and ((h[k] >= tp) if dr == 1 else (l[k] <= tp)):
                res = (tp, "tp", k); break
            if not P["hard"] and ((c[k] < ema[k]) if dr == 1 else (c[k] > ema[k])):
                res = (c[k], "ema", k); break
        if res is None:
            k = min(n - 1, e_i + P["maxbars"] - 1); res = (c[k], "time", k)
        px, ex, k = res
        g = dr * (px - e) / rp
        if crypto:
            fee = (0.0007 * e + (0.0002 if ex == "tp" else 0.001) * px) / rp
        else:
            fee = (sp[e_i] + 0.0001 * e) / rp
        trades.append(dict(mkt=m, t=d.index[e_i], dir=dr, rg=g, rn=g - fee, exit=ex, bars=k - e_i, risk_pct=rp / e * 100,
                           fee_R=fee))
        t = k + 1
    return trades


BASE = dict(tf="5min", tp=3.0, hard=False, valid=20, maxbars=300, minrisk=0.0002, session=True)


def run(P, mk=tuple(MARKETS)):
    with ProcessPoolExecutor(4) as ex:
        return pd.DataFrame([x for r in ex.map(run_market, [(m, P) for m in mk]) for x in r])


def summ(df):
    if df.empty:
        return dict(n=0)
    w = df.rn > 0
    pf = df.rn[w].sum() / -df.rn[~w].sum() if (~w).any() else np.inf
    return dict(n=len(df), win=round(w.mean() * 100, 1), g=round(df.rg.mean(), 3), net=round(df.rn.mean(), 3), pf=round(pf, 2),
                fee=round(df.fee_R.median(), 3), risk=round(df.risk_pct.median(), 3),
                mk=f"{(df.groupby('mkt').rn.sum() > 0).sum()}/{df.mkt.nunique()}",
                yr=f"{(df.groupby(df.t.dt.year).rn.sum() > 0).sum()}/{df.t.dt.year.nunique()}")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rows = []
    jobs = [("main_tp3_emaclose", {}), ("tp1", dict(tp=1.0)), ("tp2", dict(tp=2.0)), ("no_tp_ride", dict(tp=None)),
            ("hardstop_tp3", dict(hard=True)), ("hardstop_tp2", dict(hard=True, tp=2.0)), ("hardstop_tp1", dict(hard=True, tp=1.0)),
            ("tf15_tp3", dict(tf="15min")), ("nas_24h", dict(session=False))]
    for nm, kw in jobs:
        df = run(dict(BASE, **kw))
        df.to_csv(OUT / f"tr_{nm}.csv", index=False)
        s = dict(v=nm, **summ(df)); rows.append(s); print(s, flush=True)
        for mk, g in df.groupby("mkt"):
            print("    ", mk, summ(g), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
