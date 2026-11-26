#!/usr/bin/env python3
"""Trades per calendar month per coin and combined (entry month), common period from SOL's first full month."""
import statistics
from collections import Counter
from types import SimpleNamespace

import bt

A = SimpleNamespace(start="2020-01-01", end="2100-01-01", don=20, ema=200, atr=14, sl=2.5, trail=3.0, exit="trail",
                    fee=0.0005, slip=0.0001, risk=0.01, sides="both")
months = None
per = {}
for key in ("binance", "eth", "sol"):
    tr = bt.run(bt.load(key), A, bt.funding(bt.SYMBOL[key]))
    per[bt.SYMBOL[key]] = Counter(t["entry_utc"][:7] for t in tr)
ms = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if "2020-11" <= f"{y}-{m:02d}" <= "2026-09"]
for sym, c in per.items():
    v = [c[m] for m in ms]
    print(f"{sym}: median {statistics.median(v)}/month, avg {sum(v) / len(v):.1f}, min {min(v)}, max {max(v)}")
tot = [sum(c[m] for c in per.values()) for m in ms]
tot_sorted = sorted(tot)
print(f"ALL 3: median {statistics.median(tot)}/month, avg {sum(tot) / len(tot):.1f}, range {min(tot)}-{max(tot)}, "
      f"10th-90th pct {tot_sorted[len(tot) // 10]}-{tot_sorted[9 * len(tot) // 10]} ({len(ms)} months)")
