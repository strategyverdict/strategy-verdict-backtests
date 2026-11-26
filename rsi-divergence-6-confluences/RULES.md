# The Moving Average — "RSI Divergence Trading Strategy" (youtu.be/K7vFNn7fZ7Y, 672K views, 1.14M subs, 2021-04-27, 12:58)
Transcript: own transcription of the video (not included) Rules written BEFORE results (14 Nov 2026). Follow-up long video to Sabaq Ch8 (naked divergence).

## His setup (timestamps)
- 1:09–1:35 three SMOOTHED MAs 21 / 50 / 200. 1:41–2:37 RSI 14 close, mid line 50: above 50 = up, below 50 = down.
- 2:41 15-minute chart (1m works but noisier, 10:31).
- 3:11 bearish divergence = price higher high + RSI lower high (mirror for bullish). 3:36 "most people get in far too early".
- 7:34–8:48 wait for confluences: (1) HH on price (2) LH on RSI = divergence (3) break of market structure (fall below last higher low)
  (4) break below MAs + retest of a moving average (5) RSI below 50.
- 8:51–9:29 (6) THREE LINE STRIKE: 3 candles one way then an engulfing candle the other way; "once this candle closes, you get in".
- 6:15 stops sit above the high (HH) → SL = above the divergence swing high. 9:52 target the 200 MA.
- 11:37 "make one fantastic trade at a higher lot size".

## Coded (bt.py) — bearish shown, bullish mirrored
- RSI pivots TradingView style (lbL 5, lbR 5, previous pivot 5–60 bars back); divergence known at pivot+5 bar close.
- Setup armed for W=96 bars (24h) after divergence; cancelled if price closes beyond the divergence extreme.
- BoS: close below the lowest low between the two RSI pivots. MA: close below SMMA21 and SMMA50, with a retest = some bar since the
  first close below SMMA21 had high >= SMMA21. RSI < 50. 3LS: c[t-3..t-1] all bullish and c[t] < o[t-3] (bearish candle engulfing the three).
- Entry: close of the bar where ALL required confluences are true. SL = divergence extreme (highest high from prev pivot to entry) + 0.1·ATR14.
  TP = SMMA200 at entry (must be ≥0.5R away, else skip); variants 1R/2R/3R. Max hold 500 bars.
- LADDER: L0 naked divergence (entry at confirmation) · L1 +RSI50 · L2 +BoS · L3 +MA break&retest · L4 +3LS (= his full 6 confluences).
- Markets: 19 Binance USDT perps 15m 2022–Oct 2026 + Gold (XAUUSD 5m→15m, 2019–2026, NY-tz fixed). Costs: crypto taker .05%+.02% slip,
  TP maker .02%, stop +.03%; gold spread from data + 0.01% slip.
- Extras: random-entry control (same SL/TP geometry), Monte Carlo (10k bootstrap of trade order at 1% risk → DD & ruin),
  heatmap (window W × target), yearly & per-market, 1h timeframe.
- Pass line: ≥ +0.10R/trade after costs, PF ≥ 1.2, majority of markets & years positive.

## RESULTS (15 Nov 2026) out/summary.csv, checks.json, heatmap.csv
- LADDER (TP=SMMA200): L0 naked div 24,707 tr −0.30R PF0.69 0/20 · L1 +RSI50 −0.17 · L2 +BoS −0.15 · L3 +MA retest −0.11 (5,494 tr) · L4 FULL 6 confluences 428 tr, 58.9% win, +0.031R, PF 1.07, 11/20 mkts, 7/8 yrs.
- L4 with fixed targets all negative: 1R −0.033, 2R −0.046, 3R −0.063. 1h: 118 tr +0.007.
- Bootstrap 95% CI −0.06..+0.13R (P>0 = 75%). Random-entry (same geometry, 200 reps) mean −0.055R → L4 beats 98.5% of random runs (some signal).
- Decay: before Jun-2024 +0.09R, after −0.03R. 2024 −0.16R.
- Monte Carlo 1% risk: median +11% over ~4.5y, 5th pct −19%, P(loss) 29%, median maxDD −17%, worst 5% −30%.
- Heatmap window×target: only SMMA200 target ≥0 (W24 +0.21R but 109 trades; W48 +0.06; W96 +0.03; W192 +0.02); 16/16 fixed-R cells negative.
- VERDICT: BORDERLINE — NOT PASS (below +0.10R/PF1.2, edge gone since mid-2024, fragile to target). Far better than naked divergence which is FAIL.
