# Gold "Value Area Trap" strategy — audit protocol (written BEFORE any result, 4 Nov 2026)

**Source:** "Best Gold Trading Strategy Explained || Entries, Exits & Risk Management", Booming Bulls (youtu.be/zYGUL82NsS4, ~16 min). The rules below are read from the video's transcript.

## Rules as the video states them

1. **Chart.** XAUUSD, 5-minute (the video uses OANDA and says the strategy is better on COMEX GC). Session breaks on.
2. **Levels.** Draw a Fixed Range Volume Profile from the start of the trading day until 16:00 India time (10:30 UTC). Settings: Value Area 70%, 24 rows. Use only the VAH ("upper level") and the VAL ("lower level"); no POC.
   - At one point the video says to start "from yesterday's start". This is tested as variant B.
3. **Entries, after 16:00 IST only.** "Trap" trades, never a reversal from inside the area.
   - **SELL** when price was above the VAH and a 5-minute candle closes back below it.
   - **BUY** when price was below the VAL and a 5-minute candle closes back above it.
   - If price is inside the area at 16:00, it must first leave the area, then come back in.
4. **Stop.** Just beyond the level or the tip of the move. In the video it is "$7–10, don't be stingy", and if the tip needs more than ~$10 he puts ~$8 beyond the level.
5. **Target.** Fixed risk:reward with no trailing:
   - 1:1.5 for new or funded traders
   - 1:2 for new traders on real accounts
   - 1:3 for experienced traders
6. **Per day.** At most 2 trades. After a target, stop for the day; after a stop-out, one more try.

## How each rule is coded (fixed now, before any result)

- **Data.** A broker's MT5 feed for XAUUSD (a CFD like OANDA), M5 and M1, Dec 2019 → Nov 2026, from a read-only export.
  - Server time is New York + 7 h.
  - A trading day runs from 18:00 to 17:00 New York time.
- **Volume profile.**
  - M1 tick volume from the trading-day open to 10:30 UTC.
  - Each M1 bar's volume is spread evenly over its high–low range.
  - The range is split into 24 equal rows.
  - VA = 70%, built from the POC outward, each step adding the larger neighbouring row, as TradingView does.
- **Signal.** A 5-minute close crosses back into the area: `prev_close > VAH and close <= VAH` → sell; `prev_close < VAL and close >= VAL` → buy.
  - The previous close may be the 16:00 bar itself, so a move outside before 16:00 counts.
  - The entry fills at the **open of the next 5-minute bar**.
- **Stop (main rule).** Tip = the most extreme high (for a sell) or low (for a buy) of all 5-minute bars since price last closed on the other side of the level.
  - Stop distance = tip − entry + $1, clamped to the range **$5 to $10**.
  - Variant S8: a fixed $8 stop.
- **Target.** Main rule **1:1.5**; 1:2 and 1:3 are also reported.
- **Exits.**
  - Stop and target are checked on M1 bars. If both are hit in the same M1 bar, it counts as the **stop**.
  - A trade still open at the end of the trading day (17:00 NY) is closed at that bar's close.
- **Costs.** The main result uses $0.30 per round trip per ounce (typical raw spread + commission). Zero cost is shown as a sensitivity line.
- **Result unit.** R (P/L ÷ stop distance).

## Pass rules (all are required for "PASS")

1. **DEV (2020–2023):** PF ≥ 1.2 and at least 150 trades.
2. **VAL (2024):** PF ≥ 1.1.
3. **HOLD (2025 → Nov 2026, sealed until rules 1–2 pass):** PF ≥ 1.1 and total R > 0.
4. **Random control.** Same days, same direction, same stop and target, but the entry is a random 5-minute bar after 16:00 IST. The main rule's total R must beat the 95th percentile of 200 random runs on DEV+VAL.

If it fails, the video is "Verdict: FAIL". Variants (B, S8, 1:2, 1:3) are reported but cannot rescue a fail. Picking the best variant after seeing results is curve-fitting.
