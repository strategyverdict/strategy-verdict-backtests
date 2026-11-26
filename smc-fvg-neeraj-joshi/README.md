# Neeraj Joshi — SMC (4h BOS/CHoCH + 1h FVG) — backtest

Our video: https://youtu.be/ldZQiIAoAcQ

- Rules (written before running, with timestamps from the source video): `RULES.md`
- Results: `RESULTS.md`
- Code: `fetch.py` (Binance public data), `bt.py` (the test), `extra.py` (extra checks), `NeerajJoshi_SMC_FVG.pine` (same rules for TradingView)

**VERDICT: FAIL** (stated in `RESULTS.md`). BTCUSDT 1h, 2020-01 → 2026-10: 1,623 trades, 36.5% win,
−0.011R per trade before fees, **−0.144R per trade after real fees**, PF 0.81. ETH also loses; all 16 robustness variants lose after fees.
