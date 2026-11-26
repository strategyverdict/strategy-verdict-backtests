# Anant Ladha — "Simplest trading strategy of 2026" (YouTube TC9gZ7MPUVg, 11:20, 3.11M subs)

Rules written from the FULL video (YouTube Hindi captions + Whisper re-listen of key windows + full-res frames)
BEFORE any backtest. Timestamps refer to the video.

## What he shows (facts from frames)
- TradingView, symbol **BTCUSD (BITSTAMP)**, **15-minute** candles, chart timezone **UTC+5:30 (IST)** (01:15, 05:50, 10:40).
- Replay on 26–31 July 2026; examples: 30 Jul (01:00–03:00), 30 Jul again (03:00–06:30), 27 Jul (09:20–11:00).
- Delta Exchange India affiliate link (10% fee discount) + "private group" form in description (08:00).

## Rules (as he states them)
1. **Levels before the new day (01:00, 03:30):**
   - **Range High / Range Low** = previous day's highest and lowest point ("30th ka highest aur lowest point").
   - Zoom out → **Swing High** = immediately previous "achha khasa" swing high above it; **Swing Low** = immediately
     previous swing low below it. → 4 lines.
2. **Wait** while the day forms; act only when price reaches one of the 4 lines (01:30).
   Swing levels = highest reversal probability; range levels also tradable (03:50, 07:30, 08:30).
3. **Short at a high level:** after reaching the level, a reversal candle (long upper wick) then a **red candle**;
   **entry when that red candle's low breaks** (02:00). Long at a low level: mirror (green candle, entry on its high break) (04:30).
   Confirmation (08:30): "next red candle breaks below and closes below" — tested as variant.
4. **Stop-loss** = the highest point of the setup (the extreme the move reached at the level), NOT the range line (02:00, 05:00).
5. **Target:** minimum **1:2 / 1:2.5** (04:50); optionally 1:3, or the opposite support; partial booking + trail mentioned (05:30).
6. **Intraday:** a trade still open at day end is closed flat ("din mein flat pe trade katni padi") (06:30).
7. Multiple trades a day allowed (27 Jul example: 4 trades, 3 wins, 1 SL) (10:30).

## His claims (the "daawa")
- "Itni simple strategy … **paisa bhi mil raha hai**" (00:00).
- "Minimum **60–70% of the time** market stays between these lines" (07:00).
- Works on Indian market, stocks, crypto, gold, US markets "**utni hi efficiency se**" (00:30).
- "Success ki probability bahut high" at swing levels (07:30).

## Mechanical translation (locked before testing)
- Data: Bitstamp BTCUSD 15m (same exchange/symbol), 2020-01-01 → latest. Day = IST calendar day.
- Range H/L = previous IST day's high/low.
- Swing High = most recent pivot high (fractal, N bars each side on 15m) that formed before the day start
  and is ABOVE Range High; Swing Low mirror. Main N = 5 (also report N = 3, 10 for robustness).
- Trigger: a 15m candle's high ≥ level (short side) / low ≤ level (long side), within the IST day.
- Signal candle: first red candle (close < open) at/after the touch whose high is within the touched zone
  (high ≥ level); entry = sell-stop at its low on the NEXT candles (valid for 4 candles, else cancel).
- SL = highest high from the touch candle through the signal candle (+0, no buffer). Long side mirror.
- TP = entry ∓ R × risk, R ∈ {2 (main), 2.5, 3}. One position at a time; new setups after it closes.
- Day-end: close at last 15m close of the IST day.
- Same-candle SL & TP → assume SL first (conservative); later re-checked on 1-minute data.
- Costs: report **gross (0 fees)** AND **net 0.07% per side** (our standard).
- Also measured: his "60–70% of time inside the lines" claim, directly.

## PASS rule (pre-registered)
PASS only if, on the main variant (N=5, 1:2, net of fees): profit factor > 1.2, positive in ≥ 4 of the 6 years,
and positive on the out-of-sample split (2024-01-01 →). Otherwise FAIL → video.

## Engine notes (added 21 Oct 2026 after independent reconciliation)
- R1 Stop extreme = running extreme since the FIRST touch that armed the level that day; it persists across cancelled
  signals until a trade closes (faithful to "highest point of the setup"; wider, conservative stop).
- R2 A new extreme beyond the setup extreme cancels a pending stop order (stale signal).
- Re-arm: after an exit the level re-arms on the next candle beyond it (no fresh-touch requirement). Fresh-touch variant
  tested by the independent agent: 3,004 trades, gross +0.025R, Binance fees -0.185R -> FAIL either way.
- Fills: stop entries / stop-losses at the worse of trigger and candle open; limit TP at target; same-candle SL+TP = SL
  (1-minute resolution changes gross by +0.02R, 22 of 6,879 exit bars ambiguous).
- Independent check: a second, independent check ran this engine on 1m-resampled Bitstamp data -> 29/29 identical trades for
  26-31 Jul 2026 and 6,869/6,878 identical over the full history.
