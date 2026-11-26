# Neeraj Joshi — "20 Candle Strategy" (YouTube sUcvpDSsQz0, 21 Oct 2026) — rules locked BEFORE any backtest

Source: full Hindi transcript (YouTube captions 00:00–17:01) + frames of his backtest app and TradingView indicator.

## His rules (with timestamps)
- BTC, 4-hour candles (03:04). Mark the high and low of the previous 20 candles (03:20–03:54).
- EMA 200: price above → only BUY, price below → only SELL (04:31–04:57).
- A candle breaks out above the 20-candle high (below the low for shorts) → enter on the NEXT candle (05:45–06:12, 09:15).
- Stop loss = 2.5 × ATR(14) on 4h (06:19–07:10). He tested 1, 2, 3, 4, 5 and chose 2.5 (06:42–07:01).
- Target: trailing; move stop to break-even at 1:1, examples use 1:2 (07:21–07:52, 09:26–09:48, 11:00).
  His app card: "20-bar breakout · EMA 200 trend filter · 2.5× ATR stop · 3× ATR trail".
- Risk 3% per trade, fee 0.05% per side (Delta Exchange) (00:56–01:14).

## His claims (the "daawa")
- App, BTC 21-09-2021 → 02-09-2026: +687.9%, 264 trades, win 40.2%, PF 1.60, max DD 28.5%, fees included.
- App, Gold: +21.2%, 211 trades, PF 1.11, DD 48.5%. App, 2026 only: +44.0%, 40 trades, win 30%, PF 1.84.
- TradingView deep backtest, last 365 days: +62.08%, 30 trades, 10 winners, PF 2.638, DD 12.9%; last 90 days: 5 trades, 1 winner.
- "1:10" trade 19 → 28 Aug 2026. "4–5 trades a month".

## Mechanical translation (locked)
- Data: Binance BTCUSDT USDT-M perp 4h (main — where a futures trader trades), Bitstamp BTCUSD 4h (cross-check). UTC candles.
- Donchian: hi20/lo20 = highest high / lowest low of the 20 candles BEFORE the current one.
- Signal at candle close: LONG if close > hi20 AND close > EMA200(close); SHORT if close < lo20 AND close < EMA200.
- Entry at the NEXT candle's open. One position at a time; a signal while in a trade is ignored.
- Initial stop = entry ∓ 2.5 × ATR(14, Wilder) measured at the signal candle.
- MAIN exit (his app): trailing stop = (highest high since entry − 3 × ATR) for longs, (lowest low + 3 × ATR) for shorts,
  updated at every candle close, never loosened, never looser than the initial stop. No fixed target.
- Variant B (his manual examples): fixed target 1:2, stop to break-even once price reaches 1:1.
- Fills: stop exits at the worse of stop price and candle open (gaps); entry at open; same-candle both → stop first.
- Costs: Binance taker 0.05% per side (entry and stop exits are market/stop = taker) + 0.01% slippage per side;
  stress 0.07%. Funding: real Binance BTCUSDT funding for every 8h settlement the position is open across.
- Sizing for $: risk 3% of equity per trade (his setting) and 1% (sane); results also in R.

## PASS rule (pre-registered, SVP)
On the main exit, real fees + slippage + funding, Binance perp data 2020-01 → 2026-10:
PF ≥ 1.25 overall AND PF ≥ 1.15 out-of-sample (2024-01-01 →) AND 7-trade block bootstrap 95% lower bound of mean R > 0
AND ≥ 150 trades. Robustness: ATR stop 2.0/3.0 and Donchian 15/25 must keep net PF > 1. Otherwise FAIL (or CONDITIONAL).
