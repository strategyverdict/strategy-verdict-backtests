#!/usr/bin/env python3
"""Backtest of Neeraj Joshi's SMC strategy (4h BOS/CHoCH trend + 1h FVG retest) exactly as locked in RULES.md.
python3 bt.py [--sym BTCUSDT] [--start 2020-01-01] [--end 2026-10-23] [--piv 3] [--big 1.0] [--entry edge|mid]
              [--buf 0.25] [--target swing|pivot|rr2|rr3] [--expiry 72] [--trend 1] [--tag main] [--trades out/x.csv]
              [--control 200] [--quiet]
Pure python (no pandas/numpy in WSL). All times UTC; IST only in printed examples."""
import argparse
import csv
import json
import random
import statistics
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
H1, H4, H8 = 3600, 4 * 3600, 8 * 3600
OOS = int(datetime(2024, 10, 1, tzinfo=timezone.utc).timestamp())
# fee models: (entry limit, target limit, stop market, stop slippage)
FEES = {"gross": (0, 0, 0, 0), "real": (0.0002, 0.0002, 0.0005, 0.0001),
        "taker": (0.0005, 0.0005, 0.0005, 0.0001), "stress": (0.0007, 0.0007, 0.0007, 0)}


def load(sym, iv):
    with open(HERE / "data" / f"binance_{sym.lower()}_perp_{iv}.csv") as f:
        return [(int(r["ts"]), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])) for r in csv.DictReader(f)]


def load_funding(sym):
    name = "funding.csv" if sym == "BTCUSDT" else f"funding_{sym}.csv"
    return {int(a): float(b) for a, b in csv.reader(open(HERE / "data" / name))}


def atr(bars, n=14):
    """Wilder ATR; out[i] uses bars up to and including i."""
    out, prev = [None] * len(bars), None
    for i, (_, o, h, l, c) in enumerate(bars):
        tr = h - l if i == 0 else max(h - l, abs(h - bars[i - 1][4]), abs(l - bars[i - 1][4]))
        prev = tr if prev is None else (prev * (n - 1) + tr) / n
        out[i] = prev if i >= n - 1 else None
    return out


def pivots(bars, n):
    """Confirmed pivots: list of (confirm_index, pivot_index, price, +1 high / -1 low). Confirmed at close of i+n."""
    out = []
    for i in range(n, len(bars) - n):
        h, l = bars[i][2], bars[i][3]
        if h > max(b[2] for b in bars[i - n:i]) and h >= max(b[2] for b in bars[i + 1:i + n + 1]):
            out.append((i + n, i, h, 1))
        if l < min(b[3] for b in bars[i - n:i]) and l <= min(b[3] for b in bars[i + 1:i + n + 1]):
            out.append((i + n, i, l, -1))
    out.sort()
    return out


def trend_4h(b4, n):
    """Structure trend after each 4h close: +1 after a close above the last confirmed swing high, -1 after a close
    below the last confirmed swing low. Returns {close_time: trend}."""
    piv = defaultdict(list)
    for ci, _, p, k in pivots(b4, n):
        piv[ci].append((p, k))
    last_h = last_l = None
    tr, out = 0, {}
    for i, (ts, o, h, l, c) in enumerate(b4):
        if last_h is not None and c > last_h:
            tr = 1
        elif last_l is not None and c < last_l:
            tr = -1
        for p, k in piv.get(i, ()):           # pivots confirmed at this close are usable from the next bar
            if k == 1:
                last_h = p
            else:
                last_l = p
        out[ts + H4] = tr
    return out


