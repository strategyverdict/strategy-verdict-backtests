# Audit: "Best Gold Trading Strategy" (Booming Bulls, youtu.be/zYGUL82NsS4) — VERDICT: FAIL

**Rules tested** (from the video, fixed in PROTOCOL.md before any result):
- XAUUSD on the 5-minute chart.
- Volume profile from the start of the day to 16:00 India time; Value Area 70%, 24 rows; only VAH and VAL are used.
- After 16:00, only "trap" trades: price returns into the value area from above → SELL, from below → BUY.
- Stop of $5–10 at the tip of the move; target 1:1.5 (also 1:2 and 1:3 tested).
- At most 2 trades a day; after a target, stop for the day.

**Data:** Broker MT5 feed, XAUUSD, M1 + M5, Dec 2019 → Nov 2026: 1,632 trading days and 1,750 trades. Trade outcomes are resolved on M1 bars. Costs: $0.30 per round trip (zero-cost row also shown).

## Results (R = multiples of the stop)

| Period | Trades | PF | Profitable trades | Total R |
|---|---|---|---|---|
| 2020–2023 (DEV) | 956 | 0.97 | 43% | −13.2 |
| 2024 (VAL) | 275 | 0.80 | 39% | −31.5 |
| 2025 → Nov 2026 (HOLD, report only) | 519 | 0.84 | 38% | −49.8 |

- **With zero cost:** DEV PF 1.07, VAL 0.87, HOLD 0.90. Even with no fees at all, only one of the three periods is barely positive.
- **Other targets.** 1:2 and 1:3 are worse in every period; at 1:3, HOLD is −89.7R.
- **Other stops.** Variant S8 (fixed $8 stop) and variant B (profile starting from the previous day) also fail in every period.
- **By year (main rule):** 2020 +7.2R, 2021 −2.6, 2022 −37.7, 2023 +20.0, 2024 −31.5, 2025 −18.7, 2026 −31.2.
- **May–June 2025**, when the video was recorded: 43 trades, total +0.2R, 42% profitable. That is flat, not "1:1.5, 1:2, 1:3 done".
- **Random control (DEV+VAL).**
  - The strategy's total is −44.7R.
  - Random entries on the same days, in the same direction and with the same stop and target, have a median of −48.5R.
  - The strategy beats only 58% of random runs, so it is no better than chance.

## Why the video looked good

- **Hand-picked days.** Every day shown in the video ends in profit or no trade; over 7 years, 38–43% of trades are profitable.
- **Stops placed by hand afterwards.** "$8, maybe $10, maybe $13, otherwise put it above the level" is decided after looking at the chart. Our rule is fixed in advance ($5–10 at the tip).
- **Targets chosen afterwards.** "1:1.5 done, 1:2 done, 1:3 done" is read from the chart after the move has happened.
- **Exits are unclear.** 351 of 1,750 trades (20%) hit neither the stop nor the target by the end of the day.

## TradingView check (tv/ screenshots, Pine: SV_Gold_VA_Trap.pine)

- OANDA:XAUUSD 5m. The free plan only has 5m history for **5 Oct → 4 Nov 2026**, so TradingView can show one month.
- Result for that month: **25 trades, PF 1.21, +$24.83 per 1 oz, 44% profitable**. The max drawdown of $53.86 was larger than the final profit.
- **One good month proves nothing.** Over the 77 months in our 7-year test, 19 had PF ≥ 1.2 and 33 ended positive, yet the 7-year total is −94.6R. A month like this one happens roughly 1 time in 4 by luck.
- A Pine bug was fixed before these screenshots: the first version left the 22:00–24:00 UTC part of the session out of the profile. Its result for the same month was 26 trades, PF 1.06.

## Heatmap — every target × stop combination over all 7 years (PF)

| Stop \ Target | 1:1 | 1:1.5 | 1:2 | 1:3 |
|---|---|---|---|---|
| Tip of the move, $5–10 | 0.87 | 0.90 | 0.86 | 0.86 |
| Fixed $5 | 0.88 | 0.90 | 0.89 | 0.87 |
| Fixed $8 | 0.93 | 0.89 | 0.85 | 0.84 |
| Fixed $10 | 0.89 | 0.88 | 0.86 | 0.86 |

None of the 16 combinations reaches PF 1.0. **No setting works.**

## Monte Carlo — 1,000 simulated years

- Setup: a 100 account, 1 part risk per trade, 276 trades a year, drawn at random from the real 7-year trades.
- **Median: 85.7.** 812 of the 1,000 years end below 100.
- Best year: 154.3. Worst year: 44.3.

## Limits of this audit

- The volume profile comes from M1 tick volume, which approximates TradingView's FRVP; OANDA on TradingView also uses tick volume.
- The "start of day" is set to 18:00 New York. The profile starting from the previous day was tested as variant B, and it also fails.
- The M1 export has a gap from 19 Oct to 3 Nov 2026, so the last two weeks are missing from our engine. That is 2 weeks out of 7 years.
- No discretionary filters were added, because the video says there are no other criteria ("aur koi criteria nahi hai").

**Pass rules 1 and 2 failed, so the verdict is FAIL. No variant passes.**
