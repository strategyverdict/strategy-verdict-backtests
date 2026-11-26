# Anant Ladha — "Simplest Trading Strategy" (range + swing reversal, BTC 15m) — backtest

Our video: https://youtu.be/2liMPxLtLbc

- Rules and pass rule (written before running): `RULES.md`
- Code: `fetch_bitstamp.py` (Bitstamp public data), `backtest.py` (the test), `test_backtest.py`, `extra_checks.py`,
  `fee_sensitivity.py`, `monte_carlo.py`, `claims.py`, `best_case.py`, `AnantLadha_Range_Swing.pine`

**VERDICT: FAIL** (pass rule in `RULES.md`: PF > 1.2, ≥ 4 of 6 years positive, out-of-sample positive).
Main variant (N=5, 1:2, stop-order entry), from `backtest.py` output: 6,878 trades (Jan 2020 → Oct 2026), 38.1% win,
+0.020R per trade before fees, **−0.337R per trade after fees**, PF 0.59; positive in 0 of 7 years; out-of-sample (2024 →) −0.413R.
