#!/usr/bin/env python3
"""Mandatory video tests (memory: video-proof-tools-rotation, replicate-youtuber-examples):
1) Monte Carlo: 1,000 possible years (bootstrap ~51 trades/yr from the real net-R list), $10,000, 1% and 3% risk.
2) Heatmap: net PF and avg R over initial-stop x trail grid (writes out/heatmap.csv).
3) His own examples at their dates: which of our trades match them.
4) Subset rule: drop the top 5% / 10% trades."""
import csv
import random
from types import SimpleNamespace

import bt

base = dict(data="binance", start="2020-01-01", end="2026-10-21", don=20, ema=200, atr=14, sl=2.5, trail=3.0,
            exit="trail", fee=0.0005, slip=0.0001, risk=0.03, sides="both")
bars = bt.load("binance")
fund = bt.funding()
tr = bt.run(bars, SimpleNamespace(**base), fund)
R = [t["r_net"] for t in tr]
per_year = round(len(R) / 6.8)

print("== 1) MONTE CARLO (1,000 years of", per_year, "random trades each, drawn from the real list)")
rnd = random.Random(7)
paths = {}
for risk in (0.01, 0.03):
    finals, dds, loss_streaks = [], [], []
    for k in range(1000):
        eq, peak, dd, streak, worst = 10_000.0, 10_000.0, 0.0, 0, 0
        for r in rnd.choices(R, k=per_year):
            eq *= 1 + risk * r
            peak = max(peak, eq)
            dd = min(dd, eq / peak - 1)
            streak = streak + 1 if r <= 0 else 0
            worst = max(worst, streak)
        finals.append(eq)
        dds.append(dd)
        loss_streaks.append(worst)
    finals.sort()
    dds.sort()
    loss_streaks.sort()
    q = lambda a, p: a[int(p * (len(a) - 1))]
    print(f"  risk {100 * risk:.0f}%: profit years {sum(f > 10_000 for f in finals) / 10:.0f}% | worst ${q(finals, 0):,.0f} | "
          f"bad 5% ${q(finals, .05):,.0f} | typical ${q(finals, .5):,.0f} | good 5% ${q(finals, .95):,.0f} | "
          f"typical maxDD {100 * q(dds, .5):.0f}% (worst 5% {100 * q(dds, .05):.0f}%) | longest losing streak typical "
          f"{q(loss_streaks, .5)} (worst 5% {q(loss_streaks, .95)})")

print("\n== 2) HEATMAP net PF (rows: initial stop x ATR, cols: trail x ATR)")
stops, trails = (1.5, 2.0, 2.5, 3.0, 3.5), (2.0, 2.5, 3.0, 3.5, 4.0, 5.0)
rows = []
print("  stop\\trail " + " ".join(f"{t:>6}" for t in trails))
for s in stops:
    line = []
    for t in trails:
        x = bt.run(bars, SimpleNamespace(**{**base, "sl": s, "trail": t}), fund)
        st = bt.stats(x, "r_net", 0.03)
        line.append(st["pf"])
        rows.append((s, t, st["n"], round(st["pf"], 3), round(st["avg"], 4)))
    print(f"  {s:>10} " + " ".join(f"{p:6.2f}" for p in line))
with open(bt.HERE / "out" / "heatmap.csv", "w", newline="") as f:
    csv.writer(f).writerows([("stop_atr", "trail_atr", "trades", "pf_net", "avg_r_net")] + rows)

print("\n== 3) HIS EXAMPLES (our trades around his dates)")
for label, a, b in (("his long 14 Apr -> 4 May 2026", "2026-04-08", "2026-04-20"),
                    ("his short ~1 Jun 2026 (ATR 840)", "2026-05-25", "2026-06-08"),
                    ("his 1:10 trade 19 -> 28 Aug 2026", "2026-08-12", "2026-08-25")):
    print(" ", label)
    for t in tr:
        if a <= t["entry_utc"][:10] <= b:
            print(f"     {t['side']:5s} {t['entry_utc']} @ {t['entry']:,.0f} stop {t['stop_pct']}% -> {t['exit_utc']} "
                  f"@ {t['exit']:,.0f} ({t['why']}) net {t['r_net']:+.2f}R")

print("\n== 4) SUBSET RULE")
srt = sorted(R, reverse=True)
for p in (0.05, 0.10):
    k = round(len(R) * p)
    print(f"  drop top {int(100 * p)}% ({k} trades): total {sum(R):+.1f}R -> {sum(srt[k:]):+.1f}R")
