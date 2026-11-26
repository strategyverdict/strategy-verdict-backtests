# Neeraj Joshi — "Simple Scalping" 2-candle breakout (BTC 15m) — backtest

Our video: https://youtu.be/7HKk8L3YB_M

- Rules (with timestamps from the source video): `RULES.md`; choices fixed before running: `DECISIONS.md`
- Results: `RESULTS.md`, `results.json` (15m), `results_1m.json` (exits resolved on 1-minute data)
- Code: `fetch.py` / `fetch_m1.sh` (Binance public data), `bt.py`, `bt1m.py`, `NeerajJoshi_2Candle_Scalping.pine`

**VERDICT: FAIL** (stated in `RESULTS.md`). BTCUSDT 15m, 2020-01 → 2026-10: 14,053 trades, 33.4% win (break-even at 1:2 is 33.3%),
+0.002R per trade before fees, **−0.676R per trade after fees**. Every year 32.1–34.2% win; no better than random direction.
