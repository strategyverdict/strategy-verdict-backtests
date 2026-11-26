# Gold Morning Star (trend) — rules written BEFORE any result (9 Nov 2026)

Source: Instagram reel DfdCVRPPFjA (@zerotrade_ai "ZeroTrade", 7 Nov 2026). Caption gives the full rules.
Their claims: 5 years of gold, **512 trades, 43% won, avg win ≈ 2× avg loss**, worst day −3.6%, max DD 7.5% at 1% risk,
81% of 1,000 simulated FTMO challenges passed (median 155 days), best run 7 targets in a row.

## Rules (their words → exact rule)
| Their words | Exact rule (main) |
|---|---|
| "gold on the 1-hour chart" | XAUUSD, 1h candles (UTC) |
| "price must be above the 14 and the 200 moving averages" | close of candle 3 > SMA14 and > SMA200 (variant: EMA) |
| "a falling candle" | candle 1 bearish (close < open) |
| "a small candle" | candle 2 body ≤ 50% of candle 1 body (variant 33%) |
| "a strong rising candle" | candle 3 bullish and closes above the midpoint of candle 1's body (classic morning star) |
| "buys when the price goes higher than the third candle" | buy-stop at candle 3 high, valid for the next candle only (variant: next 3 candles) |
| "stop at the lowest point of the three candles" | stop = min low of candles 1–3 |
| "target is 2× the risk" | target = entry + 2 × (entry − stop) |
| "for a sell, everything is the opposite" | evening star below both MAs, sell-stop at candle 3 low, stop = max high |
- One position at a time. A new signal while in a trade is ignored. No time exit (trade runs until stop or target).
- Same-candle stop & target: resolved with 5-minute data where available (HistData 2019+); otherwise stop first (conservative), and target-first shown as a check.
- Gap through the entry: filled at the open if it opens beyond the trigger.

## Costs
Round trip 0.012% of price (same as the forex/metals protocol) + swap 0.0015%/day held. Also shown with ×2 cost and with zero cost.

## Data (two independent sources)
- A: Dukascopy 1h, 2016-01 → 2026-10.
- B: HistData 1m → 1h (and 5m for intrabar order), 2019-01 → 2026-10.
- "Their" window: last 5 years, 2021-11 → 2026-10. Also full history and year by year.

## Pass bar (same as the channel)
PF ≥ 1.2 after costs, expectancy > 0, positive in most years, robust across both data sources and the small-variant changes.
We report the main version FIRST and do not pick the best variant after looking.
