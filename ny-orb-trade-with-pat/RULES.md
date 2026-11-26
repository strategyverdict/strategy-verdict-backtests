# ORB + Displacement + Demand/FVG pullback — rules written BEFORE any result (9 Nov 2026)

**VERDICT: FAIL**
Main (Addendum 3: Entry A engulfing, TP 1.5R, Step 2 ON; BTC, ETH, Gold): 406 trades, 42.4% win (claim 79.45%), −0.016R per trade before fees, **−0.146R per trade after fees**, PF 0.72; positive in 0 of 3 markets and 1 of 8 years. All 8 variants negative after fees (best −0.028R). (Source: `pat.py` output.)

Source: Instagram reel DaAm02rTUaX (@algotrader.sahil, "Trade with Pat" strategy).
Reel claims: original "79.45% accuracy over 1000 backtests"; his algo "1 year forex: 52.4% return, 61% win rate, 12.8% DD".

## Rules (as said in the reel, made exact)
- Chart: forex 5-minute, New York time (DST handled).
- **ORB** = high / low of the first 3 five-minute candles after the NY open.
  - Main: 09:30 ET (LuxAlgo ORB default, NY stock open). Variant: 08:00 ET (forex NY open).
- **Displacement (long):** 3 consecutive green candles, each body ≥ 1.2 × median body of the previous 50 candles; the 3rd one closes above the ORB high. Must start after the ORB closes and before 12:00 ET.
- **Demand zone** = from the low of the candle just before the move (or the 1st move candle, whichever is lower) up to the open of the 1st move candle.
- **FVG** = gap between candle-1 high and candle-3 low (only if candle-3 low > candle-1 high).
- **Entry:** after the displacement, price comes back into the FVG or the demand zone (low touches its top), then a **big green candle** (body ≥ 1.2 × median body) closes → BUY at that close. Entry window ends 12:00 ET.
- **Cancel** if a candle closes below the zone low before entry.
- **Stop** = zone low − 10% of zone height. **Target** = 1.5R (main) and 2R (variant).
- Trades not finished are closed at 16:00 ET. One trade per pair per day (the first valid one, long or short).
- **Sell** = exact mirror.

## Data and costs
- FXCM public 1-minute BID data → 5-minute, 2016-01 → 2026-10.
- Pairs: EURUSD GBPUSD USDJPY AUDUSD USDCAD GBPJPY.
- Round-trip cost: EURUSD/USDJPY 0.010%, GBPUSD/AUDUSD/USDCAD 0.013%, GBPJPY 0.020% (same table as the forex protocol). Also shown at ×2 cost.

## Addendum (9 Nov 2026) — original source found, written BEFORE the new run
Original: Trade with Pat, "The ONLY Day Trading Strategy I'll use ALL 2026 (Backtested 1000 Times)",
youtu.be/E3McKlAp3qk (17 Feb 2026, 143K views). His words: "backtested 1,000 times to a win rate of 79.45%",
"in order to get a win rate anywhere close to 79%, step two session analysis is so important".
- Step 1 (same as above): 9:30–9:45 ET range, 5m displacement with big candles + close outside, demand = candle
  before the push / FVG, entry on engulfing or "demand holding", stop below demand, target 1.5–2.2R.
- **Step 2 (the reel left this out): session analysis.**
  - Asia range = 19:00 (previous day) → 02:00 ET. London = 02:00 → 08:00 ET.
  - London direction = close at 08:00 vs open at 02:00.
  - Normal day: New York **reverses** London → only longs if London was down, only shorts if London was up.
  - If London swept BOTH the Asia high and low → **continuation**: trade in London's direction.
  - Displacements in the wrong direction are skipped; the scan continues.
- Run as extra variants "+ session filter" for every row above. Same pass rules.

## Addendum 2 (9 Nov 2026) — "PAT-EXACT" rules, taken word-for-word from his transcript, BEFORE running
| His words (timestamp) | Exact rule |
|---|---|
| "first 15-minute candle of the New York Stock Exchange open… UTC-5, 9:30 to 9:45" (0:18, 4:36) | Range = high/low of 09:30–09:45 ET |
| "five-minute time frame… impulsive move… big candles… I want to see a candle closure… wick doesn't count" (0:39–2:04) | 5m. A candle must CLOSE outside the range |
| "three or four big green candles in a row" (2:25) | ≥3 consecutive big candles (body ≥ 1.2× median body of last 50) in the breakout direction; one of them closes outside the range |
| "recent structure get broken… price took out this high" (2:29) | The move's extreme must exceed the highest high (lowest low for sells) of the 12 candles before the move |
| "demand zone on the red candle before the big push, just like an order block" (2:37) | Demand = the last opposite-colour candle within 5 candles before the move; zone = its full high–low |
| "fair value gap… entry models" (2:12, 4:55) | Also any FVG inside the move (candle k+2 low > candle k high) |
| "waiting for price to come back to that level" (2:43) | Price must touch the demand zone or an FVG |
| "engulfing… bigger body… when that candle closes… enter" (2:54–3:10) | **Entry A:** a candle in the trade direction whose body engulfs the previous candle's body (previous candle opposite colour) closes → enter at close |
| "a lot of the time I'm just entering when I see the demand zone holding… as price breaks out of the demand" (3:32, 10:56) | **Entry B:** after the touch, first candle that closes beyond the high (low for sells) of the touching candle |
| "stop loss below the level of demand, even if it's a big demand" (3:12) | Stop = demand zone low (sells: high) − 10% of the zone height |
| "1.5, 1.6" (3:20) / "targeting the previous level that price just reached" (11:09) | **Target 1.5R** (main) and **target = the move's extreme** (variant) |
| Step 2 session analysis (5:53–9:45) | Same rule as Addendum 1. Run WITH it (main, he says it is needed for 79%) and without it |
- Entry window 09:45–12:00 ET; open trades closed at 16:00 ET; 1 trade per pair per day; cancel if a candle closes beyond the zone's far side before entry.
- Markets: 6 FX pairs now (FXCM 1m). Nasdaq 100 and Gold too if Dukascopy data can be fetched (he says "New York Stock Exchange open").

## Pass rules (same bar as the channel)
- Net expectancy > 0 after costs, PF ≥ 1.2, positive on ≥ 4/6 pairs, and the last 12 months positive too.
- Compare against the reel's 61% win rate and the 79.45% claim.

## Addendum 3 (10 Nov 2026) — non-forex markets, written BEFORE running
Reason: Google Ads disapproved the promo ("Complex speculative financial products" = forex/CFD). The video is remade without forex.
Same PAT-EXACT rules (Addendum 2) and the reel version (bt.py run, 9:30 ET, 1.5R, no session filter) on:
- BTCUSDT, ETHUSDT: Binance 5m, 2020-01 → 2026-09, cost 0.10% round trip (taker 0.05% × 2).
- XAUUSD: HistData 5m with the FIXED New York DST timezone, 2019 → 2026-10, cost 0.012%.
Main = Entry A (engulfing), TP 1.5R, Step 2 ON. Pass bar unchanged. Results reported as they come, whatever they are.
