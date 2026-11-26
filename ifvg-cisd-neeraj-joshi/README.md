# Neeraj Joshi & Team — IFVG + CISD (BTC 15m) — backtest

Our video: https://youtu.be/h_P38LIauhg

- Rules (written before running): `DECISIONS.md`
- Results: `RESULTS.md`
- Code: `ifvg.py` (the strategy), `run.py` (runs all instruments), `htf.py` (higher-timeframe variant), `frozen.json` (locked settings),
  `IFVG_CISD_strategy.pine` (same rules for TradingView)

Note: `ifvg.py` uses our shared research helpers for data loading and FVG / sweep detection (`engine`, `cross`, `fvg`, `sweep`).
Those helpers are not part of this repository, so this folder documents the exact rules and logic but does not run on its own.

**VERDICT: FAIL** — the pre-set rule in `RESULTS.md` labels it **"DEAD"**. With the video's exact rules (BTC 15m, IFVG → CISD close →
retest within 7 bars → 2R) it lost on all 12 instruments: BTC 2,516 trades, **−0.232R per trade after costs** (−0.051R before);
all 12 pooled: 32,766 trades, −0.152R per trade.
