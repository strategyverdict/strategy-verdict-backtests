# Neeraj Joshi — "How To Do Multiple Timeframe Analysis" (youtu.be/nO-bTE63QRc, 23 Nov 2026, 5.37M subs)
Transcript: own transcription of the video (not included) Rules written BEFORE results.

**VERDICT: FAIL**
Main rules, 22 markets: 10,674 trades, 35.5% win, +0.017R per trade before fees, **−0.089R per trade after fees**, PF 0.88; positive in 1 of 22 markets and 1 of 8 years. (Source: `bt.py` output, row `main`; 4h bias flipped −0.069R and no bias −0.072R, so the 4h trend adds nothing.)

## His steps (timestamps)
1. Daily: mark swing high/low [0:55–1:45]; mark PREVIOUS DAY high & low [1:52–2:12]. "most of the time price goes to PDH/PDL…
   sweeps this high, then chances price can go to low" [2:21–2:41].
2. 4h: market structure. Repeated bearish BOS and no CHoCH = downtrend → plan SHORT only [3:21–4:45, 7:18–8:05].
3. 1h: liquidity (equal lows/highs, PDH/PDL) [5:00–7:10].
4. Best trade: price goes UP to the liquidity level (PDH), sweeps it, comes back down → short [8:31–8:55].
5. 15m entry: FVG / CISD confirmation, entry on it, SL above the sweep high, target 1:2 [9:16–10:20, summary 10:25–11:36].

## Coded model (main)
- Bias: 4h fractal swings (2 bars each side). 4h CLOSE above last swing high = bullish BOS (+1); close below last swing low = bearish BOS (-1). Bias stays until opposite BOS (= CHoCH).
- SHORT (bias -1): on 15m during day D, a bar's high > PDH (sweep). Track sweep extreme. CISD = 15m close below the open of the
  run of consecutive up-close candles into the sweep high, and back below PDH. Entry = that close. SL = sweep extreme. TP = 2R.
- LONG (bias +1): mirror with PDL.
- One trade per side per day; setup must trigger same UTC day; trade max 3 days then closed at market.
- Min risk 0.05% of price.
- Markets: 20 crypto perps 15m + Gold, Nasdaq-100 (5m→15m, 24h). Costs: crypto 0.07% entry + 0.02% TP / 0.10% SL; gold/NAS spread + 0.01%.
