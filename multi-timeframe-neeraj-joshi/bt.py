"""Neeraj Joshi MTF (daily PDH/PDL + 4h BOS bias + 15m sweep/CISD entry). Rules: RULES.md. python bt.py"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

DC = Path(r"data/futures/intraday/data")
D5 = Path(r"data/orb/data")
OUT = Path(__file__).parent / "out"
COINS = ["BTC", "ETH", "SOL", "XRP", "BNB", "ADA", "DOGE", "AVAX", "LINK", "DOT", "LTC", "BCH", "TRX", "ATOM", "ETC", "FIL", "NEAR",
         "UNI", "XLM", "ALGO"]
MARKETS = COINS + ["GOLD", "NAS"]


def load(m, tf):
    if m in ("GOLD", "NAS"):
        d = pd.read_parquet(D5 / f"{'XAUUSD' if m == 'GOLD' else 'NAS100'}_5m.parquet")
        d.index = pd.to_datetime(d.index)
        d = d.resample(tf).agg(dict(o="first", h="max", l="min", c="last", spread="mean")).dropna()
    else:
        d = pd.read_parquet(DC / f"{m}USDT_15m.parquet")
        d.index = pd.to_datetime(d.t, unit="ms") if np.issubdtype(d.t.dtype, np.number) else pd.to_datetime(d.t)
        d = d[["o", "h", "l", "c"]].astype(float)
        if tf != "15min":
            d = d.resample(tf).agg(dict(o="first", h="max", l="min", c="last")).dropna()
        d["spread"] = 0.0
    return d


def bias_series(d, idx, piv, tfb):
    b = d.resample(tfb).agg(dict(o="first", h="max", l="min", c="last")).dropna()
    h, l, c = b.h.to_numpy(), b.l.to_numpy(), b.c.to_numpy()
    n = len(b)
    st = np.zeros(n)
    sh = sl = np.nan
    s = 0
    for i in range(n):
        j = i - piv  # pivot confirmed at i
        if j - piv >= 0:
            if h[j] == h[j - piv:j + piv + 1].max():
                sh = h[j]
            if l[j] == l[j - piv:j + piv + 1].min():
                sl = l[j]
        if not np.isnan(sh) and c[i] > sh:
            s = 1
        elif not np.isnan(sl) and c[i] < sl:
            s = -1
        st[i] = s
    # value known at the CLOSE of each bar -> available from next bar open
    ser = pd.Series(st, index=b.index + pd.Timedelta(tfb))
    return ser.reindex(idx, method="ffill").fillna(0).to_numpy()


def run_market(args):
    m, P = args
    d = load(m, P["tf"])
    if P.get("years"):
        d = d[d.index >= P["years"]]
    o, h, l, c, sp = (d[k].to_numpy(float) for k in ("o", "h", "l", "c", "spread"))
    idx = d.index
    day = idx.floor("D")
    dd = d.groupby(day).agg(H=("h", "max"), L=("l", "min"))
    pdh = dd.H.shift(1).reindex(day).to_numpy()
    pdl = dd.L.shift(1).reindex(day).to_numpy()
    bias = bias_series(d, idx, P["piv"], P["tfb"]) if P["bias"] != "none" else np.zeros(len(c))
    if P["bias"] == "flip":
        bias = -bias
    crypto = m not in ("GOLD", "NAS")
    rng = np.random.default_rng(P.get("seed", 0)) if P.get("rand") else None
    n = len(c)
    maxb = int(pd.Timedelta("3D") / pd.Timedelta(P["tf"]))
    trades = []
    busy_until = -1
    for side in (-1, 1):
        lvl_arr = pdh if side == -1 else pdl
        i = 1
        done_day = None
        while i < n - 1:
            dy = day[i]
            if done_day == dy or np.isnan(lvl_arr[i]) or i <= busy_until and P["one_pos"]:
                i += 1
                continue
            need = -1 if side == -1 else 1
            if P["bias"] != "none" and bias[i] != need:
                i += 1
                continue
            lvl = lvl_arr[i]
            swept = (h[i] > lvl) if side == -1 else (l[i] < lvl)
            if not swept:
                i += 1
                continue
            # track sweep, wait for CISD on same day
            ext = h[i] if side == -1 else l[i]
            ext_i = i
            k = i
            ent = None
            while k < n - 1 and day[k] == dy:
                if side == -1:
                    if h[k] > ext:
                        ext, ext_i = h[k], k
                    # run of up-close candles ending at ext_i
                    r = ext_i
                    while r - 1 >= 0 and c[r - 1] > o[r - 1] and r - 1 > ext_i - 20:
                        r -= 1
                    cis = o[r] if c[ext_i] > o[ext_i] else min(o[r], o[ext_i])
                    if k > ext_i and c[k] < cis and c[k] < lvl:
                        ent = k; break
                else:
                    if l[k] < ext:
                        ext, ext_i = l[k], k
                    r = ext_i
                    while r - 1 >= 0 and c[r - 1] < o[r - 1] and r - 1 > ext_i - 20:
                        r -= 1
                    cis = o[r] if c[ext_i] < o[ext_i] else max(o[r], o[ext_i])
                    if k > ext_i and c[k] > cis and c[k] > lvl:
                        ent = k; break
                k += 1
            done_day = dy
            if ent is None:
                i = k + 1
                continue
            e = c[ent]
            dr = side if rng is None else rng.choice([-1, 1])
            rp = abs(ext - e)
            if rp < P["minrisk"] * e:
                rp = P["minrisk"] * e
            stop = e - dr * rp
            tp = e + dr * P["tp"] * rp
            res = None
            for j in range(ent + 1, min(n, ent + 1 + maxb)):
                if (l[j] <= stop) if dr == 1 else (h[j] >= stop):
                    res = (min(o[j], stop) if dr == 1 else max(o[j], stop), "sl", j); break
                if (h[j] >= tp) if dr == 1 else (l[j] <= tp):
                    res = (tp, "tp", j); break
            if res is None:
                j = min(n - 1, ent + maxb); res = (c[j], "time", j)
            px, ex, j = res
            g = dr * (px - e) / rp
            if crypto:
                fee = (0.0007 * e + (0.0002 if ex == "tp" else 0.001) * px) / rp
            else:
                fee = (sp[ent] + 0.0001 * e) / rp
            trades.append(dict(mkt=m, side="short" if side == -1 else "long", t=idx[ent], dir=dr, rg=g, rn=g - fee, exit=ex,
                               bars=j - ent, risk_pct=rp / e * 100, fee_R=fee))
            busy_until = j
            i = k + 1
    return trades


BASE = dict(tf="15min", tfb="4h", piv=2, tp=2.0, minrisk=0.0005, bias="bos", one_pos=False)


def run(P, mk=tuple(MARKETS)):
    with ProcessPoolExecutor(6) as ex:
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


JOBS = [("main", {}), ("tp1", dict(tp=1.0)), ("tp3", dict(tp=3.0)), ("no_bias", dict(bias="none")), ("bias_flip", dict(bias="flip")),
        ("bias_1d", dict(tfb="1D")), ("bias_1h", dict(tfb="1h")), ("piv3", dict(piv=3)), ("entry_5m", dict(tf="5min")),
        ("entry_1h", dict(tf="1h")), ("one_pos", dict(one_pos=True))]

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rows = []
    for nm, kw in JOBS:
        P = dict(BASE, **kw)
        mk = tuple(MARKETS) if P["tf"] != "5min" else ("GOLD", "NAS")
        df = run(P, mk)
        df.to_csv(OUT / f"tr_{nm}.csv", index=False)
        s = dict(v=nm, **summ(df)); rows.append(s); print(s, flush=True)
        if nm == "main":
            for k, g in df.groupby("mkt"):
                print("    ", k, summ(g), flush=True)
            for k, g in df.groupby("side"):
                print("    ", k, summ(g), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
