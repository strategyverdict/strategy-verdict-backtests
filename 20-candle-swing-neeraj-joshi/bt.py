#!/usr/bin/env python3
"""Backtest of Neeraj Joshi's 20-candle strategy as locked in RULES.md.
python3 bt.py [--data binance|bitstamp] [--start 2020-01-01] [--end 2026-10-21] [--don 20] [--ema 200]
              [--atr 14] [--sl 2.5] [--trail 3.0] [--exit trail|fixed2] [--fee 0.0005] [--slip 0.0001] [--risk 0.03]
              [--sides both|long|short] [--tag main] [--quiet]"""
import argparse
import csv
import io
import random
import urllib.request
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = {"binance": "binance_btcusdt_perp_4h.csv", "bitstamp": "bitstamp_btcusd_4h.csv",
         "eth": "binance_ethusdt_perp_4h.csv", "sol": "binance_solusdt_perp_4h.csv"}   # eth/sol: fetch_alt.py
SYMBOL = {"binance": "BTCUSDT", "eth": "ETHUSDT", "sol": "SOLUSDT"}


def load(name):
    with open(HERE / "data" / FILES[name]) as f:
        return [(int(r["ts"]), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])) for r in csv.DictReader(f)]


def funding(sym="BTCUSDT"):
    """Binance funding settlements {ts_seconds: rate}. BTCUSDT cached in data/funding.csv; others from fetch_alt.py."""
    if sym != "BTCUSDT":
        return {int(a): float(b) for a, b in csv.reader(open(HERE / "data" / f"funding_{sym}.csv"))}
    p = HERE / "data" / "funding.csv"
    if not p.exists():
        rows = []
        for y in range(2019, 2027):
            for m in range(1, 13):
                mm = f"{y}-{m:02d}"
                if not "2019-09" <= mm <= "2026-09":
                    continue
                try:
                    raw = urllib.request.urlopen("https://data.binance.vision/data/futures/um/monthly/fundingRate/"
                                                 f"BTCUSDT/BTCUSDT-fundingRate-{mm}.zip", timeout=60).read()
                except Exception:
                    continue
                z = zipfile.ZipFile(io.BytesIO(raw))
                for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                    if r and r[0][:1].isdigit():
                        rows.append(((int(r[0]) // 1000 + 1800) // 3600 * 3600, float(r[-1])))
        with open(p, "w", newline="") as f:
            csv.writer(f).writerows(rows)
    return {int(a): float(b) for a, b in csv.reader(open(p))}


def indicators(bars, don, ema_n, atr_n):
    n = len(bars)
    ema, atr, hi, lo = [None] * n, [None] * n, [None] * n, [None] * n
    k = 2 / (ema_n + 1)
    e = None
    for i, b in enumerate(bars):
        e = b[4] if e is None else e + k * (b[4] - e)
        if i >= ema_n - 1:
            ema[i] = e
    tr = [bars[0][2] - bars[0][3]] + [max(bars[i][2], bars[i - 1][4]) - min(bars[i][3], bars[i - 1][4]) for i in range(1, n)]
    a = None
    for i in range(n):
        if i == atr_n - 1:
            a = sum(tr[:atr_n]) / atr_n
        elif i >= atr_n:
            a = (a * (atr_n - 1) + tr[i]) / atr_n            # Wilder / RMA, as TradingView's ATR
        atr[i] = a
        if i >= don:
            hi[i] = max(b[2] for b in bars[i - don:i])
            lo[i] = min(b[3] for b in bars[i - don:i])
    return ema, atr, hi, lo


def run(bars, a, fund):
    ema, atr, hi, lo = indicators(bars, a.don, a.ema, a.atr)
    t0 = datetime.strptime(a.start, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
    t1 = datetime.strptime(a.end, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
    trades, pos, sig = [], None, None
    for i in range(1, len(bars)):
        ts, o, h, l, c = bars[i]
        # 1) open a pending entry at this open
        if sig and pos is None:
            side, s_atr = sig
            e = o
            stop = e - a.sl * s_atr if side == 1 else e + a.sl * s_atr
            pos = dict(side=side, entry=e, stop=stop, init=stop, risk=abs(e - stop), ext=e, i=i, ts=ts, be=False, fund=0.0)
            sig = None
        # 2) manage the open position inside this candle
        if pos:
            s = pos["side"]
            for x in range(ts - ts % 3600, ts + 4 * 3600, 3600):   # settlements inside this candle, after entry
                if x in fund and x > pos["ts"]:
                    pos["fund"] -= s * fund[x] * pos["entry"]   # long pays positive funding, short receives
            exit_px = why = None
            if (l <= pos["stop"]) if s == 1 else (h >= pos["stop"]):
                exit_px = min(pos["stop"], o) if s == 1 else max(pos["stop"], o)
                why = "trail" if pos["stop"] != pos["init"] else "SL"
            elif a.exit == "fixed2":
                tgt = pos["entry"] + s * 2 * pos["risk"]
                if (h >= tgt) if s == 1 else (l <= tgt):
                    exit_px, why = tgt, "TP"
            if exit_px is None and ts >= t1:
                exit_px, why = c, "end"
            if exit_px is not None:
                trades.append(close(pos, exit_px, why, ts, a))
                pos = None
            else:
                # update stops at the close (never loosen)
                if s == 1:
                    pos["ext"] = max(pos["ext"], h)
                else:
                    pos["ext"] = min(pos["ext"], l)
                if a.exit == "trail":
                    t = pos["ext"] - a.trail * atr[i] if s == 1 else pos["ext"] + a.trail * atr[i]
                    pos["stop"] = max(pos["stop"], t) if s == 1 else min(pos["stop"], t)
                else:
                    if not pos["be"] and ((h >= pos["entry"] + pos["risk"]) if s == 1 else (l <= pos["entry"] - pos["risk"])):
                        pos["stop"], pos["be"] = pos["entry"], True
        # 3) signal at this close
        if pos is None and sig is None and t0 <= ts < t1 and ema[i] and atr[i] and hi[i] is not None:
            if c > hi[i] and c > ema[i] and a.sides in ("both", "long"):
                sig = (1, atr[i])
            elif c < lo[i] and c < ema[i] and a.sides in ("both", "short"):
                sig = (-1, atr[i])
    return trades


def close(pos, px, why, ts, a):
    s, e = pos["side"], pos["entry"]
    gross = s * (px - e) / pos["risk"]
    cost = (a.fee + a.slip) * (e + px) / pos["risk"]
    fund_r = pos["fund"] / pos["risk"]
    f = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")
    return dict(entry_utc=f(pos["ts"]), exit_utc=f(ts), side="LONG" if s == 1 else "SHORT", entry=round(e, 2),
                init_stop=round(pos["init"], 2), exit=round(px, 2), why=why,
                stop_pct=round(100 * pos["risk"] / e, 3), r_gross=round(gross, 4), r_fund=round(fund_r, 4),
                r_net=round(gross - cost + fund_r, 4))


def stats(tr, key, risk):
    if not tr:
        return dict(n=0)
    rs = [t[key] for t in tr]
    w = [x for x in rs if x > 0]
    lo = [x for x in rs if x <= 0]
    eq, peak, dd = 1.0, 1.0, 0.0
    for x in rs:
        eq *= 1 + risk * x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    return dict(n=len(rs), win=100 * len(w) / len(rs), avg=sum(rs) / len(rs), pf=sum(w) / -sum(lo) if lo else float("inf"),
                ret=100 * (eq - 1), dd=100 * dd, best=max(rs))


def fmt(s):
    if not s["n"]:
        return "no trades"
    return (f"trades {s['n']:4d} | win {s['win']:5.1f}% | avg {s['avg']:+.3f}R | PF {s['pf']:4.2f} | "
            f"$ return {s['ret']:+9.1f}% | maxDD {s['dd']:6.1f}% | best {s['best']:+.1f}R")


def boot_lb(rs, n=2000, block=7):
    rnd = random.Random(1)
    means = []
    for _ in range(n):
        smp = []
        while len(smp) < len(rs):
            i = rnd.randrange(0, max(1, len(rs) - block))
            smp += rs[i:i + block]
        means.append(sum(smp[:len(rs)]) / len(rs))
    means.sort()
    return means[int(0.025 * n)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="binance")
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--end", default="2026-10-21")
    ap.add_argument("--don", type=int, default=20)
    ap.add_argument("--ema", type=int, default=200)
    ap.add_argument("--atr", type=int, default=14)
    ap.add_argument("--sl", type=float, default=2.5)
    ap.add_argument("--trail", type=float, default=3.0)
    ap.add_argument("--exit", default="trail")
    ap.add_argument("--fee", type=float, default=0.0005)
    ap.add_argument("--slip", type=float, default=0.0001)
    ap.add_argument("--risk", type=float, default=0.03)
    ap.add_argument("--sides", default="both")
    ap.add_argument("--tag", default="main")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    bars = load(a.data)
    fund = funding(SYMBOL[a.data]) if a.data in SYMBOL else {}
    tr = run(bars, a, fund)
    (HERE / "out").mkdir(exist_ok=True)
    if tr:
        with open(HERE / "out" / f"{a.tag}_trades.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(tr[0]))
            w.writeheader()
            w.writerows(tr)
    print(f"== {a.tag}: {a.data} {a.start}->{a.end} don{a.don} ema{a.ema} atr{a.atr} sl{a.sl} {a.exit}{a.trail if a.exit == 'trail' else ''} "
          f"fee{100 * a.fee:.3f}%+slip{100 * a.slip:.3f}% risk{100 * a.risk:.0f}% {a.sides}")
    print("  GROSS :", fmt(stats(tr, "r_gross", a.risk)))
    print("  NET   :", fmt(stats(tr, "r_net", a.risk)))
    if a.quiet:
        raise SystemExit
    net = [t["r_net"] for t in tr]
    print(f"  bootstrap 95% LB of mean net R: {boot_lb(net):+.3f}R | median stop {sorted(t['stop_pct'] for t in tr)[len(tr) // 2]:.2f}% "
          f"| funding {sum(t['r_fund'] for t in tr) / len(tr):+.4f}R/trade")
    oos = [t for t in tr if t["entry_utc"] >= "2024-01-01"]
    print("  OOS 2024+ NET:", fmt(stats(oos, "r_net", a.risk)))
    yr = defaultdict(list)
    for t in tr:
        yr[t["entry_utc"][:4]].append(t)
    for y in sorted(yr):
        print(f"   {y}:", fmt(stats(yr[y], "r_net", a.risk)))
    for sd in ("LONG", "SHORT"):
        print(f"  {sd:5s}:", fmt(stats([t for t in tr if t["side"] == sd], "r_net", a.risk)))
    top = sorted(net, reverse=True)
    k = max(1, len(net) // 10)
    print(f"  top 10% trades = {sum(top[:k]):+.1f}R of total {sum(net):+.1f}R | without them avg {sum(top[k:]) / max(1, len(top) - k):+.3f}R")
