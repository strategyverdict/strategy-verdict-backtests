# Tanisha Garg — "The Best 5-Minute Scalping Strategy (Simple & Profitable)" youtu.be/KjPH6Fv1T6M (212K subs, 14 Nov 2026, 315K views, 22:11)
Transcript: own transcription of the video (not included) (English translation, chunked). Rules written before results (22 Nov 2026).

## Her rules (timestamps)
- 5:47 only 20 EMA, no other indicator. 6:02 5-minute chart. 6:16 taught on Indian market (Nifty 50).
- BUY (7:05–8:47, 12:28–12:34):
  Step 1: green candle that closes ABOVE the 20 EMA "from below" (crosses up).
  Step 2: one of the NEXT 2 candles is RED and does NOT close below the EMA (13:31).
  Step 3: when any candle breaks that red candle's HIGH → enter immediately (not on close) (8:16–8:36, 15:00).
  SL: "if any candle closes below the moving average" (8:43). If that happens before entry → setup void (18:39–18:51).
  Target: "1 to 3 easily" (8:55); risk measured entry → EMA (17:01–17:50).
- SELL: exact opposite (18:05–21:40).

## Coded (bt.py)
- Step 1 cross: open < EMA (or prev close < prev EMA) and close > EMA, green. Step 2: red candle within next 2 bars with close ≥ EMA.
  Entry: buy-stop at red high, valid until any close < EMA (void) or 20 bars. Fill at max(open, high-level).
- R = entry − EMA(entry bar). MAIN exit: TP at 3R, or exit at CLOSE of first candle that closes below EMA (her SL). Variants:
  hard stop at EMA level at entry (intrabar), TP 1R / 2R, no TP (ride until close below EMA), sessions only, 15-minute tf.
- Markets (Nifty 5m not downloadable — Yahoo blocked): Nasdaq 100 5m (2019–26, cash session 09:30–16:00 NY, flat at close),
  Gold 5m (2019–26), BTC & ETH 5m (2020–26). Costs: crypto taker .05%+slip .02% per side (+.03% on stop); NAS/Gold data spread + slip.
- Checks: random entries same geometry, bootstrap CI, Monte Carlo, heatmap (TP × stop type), per-year/market.
- Pass line: ≥ +0.10R after costs, PF ≥ 1.2, majority markets & years positive.

## RESULTS (22 Nov 2026) out/summary.csv, checks.json
- MAIN (TP 3R, exit on close beyond EMA): 62,207 trades, 28% win, GROSS 0.000R (CI −0.015..+0.015), NET −0.867R, PF 0.41, 0/4 mkts, 0/8 yrs.
  NAS (index, closest to Nifty, cash session): 3,819 tr, 33% win, gross +0.005R (CI −0.05..+0.06), net −0.097R, PF 0.87, 0/8 yrs.
  Gold −0.215R, ETH −1.0R, BTC −1.31R. Median stop only 0.13% of price → fees ≈0.54R per trade.
- All variants: TP1 −0.79, TP2 −0.83, ride −0.98, hard stop TP1/2/3 −0.83..−0.84, 15m −0.47 (NAS 15m −0.016, PF 0.98). Gross ≈0 everywhere.
- Random direction on same trades: 200 runs mean −0.001R; strategy beats 53.5% (coin flip).
- NAS fee sensitivity: 0 fee +0.005R; 0.01% → −0.097; 0.02% → −0.199 (Nifty futures realistic ≈0.02–0.03% round trip).
- MC 1% risk: NAS median −98.7%, P(loss) 100%.
- Nifty 5m data could not be downloaded (Yahoo blocked); Nasdaq 100 used as index proxy.
- VERDICT: FAIL (zero edge before fees; tiny stop makes costs dominate).
