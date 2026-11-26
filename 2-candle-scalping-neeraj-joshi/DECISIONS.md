# Video 3 backtest — pre-registered (2026-10-19 04:10 PKT, before any result)
Source rules: RULES.md (Neeraj Joshi, UeV17V0YldM). The 3 ambiguous choices below were decided before running.
Data: Binance USDT-M perpetual BTCUSDT 15m klines (his chart: TradingView BTCUSD CRYPTO index 15m — prices differ by a few $; documented).
Session: India time 08:00–24:00 = 02:30–18:30 UTC; pattern + entry must both be inside session.
Pattern: candles c1,c2 consecutive. LONG setup: c1 green (C>O), c2 red (C<O), |O2−C1| ≤ 0.05%·C1. Level = max(C1,O2) (resistance).
         SHORT setup: c1 red, c2 green, |O2−C1| ≤ 0.05%·C1. Level = min(C1,O2) (support).
Trigger: one of the next 3 candles (c3..c5) CLOSES beyond the level (long: close > level; short: close < level). Later = invalid.
Big-move filter (primary ON): skip if |C1 − C(8 candles before c1)| > 2×ATR14 (15m). Robustness: filter OFF.
Entry (primary): close of the breakout candle. Robustness: next candle open.
SL: breakout candle low (long) / high (short); if entry==SL distance < 0.02% of price → skip (degenerate).
TP: entry ± 2×risk. Intrabar: if a candle touches both SL and TP → count SL (conservative). One position at a time; no new
signals while in a trade. Positions are NOT force-closed at session end (he holds; session applies to entries only).
Costs: futures taker 0.05%/side + slippage 0.02%/side (≈0.14% round trip of notional); reported gross & net, in R.
Periods: full history 2020-01-01 → 2026-10-17; SELECTION ≤ 2023-12-31, HOLDOUT ≥ 2024-01-01. Also report 1–4 Sep 2026 (his examples).
Checks: (a) replicate his 1–4 Sep 2026 trade list (compare with video narration), (b) random-entry control with same SL/TP
geometry & session, (c) win-rate vs break-even 33.3%+costs.
Verdict: PASS only if HOLDOUT net expectancy > +0.05R with ≥300 trades AND beats random 95th pct; otherwise FAIL.

ADDENDUM (04:40, before seeing 1m results): 50.7% of trades touch SL and TP inside the same 15m exit candle (stops ~0.26%).
15m data cannot tell which came first → resolve EVERY trade's path with Binance BTCUSDT 1-minute data (data.binance.vision).
Inside a 1m candle that touches both: SL first (conservative) — reported with count. This 1m-resolved result REPLACES the 15m result.