def run(a, b1, b4, fund):
    A = atr(b1)
    t4 = trend_4h(b4, a.piv)
    closes = sorted(t4)
    # trend known at the OPEN of each 1h bar = last 4h candle closed at or before it
    tr1, k, cur = [], 0, 0
    for ts, *_ in b1:
        while k < len(closes) and closes[k] <= ts:
            cur = t4[closes[k]]
            k += 1
        tr1.append(cur)
    p1 = defaultdict(list)                     # 1h pivots (for --target pivot), usable from index ci+1
    for ci, pi, p, kk in pivots(b1, 3):
        p1[ci + 1].append((p, kk))
    piv_h, piv_l = [], []

    start = int(datetime.fromisoformat(a.start).replace(tzinfo=timezone.utc).timestamp())
    end = int(datetime.fromisoformat(a.end).replace(tzinfo=timezone.utc).timestamp())
    orders, trades, pos = [], [], None
    n = len(b1)
    for j in range(2, n):
        ts, o, h, l, c = b1[j]
        for p, kk in p1.get(j, ()):
            (piv_h if kk == 1 else piv_l).append(p)
        exited = False
        # 1) manage open position
        if pos:
            d = pos["dir"]
            hit_stop = (l <= pos["stop"]) if d == 1 else (h >= pos["stop"])
            hit_tp = (h >= pos["tp"]) if d == 1 else (l <= pos["tp"])
            res = intrabar(a, pos, ts, False) if (a.intrabar and hit_stop and hit_tp) else None
            if res:
                close_pos(pos, j, ts, res[1], res[0], trades, fund)
                pos, exited = None, True
            elif hit_stop:
                px = min(o, pos["stop"]) if d == 1 else max(o, pos["stop"])
                close_pos(pos, j, ts, px, "sl", trades, fund)
                pos, exited = None, True
            elif hit_tp:
                close_pos(pos, j, ts, pos["tp"], "tp", trades, fund)
                pos, exited = None, True
        # 2) pending orders
        keep = []
        touched = []
        for od in orders:
            if j > od["exp"]:
                continue
            if a.trend and tr1[j] != od["dir"]:
                continue                                    # trend flipped before fill -> cancel
            hit = (l <= od["entry"]) if od["dir"] == 1 else (h >= od["entry"])
            if hit:
                touched.append(od)
            else:
                keep.append(od)
        orders = keep
        if touched and not pos and not exited and start <= ts < end:
            od = min(touched, key=lambda x: abs(o - x["entry"]))     # the level price reaches first
            pos = open_pos(a, od, j, ts, b1, piv_h, piv_l)
            if pos and a.intrabar and (((l <= pos["stop"]) or (h >= pos["tp"])) if pos["dir"] == 1
                                       else ((h >= pos["stop"]) or (l <= pos["tp"]))):
                res = intrabar(a, pos, ts, True)          # 1-minute replay of the fill hour
                if res:
                    close_pos(pos, j, ts, res[1], res[0], trades, fund)
                    pos = None
            elif pos:
                d = pos["dir"]
                if (l <= pos["stop"]) if d == 1 else (h >= pos["stop"]):          # fill bar: stop only
                    px = min(o, pos["stop"]) if d == 1 else max(o, pos["stop"])
                    close_pos(pos, j, ts, px, "sl", trades, fund)
                    pos = None
                elif a.optimistic and ((h >= pos["tp"]) if d == 1 else (l <= pos["tp"])):
                    close_pos(pos, j, ts, pos["tp"], "tp", trades, fund)        # upper bound: TP on fill bar
                    pos = None
        # other touched orders are consumed (no stacking)
        # 3) new FVG at the close of bar j (c1=j-2, c2=j-1, c3=j)
        c1, c2, c3 = b1[j - 2], b1[j - 1], b1[j]
        if A[j - 1] is None or j + 1 >= n:
            continue
        body = c2[4] - c2[1]
        big = abs(body) >= a.big * A[j - 1]
        trend_now = tr1[j + 1]
        for d, ok in ((1, c3[3] > c1[2] and body > 0), (-1, c3[2] < c1[3] and body < 0)):
            if not ok or not big or (a.trend and trend_now != d):
                continue
            near, far = (c3[3], c1[2]) if d == 1 else (c3[2], c1[3])
            entry = near if a.entry == "edge" else (near + far) / 2
            stop = far - d * a.buf * A[j]
            orders.append({"dir": d, "entry": entry, "stop": stop, "c1": j - 2, "made": j, "exp": j + a.expiry,
                           "box": (min(near, far), max(near, far))})
    return trades


