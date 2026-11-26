"""P4 Provider intraday crypto strategy backtest (rules: RULES.md). python bt.py [variant ...]"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(r"data/futures/intraday/data")
OUT = Path(__file__).parent / "out"
COINS = "ADA ALGO ATOM AVAX BCH BNB BTC DOT ETC ETH FIL LINK LTC NEAR SOL TRX UNI XLM XRP".split()
TAKER, SLIP, STOPX, MAKER = 0.0005, 0.0002, 0.0003, 0.0002

BASE = dict(piv=3, vdrop=0.70, vcap=2.0, tol=0.25, need_bos=True, tp1=1.0, tp2=2.0, part=0.5,
            slbuf=0.1, refwin=10, fillwin=3, tf="15m", sl_first=True)
VARIANTS = {
    "main": {},
    "piv2": dict(piv=2), "piv5": dict(piv=5),
    "novdrop": dict(vdrop=99.0), "nocap": dict(vcap=1e9),
    "tol0": dict(tol=0.0), "tol05": dict(tol=0.5),
    "choch_ok": dict(need_bos=False),
    "tp_1R": dict(tp1=1.0, tp2=1.0, part=1.0), "tp_2R": dict(tp1=2.0, tp2=2.0, part=1.0),
    "slbuf0": dict(slbuf=0.0), "slbuf03": dict(slbuf=0.3),
    "tf1h": dict(tf="1h"), "tp_first": dict(sl_first=False),
    "vdrop_lower": dict(vdrop=1.0), "sl_poi2": dict(sl_poi2=True),
    "his_example": dict(vdrop=1.0, sl_poi2=True, need_bos=False),
}


def load(coin, tf):
    d = pd.read_parquet(DATA / f"{coin}USDT_15m.parquet")
    d["t"] = pd.to_datetime(d["t"], unit="ms", utc=True)
    d = d.set_index("t")
    if tf == "1h":
        d = d.resample("1h").agg(dict(o="first", h="max", l="min", c="last", v="sum")).dropna()
    return d


def run_coin(args):
    coin, P = args
    d = load(coin, P["tf"])
    o, h, l, c, v = (d[k].to_numpy(float) for k in "ohlcv")
    n = len(d)
    tr = np.maximum(h - l, np.maximum(abs(h - np.roll(c, 1)), abs(l - np.roll(c, 1))))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    vma = pd.Series(v).rolling(14).mean().to_numpy()
    p = P["piv"]
    hmax = pd.Series(h).rolling(2 * p + 1, center=True).max().to_numpy()
    lmin = pd.Series(l).rolling(2 * p + 1, center=True).min().to_numpy()
    is_ph = h == hmax
    is_pl = l == lmin

    sh = sl = None          # latest confirmed swing (price, idx); None once broken
    last_sh_any = None      # latest confirmed swing high price (even if broken) for POI2
    last_sl_any = None
    bdir, bcount = 0, 0
    setup = None            # dict(dir, poi1, poi2, bos, armed, ref)
    pend = None             # dict(dir, entry, sl, exp)
    pos = None
    trades = []

    def close_trade(pos, legs, t):
        # legs: list of (fraction, exit_price, kind)
        e, rp, dr = pos["entry"], pos["rp"], pos["dir"]
        g = sum(f * dr * (x - e) / rp for f, x, _ in legs)
        cost = (TAKER + SLIP) * e / rp
        for f, x, k in legs:
            cost += f * (MAKER if k == "tp" else TAKER + SLIP + STOPX) * x / rp
        trades.append(dict(coin=coin, t=d.index[pos["t0"]], t1=d.index[t], dir=dr, rg=g, rn=g - cost,
                           stop_pct=rp / e * 100))

    for t in range(30, n):
        # --- manage open position
        if pos is not None:
            dr, e, rp = pos["dir"], pos["entry"], pos["rp"]
            adv = h[t] if dr == -1 else l[t]       # adverse extreme
            fav = l[t] if dr == -1 else h[t]
            hit_sl = (adv >= pos["sl"]) if dr == -1 else (adv <= pos["sl"])
            tp1 = e + dr * P["tp1"] * rp
            tp2 = e + dr * P["tp2"] * rp
            reach = lambda lvl: (fav <= lvl) if dr == -1 else (fav >= lvl)
            if not pos["tp1_done"]:
                if hit_sl and (P["sl_first"] or not reach(tp1)):
                    px = o[t] if ((o[t] >= pos["sl"]) if dr == -1 else (o[t] <= pos["sl"])) else pos["sl"]
                    close_trade(pos, [(1.0, px, "sl")], t); pos = None
                elif reach(tp1):
                    pos["legs"].append((P["part"], tp1, "tp")); pos["tp1_done"] = True; pos["sl"] = e
                    if P["part"] >= 1.0:
                        close_trade(pos, pos["legs"], t); pos = None
                    elif reach(tp2):
                        pos["legs"].append((1 - P["part"], tp2, "tp")); close_trade(pos, pos["legs"], t); pos = None
            else:
                if hit_sl:
                    pos["legs"].append((1 - P["part"], e, "sl")); close_trade(pos, pos["legs"], t); pos = None
                elif reach(tp2):
                    pos["legs"].append((1 - P["part"], tp2, "tp")); close_trade(pos, pos["legs"], t); pos = None
        # --- pending stop order
        if pend is not None and pos is None:
            if t > pend["exp"]:
                pend = None
            elif (l[t] <= pend["entry"]) if pend["dir"] == -1 else (h[t] >= pend["entry"]):
                dr = pend["dir"]
                e = min(pend["entry"], o[t]) if dr == -1 else max(pend["entry"], o[t])
                rp = abs(pend["sl"] - e)
                if rp > 0 and ((pend["sl"] > e) if dr == -1 else (pend["sl"] < e)):
                    pos = dict(dir=dr, entry=e, sl=pend["sl"], rp=rp, t0=t, tp1_done=False, legs=[])
                    # same-bar stop check (conservative)
                    if P["sl_first"] and ((h[t] >= pos["sl"]) if dr == -1 else (l[t] <= pos["sl"])):
                        close_trade(pos, [(1.0, pos["sl"], "sl")], t); pos = None
                pend = None
        # --- confirm pivots at t-p
        j = t - p
        if is_ph[j]:
            sh = (h[j], j); last_sh_any = (h[j], j)
        if is_pl[j]:
            sl = (l[j], j); last_sl_any = (l[j], j)
        # --- structure breaks (close beyond swing)
        new = None
        if sl is not None and c[t] < sl[0]:
            bcount = bcount + 1 if bdir == -1 else 1; bdir = -1
            new = (-1, sl[0], last_sh_any[0] if last_sh_any else None); sl = None
        elif sh is not None and c[t] > sh[0]:
            bcount = bcount + 1 if bdir == 1 else 1; bdir = 1
            new = (1, sh[0], last_sl_any[0] if last_sl_any else None); sh = None
        dbg = P.get("dbg") and str(d.index[t])[:10] == P["dbg"]
        if new is not None and dbg:
            print(d.index[t], "BREAK dir", new[0], "lvl", new[1], "poi2", new[2], "count", bcount)
        if new is not None:
            if (bcount >= 2 or not P["need_bos"]) and new[2] is not None and (new[2] - new[1]) * new[0] < 0:
                setup = dict(dir=new[0], poi1=new[1], poi2=new[2], bos=t, armed=False, ref=None)
            else:
                setup = None
            continue
        if setup is None or pos is not None or pend is not None or np.isnan(atr[t]) or np.isnan(vma[t]):
            continue
        dr, a = setup["dir"], atr[t]
        # invalidation beyond POI2
        if (c[t] > setup["poi2"] + P["tol"] * a) if dr == -1 else (c[t] < setup["poi2"] - P["tol"] * a):
            setup = None
            continue
        if not setup["armed"]:
            setup["armed"] = (h[t] >= setup["poi1"] - P["tol"] * a) if dr == -1 else (l[t] <= setup["poi1"] + P["tol"] * a)
        if not setup["armed"]:
            continue
        ref = setup["ref"]
        if ref is not None and t - ref > P["refwin"]:
            setup["ref"] = ref = None
        counter = (c[t] > o[t]) if dr == -1 else (c[t] < o[t])
        withbar = (c[t] < o[t]) if dr == -1 else (c[t] > o[t])
        if ref is not None and withbar and ((c[t] < l[ref]) if dr == -1 else (c[t] > h[ref])):
            if dbg:
                print(d.index[t], "BREAK-OF-REF", d.index[ref], "vol", v[t], "ref vol", v[ref])
            if v[t] <= P["vdrop"] * v[ref]:
                ext = h[setup["bos"]:t + 1].max() if dr == -1 else l[setup["bos"]:t + 1].min()
                if P.get("sl_poi2"):
                    ext = max(ext, setup["poi2"]) if dr == -1 else min(ext, setup["poi2"])
                stop = ext - dr * P["slbuf"] * a
                pend = dict(dir=dr, entry=l[t] if dr == -1 else h[t], sl=stop, exp=t + P["fillwin"])
            setup["ref"] = None
            continue
        if counter and vma[t] <= v[t] < P["vcap"] * vma[t]:
            setup["ref"] = t
            if dbg:
                print(d.index[t], "REF vol", v[t], "vma", round(vma[t]))
    return trades


def run(name):
    P = dict(BASE, **VARIANTS[name])
    with ProcessPoolExecutor(8) as ex:
        res = list(ex.map(run_coin, [(cn, P) for cn in COINS]))
    df = pd.DataFrame([x for r in res for x in r])
    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / f"trades_{name}.csv", index=False)
    return df


def summ(df):
    if df.empty:
        return dict(n=0)
    w = df.rn > 0
    pf = df.rn[w].sum() / -df.rn[~w].sum() if (~w).any() else np.inf
    return dict(n=len(df), win=round(w.mean() * 100, 1), avg_gross=round(df.rg.mean(), 3), avg_net=round(df.rn.mean(), 3),
                pf=round(pf, 2), tot_net=round(df.rn.sum(), 1), stop_pct=round(df.stop_pct.median(), 2),
                coins_pos=f"{(df.groupby('coin').rn.sum() > 0).sum()}/{df.coin.nunique()}",
                yrs_pos=f"{(df.groupby(df.t.dt.year).rn.sum() > 0).sum()}/{df.t.dt.year.nunique()}")


if __name__ == "__main__":
    names = sys.argv[1:] or list(VARIANTS)
    rows = []
    for nm in names:
        df = run(nm)
        s = dict(variant=nm, **summ(df)); rows.append(s); print(s, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
