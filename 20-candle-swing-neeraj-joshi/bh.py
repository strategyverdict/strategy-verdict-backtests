#!/usr/bin/env python3
"""Buy-and-hold BTC over the same windows as the backtest (for comparison)."""
from datetime import datetime, timezone

import bt

b = bt.load("binance")
for s in ("2020-01-01", "2021-09-21", "2024-01-01", "2026-01-01", "2025-10-21"):
    t = datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
    first = next(x for x in b if x[0] >= t)
    print(f"buy & hold BTC from {s}: {first[4]:,.0f} -> {b[-1][4]:,.0f} = {100 * (b[-1][4] / first[4] - 1):+.0f}%")
