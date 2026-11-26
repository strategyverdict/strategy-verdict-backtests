#!/usr/bin/env python3
"""Monte Carlo (bootstrap): build 1,000 possible "next years" by drawing ~1 year of trades at random
from the real trade list, and replay a $1,000 account at 1% risk on each. Shows the range of luck
(best / typical / worst year). Plain shuffling is useless here: with fixed % risk the final balance
does not depend on trade order.
python3 monte_carlo.py [trades.csv] [runs] -> prints summary, writes out/mc_paths.json for the chart
"""
import csv
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out" / "trades_N5_R2.0_break.csv"
RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
TAKER, MAKER = 0.0005, 0.0002          # Binance VIP0 (see exact-fees standard)
HORIZON = 1000                          # ~1 year of this strategy (6,788 trades / 6.8 years)

tr = list(csv.DictReader(open(src)))
gross, real = [], []
for t in tr:
    e, x, g = float(t["entry"]), float(t["exit"]), float(t["r_gross"])
    risk = float(t["risk_pct"]) / 100 * e
    gross.append(g)
    real.append(g - (TAKER * e + (MAKER if t["why"] == "TP" else TAKER) * x) / risk)


def replay(rs):
    eq, peak, dd, path = 1000.0, 1000.0, 0.0, []
    for i, r in enumerate(rs):
        eq *= 1 + 0.01 * r
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
        if i % 20 == 0:
            path.append(round(eq, 2))
    path.append(round(eq, 2))
    return eq, dd, path


random.seed(7)
out = {}
for name, rs in (("gross", gross), ("real_fees", real)):
    finals, dds, paths = [], [], []
    for k in range(RUNS):
        sh = random.choices(rs, k=HORIZON)    # bootstrap: one possible "next year" from the real trades
        eq, dd, path = replay(sh)
        finals.append(eq)
        dds.append(dd)
        if k < 60:
            paths.append(path)
    finals.sort()
    dds.sort()
    q = lambda a, p: a[int(p * (len(a) - 1))]
    print(f"\n[{name}] {HORIZON} random trades (~1 year), {RUNS} runs, $1,000 start, 1% risk")
    print(f"  ended in profit : {100 * sum(f > 1000 for f in finals) / RUNS:5.1f}% of runs")
    print(f"  fell below $500 : {100 * sum(f < 500 for f in finals) / RUNS:5.1f}% of runs (at the end)")
    print(f"  final $  worst {q(finals, 0):,.0f} | bad 5% {q(finals, .05):,.0f} | typical {q(finals, .5):,.0f} | "
          f"good 95% {q(finals, .95):,.0f} | best {q(finals, 1):,.0f}")
    print(f"  max drawdown  typical {100 * q(dds, .5):.0f}% | worst-5% {100 * q(dds, .05):.0f}%")
    out[name] = dict(paths=paths, p5=q(finals, .05), p50=q(finals, .5), p95=q(finals, .95))
(HERE / "out").mkdir(exist_ok=True)
json.dump(out, open(HERE / "out" / "mc_paths.json", "w"))
