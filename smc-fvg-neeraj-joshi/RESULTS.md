# RESULTS — Neeraj Joshi SMC (4h BOS/CHoCH + 1h FVG) — 23 Oct 2026

Rules: RULES.md (locked before running). Engine: bt.py (pure python). Data: Binance USDT-M perp 1h/4h 2020-01-01 -> 2026-10-22,
real funding; ambiguous hours (fill hour, SL+TP same hour) resolved with Binance 1m candles (`--intrabar`).

## VERDICT: FAIL
Loses before fees (gross PF 0.98), loses more after real Binance fees (PF 0.81), loses in OOS, on ETH, in every grid
variant, and is no better than random entries in the same trend direction.

## BTCUSDT main (1m-resolved) — out/main_btc_1m.txt, trades out/main_btc_1m.csv
| fees | trades | win | avg R | PF | total R |
|---|---|---|---|---|---|
| gross (0) | 1,623 | 36.5% | -0.011 | 0.98 | -17.3 |
| REAL (maker 0.02 in/TP, taker 0.05+0.01 slip SL, funding) | 1,623 | 36.5% | -0.144 | 0.81 | -234.2 |
| all taker 0.05 | 1,623 | 36.5% | -0.220 | 0.72 | -356.4 |
| stress 0.07 | 1,623 | 36.5% | -0.283 | 0.66 | -459.8 |
- OOS 2024-10 ->: 561 trades, PF 0.75, -0.191R. Bootstrap 95% LB -0.223R. Break-even fee: negative (no fee level makes it profitable).
- Median stop 0.69%, median RR 1.79, ~20 trades/month. Real fee cost 0.134R/trade. 1% risk compounded: -92%.
- Years: only 2021 positive (PF 1.17). 2022 PF 0.65, 2023 0.49, 2025 0.63.
- Long PF 0.86, short PF 0.75.
- Conservative (no 1m, stop-first on fill bar): gross PF 0.95, real PF 0.78. Optimistic upper bound (TP on fill bar): gross PF 1.09, real PF 0.90 -> still loses.
- Random-entry control (200 runs, same 4h trend filter, same stop/RR pairs, maker entry): median -0.158R; strategy (-0.168R conservative) at 38th percentile -> FVG entry adds nothing.

## Robustness grid (conservative engine, REAL fees) — out/grid.txt
All 16 variants lose after fees: PF 0.52 (no stop buffer) ... 0.85 (wider buffer 0.5 ATR). Gross PF 0.89-1.02 (best: 50% entry +0.018R gross, -0.185R real).
Pivot 2/5, big-candle 0/1.5 ATR, target pivot/1:2/1:3, expiry 24/168, no trend filter: all real PF 0.68-0.84.

## ETHUSDT (his structure chart) — 1m-resolved
1,748 trades, gross PF 0.96 (-0.024R), REAL PF 0.83 (-0.124R), OOS PF 0.74; random control 52nd percentile.

## His own examples (IST, BTC 1h)
- E1 SHORT 8 Oct 2025 (the live trade he could "not verify"): FVG 122,819-123,300 (c1 7 Oct 18:30). Entry 122,819 filled 8 Oct 13:30
  (bar high 122,820) while he was recording. Stop ~123,500 (his 681 = 0.55%). 8 Oct 22:30 bar high 124,170.6 -> STOP HIT, LOSS -1R.
  Target 120,5xx never reached before the stop.
- E2 BUY 4 Oct 2025: our engine takes the same FVG (entry 122,238.5 on 3 Oct 22:30) -> TP 123,900 hit, +1.06R real. (His target was higher, RR 2.2.)
- E3 BUY 29 Sep-1 Oct 2025: our engine long 30 Sep 14:30 IST -> TP 1 Oct, +2.10R. His winning examples are real, but they are picked from
  a 3-week strong uptrend; across 6.8 years the same rules lose.

## TradingView proof (23 Oct 2026, desktop app, free plan) — NeerajJoshi_SMC_FVG.pine
BINANCE:BTCUSDT.P 1h, $1,000, 1% risk, margin 10x. Free plan 1h history = 1 Jan 2026 -> 23 Oct 2026 only ("Entire history" is Premium, not bought).
| commission/side | result | trades | win | PF | max DD |
|---|---|---|---|---|---|
| 0 | +35.37% | 212 | 40.09% | 1.247 | 12.33% |
| 0.03 (~real Binance maker/taker mix) | +0.26% | 212 | 40.09% | 1.002 | 15.14% |
| 0.05 (taker) | -17.96% | 212 | 40.09% | 0.875 | 20.76% |
Python same window: 214 trades, gross PF 1.21, taker PF 0.84, real PF 0.96, break-even fee 0.027%/side -> TV matches.
2026 is one of its better years (after real fees only 2021 is positive; 2024 and 2026 near zero); on 2020->2026 gross is ~zero (PF 0.98). Screenshots are shown in the video.
