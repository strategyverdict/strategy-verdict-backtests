# Strategy Verdict — open backtests

**Hype nahi, proof.** This is the code behind the YouTube channel
[Strategy Verdict](https://www.youtube.com/@strategyverdict).

Trading strategies are sold to retail viewers every day with claims like "90 % win rate" or
"$2,000 a month". On the channel each one is tested on real historical data, on **every signal**,
not on hand-picked chart examples. This repository holds the rules and the code of those tests, so
anyone can re-run them and check the verdict.

## How every test is done

1. **Rules first.** The strategy's rules are written down from the original video (with timestamps)
   *before* any result is seen. See `RULES.md` / `PROTOCOL.md` in each folder.
2. **Every signal.** The backtest takes each signal the rules produce, over years of data and
   several markets.
3. **Costs included.** Fees and slippage are counted; results are shown before and after costs.
4. **Checks.** Year by year, market by market, against random entries, and with the rule's
   parameters moved, so one lucky setting cannot carry a verdict (`checks.py`).
5. **Verdict.** PASS or FAIL is decided by a rule fixed in advance, not by the best-looking variant.

## Tests in this repository

| Folder | Strategy tested | Video | Verdict |
|---|---|---|---|
| `zero-se-trading-1-candles` | Zero Se Trading, Part 1 (beginners): candles, timeframes, "green after green?" check | [watch](https://youtu.be/vhFRcae_rTk) | educational, see `README.md` |
| `multi-timeframe-neeraj-joshi` | Multiple-timeframe analysis (PDH/PDL sweep, 4h structure, 15m entry) | [watch](https://youtu.be/idHiwICQlr4) | FAIL |
| `ema20-scalping-tanisha-garg` | 5-minute scalping with the 20 EMA | [watch](https://youtu.be/El6XRU_NWyw) | FAIL |
| `5ema-setup-subasish-pani` | 5 EMA "alert candle" setup | [watch](https://youtu.be/_eKitJ1TLpY) | FAIL |
| `5-chart-patterns-neeraj-joshi` | Wedge, flag, rectangle, double top/bottom, head and shoulders | [watch](https://youtu.be/XLlp9Ckcxbw) | FAIL |
| `rsi-divergence-naked` | RSI divergence on its own | [watch](https://youtu.be/4ucI2a1TmCQ) | FAIL |
| `rsi-divergence-6-confluences` | RSI divergence with six confluences | [watch](https://youtu.be/4ucI2a1TmCQ) | borderline, not a pass |
| `millionaires-crypto-p4-provider` | "Millionaires' crypto strategy" (15m intraday) | [watch](https://youtu.be/siGDvZ2YuwM) | FAIL |
| `ny-orb-trade-with-pat` | New York opening-range breakout with displacement and FVG pullback | [watch](https://youtu.be/YZLKi7eppEQ) | FAIL |
| `crt2-neeraj-joshi` | CRT 2.0 (candle range theory) | [watch](https://youtu.be/91iM_c6oOGs) | FAIL |
| `gold-value-area-trap-booming-bulls` | Gold value-area "trap" strategy | [watch](https://youtu.be/m1v-x_xuNCw) | FAIL |
| `5ema-reversal-anant-ladha` | 5 EMA reversal | [watch](https://youtu.be/NCL-KcclMwE) | FAIL |
| `smc-fvg-neeraj-joshi` | SMC: 4h BOS/CHoCH + 1h FVG entry | [watch](https://youtu.be/ldZQiIAoAcQ) | FAIL |
| `20-candle-swing-neeraj-joshi` | "20 Candle" breakout swing, EMA 200 + ATR trail (BTC 4h) | [watch](https://youtu.be/TOG7toBJUWs) | see video |
| `simplest-range-swing-anant-ladha` | "Simplest Trading Strategy": range + swing reversal | [watch](https://youtu.be/2liMPxLtLbc) | FAIL |
| `9-20-ema-stock-burner` | 9-20 EMA intraday (NIFTY / BANKNIFTY) | [watch](https://youtu.be/HUwmPqyBRys) | see video |
| `2-candle-scalping-neeraj-joshi` | 2-candle breakout scalping (BTC 15m) | [watch](https://youtu.be/7HKk8L3YB_M) | FAIL |
| `ifvg-cisd-neeraj-joshi` | IFVG + CISD (BTC 15m) | [watch](https://youtu.be/h_P38LIauhg) | FAIL ("DEAD") |
| `supply-demand-50-trade-with-pat` | "$50 every morning" supply and demand | no video yet | see `RULES.md` |
| `gold-morning-star-zerotrade` | Gold morning-star pattern in a trend | no video yet | see `RULES.md` |

More tests are added as videos are published.

## Running a test

Python 3.10+ with `pandas`, `numpy` and `pyarrow`.

```
pip install pandas numpy pyarrow
python bt.py
```

The scripts read price history from a local `data/` folder (parquet files). The data itself is not
in this repository because of its size. Each folder that needs its own download has a `get_*.py`
script (Binance public klines, Dukascopy, HistData); set the paths at the top of `bt.py` to where
you saved the files.

TradingView users: folders with a `.pine` file contain the same rules as a Pine Script strategy for
the Strategy Tester.

## What this is not

Educational content only. Nothing here is financial advice or a signal service. A FAIL verdict
means the rules, exactly as stated in the source video, did not hold up on the data tested; it is
not a statement about any person. Trading carries a risk of loss.

## Licence

MIT. See `LICENSE`. If you find a mistake in a test, open an issue: corrections are welcome and
will be credited.
