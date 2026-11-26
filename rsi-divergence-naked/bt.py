"""A video circulated on WhatsApp: XRPUSDT 1h Binance, RSI(14) bullish divergence ("hidden bullish" in his words):
price goes down but RSI stays up -> buy on candle close, take ~1% and exit. No stop mentioned.
Divergence detection = TradingView built-in 'RSI Divergence' logic: RSI pivot lows (lbL, lbR), previous pivot within 5..60 bars.
 regular bull: price LL + RSI HL   |  hidden bull: price HL + RSI LL. Signal known at pivot+lbR bar close -> enter that close.
Costs: entry taker 0.05%+0.02% slip, TP maker 0.02%, SL/time exit taker+slip+0.03%."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(r"data/futures/data")
OUT = Path(__file__).parent / "out"
COINS = "XRP ADA ALGO ATOM AVAX BCH BNB BTC DOT ETC ETH FIL LINK LTC NEAR SOL TRX UNI XLM".split()
TAKER, SLIP, STOPX, MAKER = 0.0005, 0.0002, 0.0003, 0.0002


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn)).to_numpy()


def load(coin):
    d = pd.read_parquet(DATA / f"{coin}USDT_1h.parquet")
    tcol = d.columns[0]
    d["t"] = pd.to_datetime(d[tcol], unit="ms", utc=True) if np.issubdtype(d[tcol].dtype, np.number) else pd.to_datetime(d[tcol], utc=True)
    return d.set_index("t")[["o", "h", "l", "c"]].astype(float)


def run_coin(args):
    coin, P = args
    d = load(coin)
    o, h, l, c = (d[k].to_numpy() for k in "ohlc")
    r = rsi(c)
    n, L, R = len(d), P["lbl"], P["lbr"]
    trades, prev, busy_until = [], None, -1
    for t in range(L + R + 30, n - 1):
        j = t - R                                  # candidate pivot (confirmed now)
        w = r[j - L:j + R + 1]
        if r[j] != w.min():
            continue
        cur = (j, r[j], l[j])
        p, prev = prev, cur
        if p is None or not (5 <= j - p[0] <= 60):
            continue
        reg = cur[1] > p[1] and cur[2] < p[2]
        hid = cur[1] < p[1] and cur[2] > p[2]
        if not ((P["kind"] in ("reg", "both") and reg) or (P["kind"] in ("hid", "both") and hid)):
            continue
        if t <= busy_until:
            continue
        e = c[t]
        tp = e * (1 + P["tp"])
        sl = e * (1 - P["sl"]) if P["sl"] else (l[j] * (1 - 0.001) if P["sl"] is None else 0)
        if P["sl"] is None and sl >= e:
            continue
        res, k = None, t
        for k in range(t + 1, min(n, t + 1 + P["maxbars"])):
            hit_sl = sl > 0 and l[k] <= sl
            hit_tp = h[k] >= tp
            if hit_sl:
                px = min(o[k], sl)
                res = (px / e - 1, "sl"); break
            if hit_tp:
                res = (P["tp"], "tp"); break
        if res is None:
            res = (c[k] / e - 1, "time")
        busy_until = k
        cost = TAKER + SLIP + (MAKER if res[1] == "tp" else TAKER + SLIP + STOPX)
        risk = (e - sl) / e if sl > 0 else P["tp"]          # R unit: stop distance (or TP size if no stop)
        trades.append(dict(coin=coin, t=d.index[t], kind="reg" if reg else "hid", g=res[0], n=res[0] - cost, exit=res[1],
                           bars=k - t, rg=res[0] / risk, rn=(res[0] - cost) / risk))
    return trades


BASE = dict(lbl=5, lbr=5, kind="both", tp=0.01, sl=0.0, maxbars=240)
VAR = {
    "main_noSL": {}, "sl1": dict(sl=0.01), "sl2": dict(sl=0.02), "sl_swing": dict(sl=None),
    "reg_only": dict(kind="reg"), "hid_only": dict(kind="hid"), "fast_lbr2": dict(lbr=2, lbl=3),
    "tp2_sl2": dict(tp=0.02, sl=0.02), "tp4_swing": dict(tp=0.04, sl=None),
}


def summ(df):
    if df.empty:
        return dict(n=0)
    w = df.n > 0
    pf = df.n[w].sum() / -df.n[~w].sum() if (~w).any() else np.inf
    return dict(n=len(df), win=round(w.mean() * 100, 1), avg_g_pct=round(df.g.mean() * 100, 3), avg_n_pct=round(df.n.mean() * 100, 3),
                rn=round(df.rn.mean(), 3), pf=round(pf, 2), worst_pct=round(df.n.min() * 100, 1),
                coins_pos=f"{(df.groupby('coin').n.sum() > 0).sum()}/{df.coin.nunique()}",
                yrs_pos=f"{(df.groupby(df.t.dt.year).n.sum() > 0).sum()}/{df.t.dt.year.nunique()}")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    rows = []
    for nm in sys.argv[1:] or VAR:
        P = dict(BASE, **VAR[nm])
        with ProcessPoolExecutor(8) as ex:
            df = pd.DataFrame([x for r in ex.map(run_coin, [(cn, P) for cn in COINS]) for x in r])
        df.to_csv(OUT / f"tr_{nm}.csv", index=False)
        s = dict(variant=nm, **summ(df)); xs = dict(variant=nm + "_XRP", **summ(df[df.coin == "XRP"]))
        rows += [s, xs]; print(s, "\n   ", xs, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
