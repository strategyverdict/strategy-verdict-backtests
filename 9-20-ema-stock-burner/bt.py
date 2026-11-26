"""Stock Burner 9-20 EMA backtest on NIFTY / BANKNIFTY 5-min (built from 1-min, 2015-2023).
Rules = RULES.md, same logic as StockBurner_9_20_EMA.pine.
Win = 1:3 target hit before stop (his "accuracy"). Intraday, square-off 15:15.
Costs (index futures-equivalent, per round trip): 0.03% of price (brokerage+STT+exch+stamp+GST approx) + slippage 1 pt NIFTY / 3 pt BANKNIFTY.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).parent / "data" / "repo"
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)


def load(sym):
    m = {}
    for f in REPO.rglob(f"{sym}.txt"):
        for ln in f.read_text(errors="ignore").splitlines():
            p = ln.split(",")
            if len(p) < 7 or p[0].strip() != sym:
                continue
            d, t = p[1], p[2]
            if not ("09:15" <= t <= "15:29"):
                continue
            try:
                o, h, l, c = map(float, p[3:7])
            except ValueError:
                continue
            m[(d, t)] = (o, h, l, c)
    return m


def to5(m):
    bars = defaultdict(list)
    for (d, t), v in sorted(m.items()):
        hh, mm = int(t[:2]), int(t[3:])
        mins = hh * 60 + mm - (9 * 60 + 15)
        k = (d, mins // 5)
        bars[k].append(v)
    out = []
    for (d, b), vs in sorted(bars.items()):
        s = 9 * 60 + 15 + b * 5
        out.append((d, f"{s // 60:02d}:{s % 60:02d}", vs[0][0], max(v[1] for v in vs), min(v[2] for v in vs), vs[-1][3]))
    return out


def ema(xs, n):
    k = 2 / (n + 1)
    e, out = None, []
    for x in xs:
        e = x if e is None else e + k * (x - e)
        out.append(e)
    return out


def run(bars, sym, fast=9, slow=20, rlen=12, rmult=2.5, valid=12, rr=3.0, slip=1.0, costpct=0.0003):
    C = [b[5] for b in bars]; H = [b[3] for b in bars]; L = [b[4] for b in bars]; O = [b[2] for b in bars]
    e9, e20 = ema(C, fast), ema(C, slow)
    tr = [H[0] - L[0]] + [max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1])) for i in range(1, len(bars))]
    atr, a = [], None
    for x in tr:  # RMA like Pine ta.atr
        a = x if a is None else a + (x - a) / 14
        atr.append(a)
    trades, pos, up, dn = [], None, None, None
    for i in range(rlen + 1, len(bars)):
        d, t = bars[i][0], bars[i][1]
        # manage open position on this bar (entry was at previous close)
        if pos:
            side, ent, sl, tp, ei = pos
            hit = None
            if side > 0:
                if L[i] <= sl: hit = ("SL", sl)
                elif H[i] >= tp: hit = ("TP", tp)
            else:
                if H[i] >= sl: hit = ("SL", sl)
                elif L[i] <= tp: hit = ("TP", tp)
            if not hit and (t >= "15:15" or bars[i][0] != bars[ei][0]):
                hit = ("EOD", O[i] if bars[i][0] != bars[ei][0] else C[i])
            if hit:
                risk = abs(ent - sl)
                gross = side * (hit[1] - ent) / risk
                cost = (costpct * ent + slip) / risk
                trades.append(dict(sym=sym, date=bars[ei][0], time=bars[ei][1], side=side, entry=ent, sl=sl, tp=tp,
                                   exit=hit[1], why=hit[0], risk=risk, R=gross, Rnet=gross - cost))
                pos = None
        rh = max(H[i - rlen:i]); rl = min(L[i - rlen:i])
        same_day = bars[i - rlen][0] == d
        isr = same_day and (rh - rl) <= rmult * atr[i - 1]
        if isr and C[i] > rh: up = i
        if isr and C[i] < rl: dn = i
        if pos or not ("09:15" <= t < "15:10"):
            continue
        upok = up is not None and i - up <= valid and bars[up][0] == d
        dnok = dn is not None and i - dn <= valid and bars[dn][0] == d
        if upok and e9[i] > e20[i] and L[i] <= e9[i] and C[i] > max(e9[i], e20[i]) and C[i] > O[i] and C[i] > L[i]:
            pos = (1, C[i], L[i], C[i] + rr * (C[i] - L[i]), i)
        elif dnok and e9[i] < e20[i] and H[i] >= e9[i] and C[i] < min(e9[i], e20[i]) and C[i] < O[i] and H[i] > C[i]:
            pos = (-1, C[i], H[i], C[i] - rr * (H[i] - C[i]), i)
    return trades


def summ(tr):
    n = len(tr)
    if not n:
        return dict(n=0)
    w = sum(1 for t in tr if t["why"] == "TP")
    return dict(n=n, tp_hit=round(100 * w / n, 1), win_any=round(100 * sum(1 for t in tr if t["R"] > 0) / n, 1),
                avgR=round(sum(t["R"] for t in tr) / n, 3), avgRnet=round(sum(t["Rnet"] for t in tr) / n, 3),
                totRnet=round(sum(t["Rnet"] for t in tr), 1))


if __name__ == "__main__":
    res = {}
    for sym, slip in (("NIFTY", 1.0), ("BANKNIFTY", 3.0)):
        b = to5(load(sym))
        print(sym, len(b), "bars", b[0][:2], b[-1][:2], flush=True)
        tr = run(b, sym, slip=slip)
        json.dump(tr, open(OUT / f"trades_{sym}.json", "w"))
        res[sym] = {"all": summ(tr)}
        for y in sorted({t["date"][:4] for t in tr}):
            res[sym][y] = summ([t for t in tr if t["date"][:4] == y])
        print(json.dumps(res[sym]), flush=True)
    json.dump(res, open(OUT / "summary.json", "w"), indent=1)
