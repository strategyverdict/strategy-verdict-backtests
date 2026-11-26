# IFVG + CISD strategy (Neeraj Joshi & Team video, 29:17) — exact mechanical rules, written before running

Source: the Neeraj Joshi & Team IFVG + CISD video (29:17), transcribed with Whisper and read frame by frame.
Instrument and timeframe in the video: **BTC perpetual, 15-minute**.

## What the video says (quotes and paraphrases from the transcript)
1. FVG: a "bigger than normal" candle; the gap between the candle before it and the candle after it.
   Bullish FVG = a big green middle candle; bearish = a big red one.
2. Only the first touch is valid. A tiny FVG should be skipped. A retest within 4–7 candles is better.
3. **IFVG:** when an FVG fails (price goes through it), "it inverts": a failed bearish FVG becomes support.
4. **CISD:** after the impulsive move the other way, draw a line at the close of the candle before the
   opposite-colour run (equivalently, the open of the first candle of that run). When a candle closes
   beyond the line, CISD is confirmed.
5. **Entry:** after CISD is confirmed, when price comes back and taps the IFVG ("if price hasn't come to
   the IFVG, no entry").
6. **Stop loss:** beyond the swing low/high, "with a little margin". **Target 1:2.**
7. Liquidity sweep (a swing low taken, then a close back above) and BPR (a bullish and a bearish FVG at the
   same place) make the level stronger. Trend: "trade FVGs with the trend". The IFVG + CISD set-up is
   itself the trend-change confirmation.

## Exact rules — DEFAULT ("same to same", no optimisation)
For a BUY (the SELL is the mirror):
- **Bearish FVG** at bar i: H[i] < L[i−2], middle candle red, and the middle candle's body ≥ 1.5 × the
  average body of the 20 bars before it ("bigger than normal"). Zone = [H[i], L[i−2]].
- **Inversion → bullish IFVG:** a later bar closes above the zone top (L[i−2]) within 20 bars of formation.
  If the FVG was touched but no close went through it, it is not inverted.
- **CISD:** the level is the open of the first candle of the latest consecutive run of red candles before the
  inversion bar. Confirmed by the first close above that level, at or after the inversion bar (within 10 bars).
- **Entry:** after CISD confirmation, a limit at the IFVG top. It is filled when price taps it within **7 bars**
  (the "4–7 candles" guidance). It is cancelled if the 2R target is reached before the tap.
  First tap only. One position at a time.
- **Stop:** the lowest low from the FVG's first candle up to the CISD bar (the swing low), minus a margin of
  0.1 × ATR(14).
- **Target:** 2R. **Time stop:** 96 bars (24 h on 15m), then exit at the close. If stop and target are hit
  in the same bar, the stop counts.
- No trend filter, no BPR requirement, no sweep requirement (they are "extra strength", not entry conditions).

## Robustness grid (reported, NOT used to rescue the default)
Displacement {1.0, 1.5, 2.0} × retest window {7, 20} × trend filter {none, H4 EMA50} × BPR required {no, yes} ×
sweep required {no, yes} × timeframe {M15, M5} = 96 configs at 2R. The best on BTC 2017–2021 is frozen
and run on BTC 2022–26 and the 11 other instruments (same Strong / Weak / Dead rule as before).

## Verification before statistics
Several default trades on BTC 15m are drawn (FVG, IFVG, CISD line, entry, SL, TP) and checked against the video's
pictures **before** any statistics are run.

## Data and costs
broker MT5 M5 bars, aggregated to M15. The account's own spread by hour and measured BTC commission
($15.73 per lot per side), plus swap. The video's broker (Delta Exchange) charges differently, so the
**gross (before cost)** result is reported too.

## ADDED (2026-10-17): "another angle" — higher timeframes, declared before running
Reason: on M15 the cost is about 0.18R per trade because stops are small. On H1/H4 the stops are wider,
so any small edge is less likely to be eaten by cost. 12 configs, same IFVG + CISD rules:
TF {H1, H4} × target {1.5, 2, 3}R × session {all, London+NY = CISD bar 03:00–12:00 NY}.
Max hold is still 96 bars of the TF. Pick the best t on BTC 2017–2021 (n ≥ 50), freeze it, then test on BTC
2022–26 and the 11 other instruments. Same verdict rule. This is a new search, reported as such.
