#!/usr/bin/env python3
"""Upper bound: same-candle SL+TP counted as TP, and the same-candle fill+stop also ignored. Fees 0 and 0.07%."""
import backtest as B

bars = B.load()
lv = B.levels_for_days(bars, 5)
for opt in (False, True):
    B.OPTIMISTIC = opt
    B.AMBIGUOUS[0] = 0
    tr = B.run(bars, lv, 2.0, "break")
    print(("OPTIMISTIC" if opt else "CONSERVATIVE"), "ambiguous candles:", B.AMBIGUOUS[0])
    print("  GROSS:", B.stats(tr, "r_gross"))
    print("  NET  :", B.stats(tr, "r_net"))
