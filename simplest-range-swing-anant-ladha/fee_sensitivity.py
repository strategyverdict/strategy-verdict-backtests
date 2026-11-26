#!/usr/bin/env python3
"""Re-price the SAME 6,788 trades under real exchange fee schedules (no re-simulation, only costs change).

Entry is a stop order -> always taker. TP can be a resting limit -> maker. SL and end-of-day close -> taker.
python3 fee_sensitivity.py [out/trades_N5_R2.0_break.csv]
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out" / "trades_N5_R2.0_break.csv"
tr = list(csv.DictReader(open(src)))
for t in tr:
    t["entry"], t["exit"], t["r_gross"] = float(t["entry"]), float(t["exit"]), float(t["r_gross"])
    t["risk"] = float(t["risk_pct"]) / 100 * t["entry"]

# (name, taker, maker) per side
SCHEDULES = [
    ("No fees (gross)", 0.0, 0.0),
    ("Binance VIP0 + BNB discount: taker 0.045 / maker 0.018", 0.00045, 0.00018),
    ("Binance VIP0: taker 0.05 / maker 0.02", 0.0005, 0.0002),
    ("Bybit VIP0: taker 0.055 / maker 0.02", 0.00055, 0.0002),
    ("All taker 0.05 (market in, market out)", 0.0005, 0.0005),
    ("Our video standard 0.07 both sides", 0.0007, 0.0007),
]


def net(t, taker, maker):
    exit_fee = maker if t["why"] == "TP" else taker
    return t["r_gross"] - (taker * t["entry"] + exit_fee * t["exit"]) / t["risk"]


def line(rs):
    w = [x for x in rs if x > 0]
    lo = [x for x in rs if x <= 0]
    pf = sum(w) / -sum(lo) if lo else float("inf")
    eq = 1.0
    for x in rs:
        eq *= 1 + 0.01 * x
    return f"win {100 * len(w) / len(rs):4.1f}% | avg {sum(rs) / len(rs):+.3f}R | PF {pf:4.2f} | $1,000 -> ${1000 * eq:,.0f}"


print(f"{len(tr)} trades from {src.name}\n")
for name, tk, mk in SCHEDULES:
    print(f"{name:58s} {line([net(t, tk, mk) for t in tr])}")

# fee per side at which the strategy exactly breaks even (all-taker)
g = sum(t["r_gross"] for t in tr)
k = sum((t["entry"] + t["exit"]) / t["risk"] for t in tr)
print(f"\nBreak-even fee (same fee both sides): {100 * g / k:.4f}% per side")

stops = sorted(float(t["risk_pct"]) for t in tr)
print(f"Stop distance: median {stops[len(stops) // 2]:.2f}% | 25% of trades below {stops[len(stops) // 4]:.2f}% | "
      f"75% below {stops[3 * len(stops) // 4]:.2f}%")
print("\nBy stop size (Binance VIP0 taker 0.05 / maker 0.02):")
for lo_, hi in [(0, 0.3), (0.3, 0.5), (0.5, 0.8), (0.8, 1.2), (1.2, 99)]:
    sub = [t for t in tr if lo_ <= float(t["risk_pct"]) < hi]
    if sub:
        gross = sum(t["r_gross"] for t in sub) / len(sub)
        print(f"  stop {lo_:.1f}-{hi:.1f}%  {len(sub):5d} trades | gross avg {gross:+.3f}R | net {line([net(t, 0.0005, 0.0002) for t in sub])}")
