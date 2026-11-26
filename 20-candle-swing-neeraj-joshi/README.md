# Neeraj Joshi — "20 Candle" swing strategy (BTC 4h) — backtest

Our video: https://youtu.be/TOG7toBJUWs

- Rules and pass rule (written before running, with timestamps from the source video): `RULES.md`
- Code: `fetch.py` / `fetch_alt.py` (Binance and Bitstamp public data), `bt.py` (the test), `prereg.py`, `extra_tests.py`,
  `control.py` (random-entry control), `trades_per_month.py`, `bh.py`, `Neeraj_20Candle_Strategy.pine`
- Random-entry control output: `out/random_control.json`

**Result (main exit, Binance BTCUSDT perp 4h, real fees + slippage + funding, from `bt.py` output):**
346 trades (Feb 2020 → Oct 2026), 38.2% win, +0.223R per trade before costs, **+0.175R per trade after costs**, PF 1.45;
out-of-sample (2024 →) 152 trades, PF 1.24; positive in 6 of 7 years.

Verdict: see the video (these files do not state a final label; the pass rule in `RULES.md` also needs the robustness checks).
