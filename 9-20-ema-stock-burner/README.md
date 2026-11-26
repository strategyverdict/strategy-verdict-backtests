# Stock Burner — 9-20 EMA strategy (NIFTY / BANKNIFTY 5m) — backtest

Our video: https://youtu.be/HUwmPqyBRys

- Rules (from his own video): `RULES.md`
- Results: `RESULTS.md`, summary numbers in `out/summary.json` (trade lists are not included because of size)
- Code: `bt.py` (the test), `grid.py` (27-variant robustness grid), `StockBurner_9_20_EMA.pine` (same rules for TradingView)

**Result (from `RESULTS.md`):** NIFTY 5,022 trades and BANKNIFTY 4,801 trades (2008/2010 → 2023). Target 1:3 hit 23.4% / 21.3%
of the time (his claim: 65–70%). Before costs +0.076R / +0.015R per trade, **after low costs −0.305R / −0.277R**. Net positive in 0 of 46 valid variants.

Verdict: see the video (`RESULTS.md` gives the numbers but no final label).
