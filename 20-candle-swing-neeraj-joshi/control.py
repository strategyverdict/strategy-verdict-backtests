#!/usr/bin/env python3
"""Random-entry control: same exits (2.5 ATR stop, 3 ATR trail), same EMA200 direction filter, same costs,
but entries on RANDOM candles instead of 20-candle breakouts, with the same trade count. 200 runs.
If random entries earn as much, the breakout signal adds nothing (the edge is just 'trend filter + trailing stop')."""
import random
import sys
from types import SimpleNamespace

import bt

a = SimpleNamespace(data="binance", start="2020-01-01", end="2026-10-21", don=20, ema=200, atr=14, sl=2.5, trail=3.0,
                    exit="trail", fee=0.0005, slip=0.0001, risk=0.03, sides="both")
bars = bt.load(a.data)
fund = bt.funding()
real = bt.run(bars, a, fund)
real_avg = sum(t["r_net"] for t in real) / len(real)
ema, atr, hi, lo = bt.indicators(bars, a.don, a.ema, a.atr)
p_entry = len(real) / len(bars)

orig_ind = bt.indicators


def fake_ind(bars_, don, ema_n, atr_n, rnd=None):
    e, at, _, _ = ema, atr, hi, lo
    h2, l2 = [None] * len(bars_), [None] * len(bars_)
    for i, b in enumerate(bars_):
        if e[i] is None:
            continue
        if rnd.random() < p_entry * 3:          # roughly same number of trades after 'one at a time'
            if b[4] > e[i]:
                h2[i], l2[i] = b[4] - 1e-9, -1e18      # forces a LONG signal (close > hi, > ema)
            else:
                h2[i], l2[i] = 1e18, b[4] + 1e-9       # forces a SHORT signal
        else:
            h2[i], l2[i] = 1e18, -1e18                 # no signal
    return e, at, h2, l2


runs = int(sys.argv[1]) if len(sys.argv) > 1 else 200
avgs, counts = [], []
for k in range(runs):
    rnd = random.Random(k)
    bt.indicators = lambda b, d, en, an, rnd=rnd: fake_ind(b, d, en, an, rnd)
    tr = bt.run(bars, a, fund)
    avgs.append(sum(t["r_net"] for t in tr) / len(tr))
    counts.append(len(tr))
bt.indicators = orig_ind
avgs.sort()
beat = sum(x >= real_avg for x in avgs)
print(f"real breakout strategy: {len(real)} trades, avg net {real_avg:+.3f}R")
print(f"random entries ({runs} runs, ~{sum(counts) // runs} trades each): median avg {avgs[runs // 2]:+.3f}R, "
      f"5%..95% [{avgs[int(.05 * runs)]:+.3f}, {avgs[int(.95 * runs)]:+.3f}]R")
print(f"random runs that matched or beat the real strategy: {beat}/{runs}  (p ~ {beat / runs:.3f})")
import json  # noqa: E402
json.dump(dict(real=round(real_avg, 4), random=[round(x, 4) for x in avgs], beat=beat, runs=runs),
          open(bt.HERE / "out" / "random_control.json", "w"))
