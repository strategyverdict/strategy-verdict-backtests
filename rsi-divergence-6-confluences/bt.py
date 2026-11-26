"""The Moving Average RSI-divergence + confluences backtest. See RULES.md. python bt.py"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

CRY = Path(r"data/futures/intraday/data")
GOLD = Path(r"data/orb/data/XAUUSD_5m.parquet")
OUT = Path(__file__).parent / "out"
COINS = "BTC ETH SOL XRP BNB ADA AVAX LINK DOT LTC BCH ETC TRX XLM NEAR ATOM FIL UNI ALGO".split()
MARKETS = COINS + ["GOLD"]


def load(m, tf="15m"):
    if m == "GOLD":
        d = pd.read_parquet(GOLD)
        d.index = pd.to_datetime(d.index)
        d = d.resample("15min").agg(dict(o="first", h="max", l="min", c="last", spread="mean")).dropna()
    else:
        d = pd.read_parquet(CRY / f"{m}USDT_15m.parquet")
        d["t"] = pd.to_datetime(d["t"], unit="ms")
        d = d.set_index("t")[["o", "h", "l", "c"]]
    if tf == "1h":
        agg = dict(o="first", h="max", l="min", c="last")
        if "spread" in d:
            agg["spread"] = "mean"
        d = d.resample("1h").agg(agg).dropna()
    return d


def smma(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def rsi(c, n=14):
    dlt = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(dlt, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.clip(-dlt, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn)).to_numpy()


def costs(m, d):
    if m == "GOLD":
        sp = (d["spread"].to_numpy() if "spread" in d else np.zeros(len(d)))
        return dict(kind="gold", sp=sp, slip=0.0001)
    return dict(kind="crypto")


def run_market(args):
    m, P = args
    d = load(m, P["tf"])
    o, h, l, c = (d[k].to_numpy(float) for k in "ohlc")
    n = len(d)
    r = rsi(c)
    s21, s50, s200 = smma(c, 21), smma(c, 50), smma(c, 200)
    tr = np.maximum(h - l, np.maximum(abs(h - np.roll(c, 1)), abs(l - np.roll(c, 1))))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    C = costs(m, d)
    L, R = P["lbl"], P["lbr"]
    lvl = P["level"]
    trades = []
    prevH = prevL = None
    setups = []
    busy = -1
    rng = np.random.default_rng(hash(m) % 2**32)

    def fee(e, x, rp, kind):          # cost in R
        if C["kind"] == "crypto":
            f = (0.0007) * e + (0.0002 * x if kind == "tp" else 0.001 * x)
        else:
            f = C["sp"][min(ti, n - 1)] + 2 * C["slip"] * e
        return f / rp

    for t in range(300, n - 1):
        j = t - R
        # ---- new RSI pivots -> divergences
        w = r[j - L:j + R + 1]
        if r[j] == w.max():
            cur = (j, r[j], h[j])
            if prevH and 5 <= j - prevH[0] <= 60 and cur[2] > prevH[2] and cur[1] < prevH[1]:
                setups.append(dict(dir=-1, p=prevH[0], j=j, t0=t, ext=h[prevH[0]:t + 1].max(), mid=l[prevH[0]:j + 1].min(), brk=-1))
            prevH = cur
        if r[j] == w.min():
            cur = (j, r[j], l[j])
            if prevL and 5 <= j - prevL[0] <= 60 and cur[2] < prevL[2] and cur[1] > prevL[1]:
                setups.append(dict(dir=1, p=prevL[0], j=j, t0=t, ext=l[prevL[0]:t + 1].min(), mid=h[prevL[0]:j + 1].max(), brk=-1))
            prevL = cur
        if not setups:
            continue
        keep = []
        for s in setups:
            dr = s["dir"]
            if t - s["t0"] > P["win"]:
                continue
            s["ext"] = max(s["ext"], h[t]) if dr == -1 else min(s["ext"], l[t])
            if (c[t] > s["ext"]) if dr == -1 else (c[t] < s["ext"]):
                continue
            below21 = c[t] < s21[t] if dr == -1 else c[t] > s21[t]
            if below21 and s["brk"] < 0:
                s["brk"] = t
            ok = True
            if lvl >= 1:
                ok &= (r[t] < 50) if dr == -1 else (r[t] > 50)
            if lvl >= 2:
                ok &= (c[t] < s["mid"]) if dr == -1 else (c[t] > s["mid"])
            if lvl >= 3:
                ok &= below21 and ((c[t] < s50[t]) if dr == -1 else (c[t] > s50[t]))
                if s["brk"] >= 0 and t > s["brk"]:
                    seg = slice(s["brk"] + 1, t + 1)
                    ok &= bool(((h[seg] >= s21[seg]) if dr == -1 else (l[seg] <= s21[seg])).any())
                else:
                    ok = False
            if lvl >= 4:
                three = all((c[k] > o[k]) if dr == -1 else (c[k] < o[k]) for k in (t - 3, t - 2, t - 1))
                ok &= three and ((c[t] < o[t - 3]) if dr == -1 else (c[t] > o[t - 3]))
            if lvl == 0:
                ok = t == s["t0"]
            if ok and t > busy:
                e = c[t]
                sl = s["ext"] + P["slbuf"] * atr[t] if dr == -1 else s["ext"] - P["slbuf"] * atr[t]
                rp = abs(e - sl)
                if rp <= 0 or rp / e < 0.0005:
                    continue
                if P["tp"] == "ma200":
                    tp = s200[t]
                    if (e - tp) * dr * -1 < 0.5 * rp:     # target must be >= 0.5R in trade direction
                        continue
                else:
                    tp = e + dr * P["tp"] * rp
                if P.get("random"):
                    dr = int(rng.choice([-1, 1])); sl = e - dr * rp
                    tp = e + dr * abs(tp - e)
                res = None
                for k in range(t + 1, min(n, t + P["maxbars"])):
                    hs = (h[k] >= sl) if dr == -1 else (l[k] <= sl)
                    ht = (l[k] <= tp) if dr == -1 else (h[k] >= tp)
                    if hs:
                        px = max(o[k], sl) if dr == -1 else min(o[k], sl)
                        res = (dr * (px - e) / rp, px, "sl"); break
                    if ht:
                        res = (dr * (tp - e) / rp, tp, "tp"); break
                if res is None:
                    k = min(n - 1, t + P["maxbars"] - 1)
                    res = (dr * (c[k] - e) / rp, c[k], "time")
                ti = t
                cr = fee(e, res[1], rp, res[2])
                trades.append(dict(mkt=m, t=d.index[t], dir=dr, rg=res[0], rn=res[0] - cr, exit=res[2], bars=k - t,
                                   stop_pct=rp / e * 100, tpR=abs(tp - e) / rp))
                busy = k
                setups = []
                keep = []
                break
            keep.append(s)
        else:
            setups = keep
    return trades


BASE = dict(lbl=5, lbr=5, win=96, slbuf=0.1, tp="ma200", maxbars=500, level=4, tf="15m")


def run(P, mkts=MARKETS):
    with ProcessPoolExecutor(8) as ex:
        return pd.DataFrame([x for r in ex.map(run_market, [(m, P) for m in mkts]) for x in r])


def summ(df):
    if df.empty:
        return dict(n=0)
    w = df.rn > 0
    pf = df.rn[w].sum() / -df.rn[~w].sum() if (~w).any() else np.inf
    return dict(n=len(df), win=round(w.mean() * 100, 1), g=round(df.rg.mean(), 3), net=round(df.rn.mean(), 3), pf=round(pf, 2),
                tot=round(df.rn.sum(), 1), avgTP=round(df.tpR.mean(), 2), stop=round(df.stop_pct.median(), 2),
                mk=f"{(df.groupby('mkt').rn.sum() > 0).sum()}/{df.mkt.nunique()}",
                yr=f"{(df.groupby(df.t.dt.year).rn.sum() > 0).sum()}/{df.t.dt.year.nunique()}")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rows = []
    jobs = [(f"L{lv}_{tp}", dict(BASE, level=lv, tp=tp)) for tp in ("ma200", 2.0) for lv in range(5)]
    jobs += [("L4_1R", dict(BASE, tp=1.0)), ("L4_3R", dict(BASE, tp=3.0)), ("L4_1h", dict(BASE, tf="1h")),
             ("L4_random", dict(BASE, random=True)), ("L0_random_2R", dict(BASE, level=0, tp=2.0, random=True))]
    for nm, P in jobs:
        df = run(P)
        df.to_csv(OUT / f"tr_{nm}.csv", index=False)
        s = dict(v=nm, **summ(df)); rows.append(s); print(s, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
