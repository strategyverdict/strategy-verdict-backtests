# Zero Se Trading, Part 1: candles and charts (BTC data checks)

Our video: https://youtu.be/vhFRcae_rTk

An educational video for beginners. The beginner ideas in it are checked on Bitcoin (BTCUSDT perpetual), Jan 2020 to Sep 2026, on 5m, 15m, 1h, 4h and 1d candles.

- `get_data.py` downloads the data (Binance public klines) into `data/`
- `test.py` runs every check and writes `out/results.json` plus the heatmap tables `out/heat_*.csv`
- `noise.py` compares the "green candle by weekday x hour" heatmap with coin-flip shuffles (`out/noise.json`)

## Results (`out/results.json`)

| Check | Result |
|---|---|
| Next candle green after a green candle | 47.0–48.0 out of 100 on every timeframe (5m to 1d) |
| Next candle green after a red candle | 51.8–55.9 out of 100 |
| After 3 green candles in a row (1h) | 43.7 out of 100 |
| Year by year (1h, after a green candle) | 45.9–49.4, below 50 in all 7 years |
| Buy at the close of every green 1h candle, sell at the next close (29,987 trades) | about zero before costs, falls steadily after a 0.10 round-trip cost per trade |
| 1h candles whose wicks are longer than the body | 61.7 out of 100 |
| Most active hour (Pakistan time, UTC+5) | 7 pm; quietest 10 am; Saturday/Sunday ranges about one third smaller |
| Green-candle heatmap spread | real 41.8–59.4 vs coin-flip median 43.8–57.8 (2 of 500 shuffles as wide) |

Conclusion: candle colour alone does not predict the next candle; costs make "buy after green" lose. Times of day with bigger moves are real.

Educational content only. Trading carries a risk of loss.
