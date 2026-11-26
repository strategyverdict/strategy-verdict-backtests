# CRT 2.0 (candle range theory) — backtest

Video: https://youtu.be/91iM_c6oOGs

**VERDICT: FAIL**
CRT 2.0 entry (5m FVG) with the support filter, BTC + ETH 1h: 1,901 trades, 36.8% win, **−0.189R per trade after fees** (BTC −0.242R, PF 0.73; ETH −0.135R, PF 0.84); positive in 0 of 2 markets and 3 of 14 market-years. All 8 versions (old CRT / CRT 2.0, filter on / off) negative after fees. (Source: `backtest.py` output.)

## Rules tested (from the source video: screen text and voice)

- 1-hour chart. Uptrend (close above EMA50 and EMA50 rising): longs only. Downtrend: mirror, shorts only.
- Reference candle: a red candle (for a long) or a green candle (for a short). Mark its high H and low L.
- One of the next candles sweeps L (low below L) and closes back inside the range: that is the setup.
- Cancelled if the sweep candle also takes H.
- Optional support filter: the reference low sits within 0.5 ATR of an earlier swing low.
- Entry, old CRT: market at the sweep candle's close.
- Entry, CRT 2.0: a 5-minute fair value gap formed inside the sweep wick during the sweep hour.

The full, exact definitions are in the docstring at the top of `backtest.py`.

## Files

| File | What it does |
|---|---|
| `get_data.py` | downloads Binance USDT-M perpetual candles (public data, no key) |
| `backtest.py` | the test itself, Jan 2020 to Sep 2026, fees included |
| `extra_tests.py` | variants and robustness checks |
| `CRT2_StrategyVerdict.pine` | the same rules as a TradingView strategy |