def minute_bars(sym, ts):
    """Binance perp 1m candles of the hour starting at ts (cached in data/m1_<sym>/)."""
    p = HERE / "data" / f"m1_{sym}" / f"{ts}.csv"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=1m&startTime={ts * 1000}&limit=60"
        for k in range(6):
            try:
                rows = json.loads(urllib.request.urlopen(url, timeout=30).read())
                break
            except Exception:
                time.sleep(2 * (k + 1))
        else:
            return []
        with open(p, "w", newline="") as f:
            csv.writer(f).writerows([int(r[0]) // 1000, *r[1:5]] for r in rows if int(r[0]) // 1000 < ts + H1)
    return [(int(r[0]), *map(float, r[1:5])) for r in csv.reader(open(p))]


def intrabar(a, pos, ts, fill_bar):
    """Resolve an ambiguous hour with 1m candles. Returns (why, price) or None (no exit inside this hour).
    Fill hour: start at the first minute that touches the entry; in that minute only the stop counts (conservative).
    Within any minute the stop is checked before the target."""
    d, e, s, tp = pos["dir"], pos["entry"], pos["stop"], pos["tp"]
    m = minute_bars(a.sym, ts)
    if not m:
        return ("sl", s) if fill_bar else ("sl", s)
    live = not fill_bar
    for _, o, h, l, c in m:
        if not live:
            if (l <= e) if d == 1 else (h >= e):
                live = True
                if (l <= s) if d == 1 else (h >= s):
                    return "sl", s
            continue
        if (l <= s) if d == 1 else (h >= s):
            return "sl", (min(o, s) if d == 1 else max(o, s))
        if (h >= tp) if d == 1 else (l <= tp):
            return "tp", tp
    return None


def open_pos(a, od, j, ts, b1, piv_h, piv_l):
    d, e, s = od["dir"], od["entry"], od["stop"]
    risk = abs(e - s)
    if risk <= 0:
        return None
    if a.target == "swing":
        seg = b1[od["c1"]:j]
        tp = max(x[2] for x in seg) if d == 1 else min(x[3] for x in seg)
    elif a.target == "pivot":
        cand = [p for p in reversed(piv_h if d == 1 else piv_l) if (p > e if d == 1 else p < e)]
        if not cand:
            return None
        tp = cand[0]
    else:
        tp = e + d * risk * (2 if a.target == "rr2" else 3)
    if (tp - e) * d <= 0:
        return None
    return {"dir": d, "entry": e, "stop": s, "tp": tp, "risk": risk, "j0": j, "t0": ts, "made": od["made"],
            "c1": od["c1"], "box": od["box"]}


def close_pos(pos, j, ts, px, why, trades, fund):
    d, e, risk = pos["dir"], pos["entry"], pos["risk"]
    # funding settlements strictly after the fill bar's open, up to and including the exit bar's open
    f = 0.0
    s = (pos["t0"] // H8 + 1) * H8
    while s <= ts:
        f -= d * fund.get(s, 0.0) * e / risk     # long pays a positive rate
        s += H8
    trades.append({"t0": pos["t0"], "t1": ts, "dir": d, "entry": e, "exit": px, "stop": pos["stop"], "tp": pos["tp"],
                   "risk": risk, "why": why, "gross": d * (px - e) / risk, "fund": f, "bars": j - pos["j0"],
                   "c1": pos.get("c1"), "box": pos.get("box")})


def net(t, fee):
    fe, ftp, fsl, slip = FEES[fee]
    if fee == "gross":
        return t["gross"]
    fx = ftp if t["why"] == "tp" else fsl + slip
    return t["gross"] + t["fund"] - (fe * t["entry"] + fx * t["exit"]) / t["risk"]


def stats(rs):
    if not rs:
        return {"n": 0}
    w = [r for r in rs if r > 0]
    lo = -sum(r for r in rs if r <= 0)
    eq = pk = dd = 0.0
    for r in rs:
        eq += r
        pk = max(pk, eq)
        dd = min(dd, eq - pk)
    return {"n": len(rs), "win": len(w) / len(rs), "avg": sum(rs) / len(rs), "pf": (sum(w) / lo) if lo else 99,
            "tot": sum(rs), "dd": dd}


def boot_lb(rs, k=2000, seed=7):
    rnd = random.Random(seed)
    m = sorted(sum(rnd.choice(rs) for _ in rs) / len(rs) for _ in range(k))
    return m[int(0.025 * k)]


def compound(rs, risk=0.01):
    eq, pk, dd = 1.0, 1.0, 0.0
    for r in rs:
        eq *= 1 + risk * r
        pk = max(pk, eq)
        dd = min(dd, eq / pk - 1)
    return eq - 1, dd


def fmt(s):
    if not s["n"]:
        return "n=0"
    return f"n={s['n']:4d} win {s['win']*100:4.1f}% avg {s['avg']:+.3f}R PF {s['pf']:.2f} tot {s['tot']:+7.1f}R maxDD {s['dd']:.1f}R"


def control(a, b1, b4, fund, strat, runs):
    """Random-entry control: same 4h trend filter, market entry at random 1h closes, (stop%, RR) pairs drawn from the
    strategy's own trades, maker entry like the strategy (no cost handicap). Returns list of avg real-fee R per run."""
    t4 = trend_4h(b4, a.piv)
    closes = sorted(t4)
    tr1, k, cur = [], 0, 0
    for ts, *_ in b1:
        while k < len(closes) and closes[k] <= ts:
            cur = t4[closes[k]]
            k += 1
        tr1.append(cur)
    start = int(datetime.fromisoformat(a.start).replace(tzinfo=timezone.utc).timestamp())
    end = int(datetime.fromisoformat(a.end).replace(tzinfo=timezone.utc).timestamp())
    pairs = [(t["risk"] / t["entry"], abs(t["tp"] - t["entry"]) / t["risk"]) for t in strat]
    span = [j for j in range(len(b1)) if start <= b1[j][0] < end and tr1[j] != 0]
    hold = sum(t["bars"] for t in strat) / len(strat)
    p = len(strat) / max(1, len(span) - len(strat) * hold)
    out = []
    for r in range(runs):
        rnd = random.Random(1000 + r)
        trades, pos = [], None
        for j in range(len(b1) - 1):
            ts, o, h, l, c = b1[j]
            if pos:
                d = pos["dir"]
                if (l <= pos["stop"]) if d == 1 else (h >= pos["stop"]):
                    close_pos(pos, j, ts, min(o, pos["stop"]) if d == 1 else max(o, pos["stop"]), "sl", trades, fund)
                    pos = None
                elif (h >= pos["tp"]) if d == 1 else (l <= pos["tp"]):
                    close_pos(pos, j, ts, pos["tp"], "tp", trades, fund)
                    pos = None
                continue
            if not (start <= ts < end) or tr1[j + 1] == 0 or rnd.random() >= p:
                continue
            d, (sf, rr) = tr1[j + 1], rnd.choice(pairs)
            e = c
            risk = e * sf
            pos = {"dir": d, "entry": e, "stop": e - d * risk, "tp": e + d * rr * risk, "risk": risk,
                   "j0": j + 1, "t0": b1[j + 1][0]}
        rs = [net(t, "real") for t in trades]
        out.append((sum(rs) / len(rs) if rs else 0.0, len(rs)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sym", default="BTCUSDT")
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--end", default="2026-10-23")
    ap.add_argument("--piv", type=int, default=3)
    ap.add_argument("--big", type=float, default=1.0)
    ap.add_argument("--entry", default="edge", choices=["edge", "mid"])
    ap.add_argument("--buf", type=float, default=0.25)
    ap.add_argument("--target", default="swing", choices=["swing", "pivot", "rr2", "rr3"])
    ap.add_argument("--expiry", type=int, default=72)
    ap.add_argument("--trend", type=int, default=1)
    ap.add_argument("--tag", default="main")
    ap.add_argument("--trades")
    ap.add_argument("--control", type=int, default=0)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--optimistic", action="store_true", help="count TP touched on the fill bar (upper bound)")
    ap.add_argument("--intrabar", action="store_true", help="resolve fill hours / SL+TP hours with Binance 1m candles")
    a = ap.parse_args()
    b1, b4, fund = load(a.sym, "1h"), load(a.sym, "4h"), load_funding(a.sym)
    tr = run(a, b1, b4, fund)
    real = [net(t, "real") for t in tr]
    s = stats(real)
    g = stats([t["gross"] for t in tr])
    oos = stats([net(t, "real") for t in tr if t["t0"] >= OOS])
    print(f"[{a.tag}] {a.sym} GROSS {fmt(g)} | REAL {fmt(s)} | OOS {fmt(oos)}")
    if a.trades:
        Path(a.trades).parent.mkdir(exist_ok=True)
        with open(a.trades, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t0", "t1", "dir", "entry", "stop", "tp", "exit", "why", "gross", "fund", "real", "bars"])
            for t, r in zip(tr, real):
                w.writerow([datetime.fromtimestamp(t["t0"], timezone.utc).strftime("%Y-%m-%d %H:%M"),
                            datetime.fromtimestamp(t["t1"], timezone.utc).strftime("%Y-%m-%d %H:%M"), t["dir"],
                            round(t["entry"], 2), round(t["stop"], 2), round(t["tp"], 2), round(t["exit"], 2), t["why"],
                            round(t["gross"], 4), round(t["fund"], 4), round(r, 4), t["bars"]])
    if a.quiet or not tr:
        return
    for fee in ("gross", "real", "taker", "stress"):
        print(f"  {fee:6s} {fmt(stats([net(t, fee) for t in tr]))}")
    m_gf = sum(t["gross"] + t["fund"] for t in tr) / len(tr)
    m_not = sum((t["entry"] + t["exit"]) / t["risk"] for t in tr) / len(tr)
    stops = sorted(t["risk"] / t["entry"] for t in tr)
    rrs = sorted(abs(t["tp"] - t["entry"]) / t["risk"] for t in tr)
    print(f"  break-even fee/side {m_gf / m_not * 100:.4f}%  | median stop {statistics.median(stops)*100:.2f}%  "
          f"median RR {statistics.median(rrs):.2f}  | funding avg {sum(t['fund'] for t in tr)/len(tr):+.4f}R")
    print(f"  real-fee cost per trade {sum(t['gross'] - r for t, r in zip(tr, real)) / len(tr):+.3f}R  "
          f"exits tp {sum(t['why']=='tp' for t in tr)} / sl {sum(t['why']=='sl' for t in tr)}")
    months = (tr[-1]["t0"] - tr[0]["t0"]) / (30.44 * 86400)
    ret, dd = compound(real)
    print(f"  trades/month {len(tr)/months:.1f} | 1% risk compounded {ret*100:+.1f}% maxDD {dd*100:.1f}%  "
          f"| bootstrap 95% LB {boot_lb(real):+.3f}R")
    srt = sorted(real)
    cut = srt[:len(srt) - max(1, len(srt) // 20)]
    print(f"  drop top 5% -> avg {sum(cut)/len(cut):+.3f}R tot {sum(cut):+.1f}R")
    print(f"  long  {fmt(stats([r for t, r in zip(tr, real) if t['dir'] == 1]))}")
    print(f"  short {fmt(stats([r for t, r in zip(tr, real) if t['dir'] == -1]))}")
    by = defaultdict(list)
    for t, r in zip(tr, real):
        by[datetime.fromtimestamp(t["t0"], timezone.utc).year].append(r)
    for y in sorted(by):
        print(f"  {y} {fmt(stats(by[y]))}")
    if a.control:
        res = control(a, b1, b4, fund, tr, a.control)
        avgs = sorted(x for x, _ in res)
        beat = sum(x >= s["avg"] for x in avgs)
        print(f"  CONTROL {a.control} random-entry runs (real fees): median {statistics.median(avgs):+.3f}R "
              f"(trades ~{statistics.median(n for _, n in res):.0f}); runs >= strategy: {beat}/{a.control} "
              f"-> strategy percentile {100 * (1 - beat / a.control):.0f}%")


if __name__ == "__main__":
    main()
