# Neeraj Joshi — "My Favourite Trading Strategy for Beginners" (SMC: BOS/CHoCH + FVG) — PRE-REGISTERED RULES

Source: https://youtu.be/QBjhVcW0OJQ (Neeraj Joshi, 5.31M subs, 10:57, uploaded 8 Nov 2025, recorded Wed 8 Oct 2025 ~15:22 IST
on Delta Exchange India; ETHUSD for the structure lesson, BTCUSD 1h for the FVG trades). Locked 23 Oct 2026 BEFORE any backtest run.

## His rules (captions 00:30–10:30 + frames)
1. Two charts: 4h (higher TF) for trend, 1h for entries. "Bade time frame mein karenge to zyada better."
2. Trend = market structure. Higher highs broken -> BOS (trend continues). A close below the last higher low -> CHoCH
   (uptrend -> downtrend). Uptrend -> only BUY; downtrend -> only SHORT. (02:00–04:30)
3. Entry PD array = Fair Value Gap on 1h, made by a BIG candle. Bearish: rectangle from the LOW of the candle before the
   big red candle to the HIGH of the candle after it. Bullish mirror (high of candle before, low of candle after). (06:30, 08:30)
4. Enter when price comes back to the FVG (its near edge); "safer" option = 50% of the FVG, but it fills less often. (07:00)
5. Stop loss just beyond the FVG ("thoda sa upar"). Target = the visible swing low (short) / swing high (long). (07:30, 09:00)
6. Not every FVG fills; an unfilled FVG can still trigger later if price comes back. (10:00)
Claims: works on "har type ke chart"; examples "1:3 ke aaspaas", "1:5". No win-rate claim. Promotes Delta Exchange referral + Adirah AI.

## Mechanical version (faithful default — no tuning)
- Data: Binance USDT-M perp BTCUSDT 1h + 4h, 2020-01-01 -> 2026-10-22 (official exchange candles, UTC). Cross-check: ETHUSDT.
- 4h structure: pivot high/low with N=3 bars each side, confirmed only after the 3 right bars CLOSE (no look-ahead).
  Trend flips UP when a 4h candle CLOSES above the last confirmed pivot high; DOWN when it closes below the last confirmed
  pivot low (BOS and CHoCH are the same event mechanically: a close through the last swing). A 1h bar uses the trend
  from the last 4h candle that closed at or before that 1h bar's open.
- 1h FVG (candles c1,c2,c3, decided at c3 close): bullish if c3.low > c1.high and c2 is green; bearish if c3.high < c1.low
  and c2 is red. BIG candle: |c2 close - c2 open| >= 1.0 x ATR14(1h) at c2.
- Only FVGs in the 4h trend direction at c3 close. Limit order at the NEAR edge (bull: c3.low, bear: c3.high), live from
  the next bar for up to 72 1h bars. Each FVG can fill once. Cancel if the 4h trend flips before the fill.
- Stop = FAR edge -/+ 0.25 x ATR14(1h) (bull: c1.high - buffer; bear: c1.low + buffer).
- Target = the swing extreme of the move: bull = highest high from c1 to the bar before the fill; bear = lowest low.
  (Matches his E1: target at the 7 Oct 23:30 IST swing low.) If target is not beyond entry -> skip.
- One position at a time. Touches of other FVGs while in a position consume those FVGs (no stacking).
- Fills: limit entry at the limit price (gap-through opens fill at the open = better, but we book the limit price —
  conservative). On the fill bar only the STOP is checked (stop before target). Afterwards per bar: stop first, then target.
  Stop fills at the WORSE of stop price and bar open (gaps). Target is a limit (fills at target).
- Costs (REAL Binance VIP0): entry limit maker 0.02%, target maker 0.02%, stop taker 0.05% + 0.01% slippage.
  Funding: real Binance BTCUSDT funding for every 00/08/16 UTC settlement held (long pays positive rate).
  Also reported: gross (0), all-taker 0.05%/side, stress 0.07%/side, break-even fee/side.
- Risk 1% of equity per trade (leverage = position size), R-multiples reported.

## Declared robustness grid (one step each, from the main)
pivot N 2/5 · big-candle 0 / 1.5 ATR · entry 50% of FVG · stop buffer 0 / 0.5 ATR · target = most recent confirmed 1h
pivot (N=3) / fixed 1:2 / fixed 1:3 · expiry 24/168 bars · no trend filter · ETHUSDT.

## PASS rule (all on the REAL-fee line) — per [[srp-svp-strategy-standard]]
>=150 trades, >=50 OOS (OOS = 2024-10-01 -> end, sealed). PF >= 1.25 overall and >= 1.15 OOS. Avg R > 0 with bootstrap
95% LB > 0. Break-even cost >= 2x real cost. Drop top 5% trades -> still > 0. Beats >= 95% of 200 random-entry controls
(same 4h trend filter, same stop-distance distribution, same target rule, market entry at random 1h bars).
Verdict words: PASS / CONDITIONAL / FAIL.

## His examples to replicate (IST)
E1 SHORT 8 Oct 2025 ~13:30, stop 681.3 (0.55%), target 2,328.4 (1.90%), RR 3.42 — outcome unknown at recording.
E2 BUY 4 Oct 2025 00:30, stop 1.28%, RR 2.2, closed 5 Oct 13:30 in profit.
E3 BUY ~29 Sep 2025, target ~1 Oct 2025, "1:3 ke aaspaas".
