"""5 EMA Game Changer (Subasish Pani). Rules: RULES.md. python bt.py"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

D5 = Path(r"data/orb/data")
OUT = Path(__file__).parent / "out"
MARKETS = {"NAS": "NAS100", "GOLD": "XAUUSD", "BTC": "BTCUSDT", "ETH": "ETHUSDT"}


def load(m, tf, session):
    d = pd.read_parquet(D5 / f"{MARKETS[m]}_5m.parquet")
    d.index = pd.to_datetime(d.index)
    if m == "NAS" and session:
        ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
        mins = ny.hour * 60 + ny.minute
        keep = (mins >= 570) & (mins < 960)
        d = d[keep].copy()
        if tf != "5min":  # session 09:30 NY = :30 UTC -> 15m aligned; 60m bars offset by 30 min
            d = d.resample(tf, offset="30min" if tf == "60min" else None).agg(
                dict(o="first", h="max", l="min", c="last", spread="mean")).dropna()
        d["day"] = d.index.tz_localize("UTC").tz_convert("America/New_York").date
    else:
        if tf != "5min":
            d = d.resample(tf).agg(dict(o="first", h="max", l="min", c="last", spread="mean")).dropna()
        d["day"] = d.index.date
    return d


def run_side(m, P, side):
    tf = P["tf_sell"] if side == -1 else P["tf_buy"]
    d = load(m, tf, P["session"])
    o, h, l, c = (d[k].to_numpy(float) for k in "ohlc")
    sp = d["spread"].to_numpy(float)
    day = d["day"].to_numpy()
    ema = pd.Series(c).ewm(span=P["ema"], adjust=False).mean().to_numpy()
    n = len(c)
    crypto = m in ("BTC", "ETH")
    rng = np.random.default_rng(P.get("seed", 0)) if P.get("rand") else None
    trades, sl_today, cur_day = [], 0, None
    t = P["ema"] + 1
    while t < n - 1:
        if day[t] != cur_day:
            cur_day, sl_today = day[t], 0
        a = t - 1  # alert = previous candle
        if side == -1:
            alert = c[a] > ema[a] and l[a] > ema[a]
        else:
            alert = c[a] < ema[a] and h[a] < ema[a]
        if not alert or day[a] != day[t] and P["session"] and m == "NAS" or (P["maxsl"] and sl_today >= P["maxsl"]):
            t += 1
            continue
        lvl = l[a] if side == -1 else h[a]
        hit = (l[t] < lvl) if side == -1 else (h[t] > lvl)
        if not hit:
            t += 1
            continue
        e = min(o[t], lvl) if side == -1 else max(o[t], lvl)
        dr = side
        if rng is not None:
            dr = rng.choice([-1, 1])
        stop = h[a] if side == -1 else l[a]
        rp = abs(e - stop)
        if P["minrisk"] and rp < P["minrisk"] * e:
            rp = P["minrisk"] * e
        if rp <= 0:
            t += 1
            continue
        stop = e - dr * rp
        tp = e + dr * P["tp"] * rp if P["tp"] else None
        res = None
        for k in range(t, min(n, t + P["maxbars"])):
            if day[k] != day[t] and m == "NAS" and P["session"]:
                res = (c[k - 1], "eod", k - 1); break
            if (l[k] <= stop) if dr == 1 else (h[k] >= stop):
                px = stop if k == t else (min(o[k], stop) if dr == 1 else max(o[k], stop))
                res = (px, "sl", k); break
            if tp is not None and k > t and ((h[k] >= tp) if dr == 1 else (l[k] <= tp)):
                res = (tp, "tp", k); break
            if P["trail"] and k > t:  # exit on close back across EMA
                if (c[k] < ema[k]) if dr == 1 else (c[k] > ema[k]):
                    res = (c[k], "trail", k); break
        if res is None:
            k = min(n - 1, t + P["maxbars"] - 1); res = (c[k], "time", k)
        px, ex, k = res
        g = dr * (px - e) / rp
        if crypto:
            fee = (0.0007 * e + (0.0002 if ex == "tp" else 0.001) * px) / rp
        else:
            fee = (sp[t] + 0.0001 * e) / rp
        if ex == "sl":
            sl_today += 1
        trades.append(dict(mkt=m, side="sell" if side == -1 else "buy", t=d.index[t], dir=dr, rg=g, rn=g - fee, exit=ex,
                           bars=k - t, risk_pct=rp / e * 100, fee_R=fee))
        t = k + 1
    return trades


def run_market(args):
    m, P = args
    out = []
    for s in P["sides"]:
        out += run_side(m, P, s)
    return out


BASE = dict(tf_sell="5min", tf_buy="15min", ema=5, tp=3.0, minrisk=0.0008, maxsl=3, maxbars=400, session=True, trail=False,
            sides=(-1, 1))


def run(P, mk=tuple(MARKETS)):
    with ProcessPoolExecutor(4) as ex:
        return pd.DataFrame([x for r in ex.map(run_market, [(m, P) for m in mk]) for x in r])


def summ(df):
    if df.empty:
        return dict(n=0)
    w = df.rn > 0
    pf = df.rn[w].sum() / -df.rn[~w].sum() if (~w).any() else np.inf
    return dict(n=len(df), win=round((df.rg > 0).mean() * 100, 1), g=round(df.rg.mean(), 3), net=round(df.rn.mean(), 3),
                pf=round(pf, 2), fee=round(df.fee_R.median(), 3), risk=round(df.risk_pct.median(), 3),
                mk=f"{(df.groupby('mkt').rn.sum() > 0).sum()}/{df.mkt.nunique()}",
                yr=f"{(df.groupby(df.t.dt.year).rn.sum() > 0).sum()}/{df.t.dt.year.nunique()}")


JOBS = [("main", {}), ("sell_only", dict(sides=(-1,))), ("buy_only", dict(sides=(1,))),
        ("tp1", dict(tp=1.0)), ("tp2", dict(tp=2.0)), ("tp5", dict(tp=5.0)), ("trail_ema", dict(tp=None, trail=True)),
        ("no_minrisk", dict(minrisk=0)), ("no_maxsl", dict(maxsl=0)), ("both_15m", dict(tf_sell="15min")),
        ("both_5m", dict(tf_buy="5min")), ("both_1h", dict(tf_sell="60min", tf_buy="60min")), ("nas_24h", dict(session=False))]

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rows = []
    for nm, kw in JOBS:
        df = run(dict(BASE, **kw))
        df.to_csv(OUT / f"tr_{nm}.csv", index=False)
        s = dict(v=nm, **summ(df)); rows.append(s); print(s, flush=True)
        if nm == "main":
            for mk, g in df.groupby("mkt"):
                print("    ", mk, summ(g), flush=True)
            for sd, g in df.groupby("side"):
                print("    ", sd, summ(g), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
