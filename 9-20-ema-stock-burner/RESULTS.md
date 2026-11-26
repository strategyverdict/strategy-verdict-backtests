# Stock Burner 9-20 EMA — our backtest (2026-10-18)
Data: aeron7/nifty-banknifty-intraday-data (GitHub, 1-min) → 5-min. NIFTY 2008-01→2023-02 (274,760 bars), BANKNIFTY 2010-03→2023-02 (240,610 bars).
Rules: RULES.md (his own video Ma1HnAXxww4). Engine bt.py = same logic as StockBurner_9_20_EMA.pine. Default range 12 bars, width ≤2.5 ATR, entry within 12 bars of breakout, SL entry candle, TP 1:3, intraday square-off 15:15.
"Accuracy" = 1:3 target hit before stop.

| | trades | 1:3 hit ("accuracy") | any profit | gross avg R | net avg R (low cost 0.02%+0.5/1.5pt) | net (0.03%+1/3pt) |
|---|---|---|---|---|---|---|
| NIFTY | 5,022 | 23.4% | 29.7% | +0.076 | -0.305 | -0.54 |
| BANKNIFTY | 4,801 | 21.3% | 28.3% | +0.015 | -0.277 | -0.46 |
His claim: 65-70%. Year by year: NIFTY 19.1–29.0% (16 years, none near 60%), BANKNIFTY 16.2–25.5%.
Robustness: 27-variant grid (range 6/12/24, width 1.5/2.5/4 ATR, valid 6/12/24): 1:3 hit 17.6–31.7%, net positive in 0 of 46 valid variants.
Median stop: NIFTY 7.4 pts, BANKNIFTY 24 pts → costs eat it (tiny stops on 5-min candles). In options (his instrument) costs/spreads would be worse.
Independent of, and consistent with, realshyt's numbers (22.5% NIFTY, 20.1% BN).
Files: out/summary.json, out/trades_*.json, out/grid.json.

## TradingView proof (TradingView app, 2026-10-18)
NSE:NIFTY 5m, Jul 6 2026 – Oct 16 2026 (TV Basic history window), StockBurner_9_20_EMA.pine, qty 1, ZERO commission:
123 trades, profitable 26.02% (32/123), profit factor 1.199, +386.70 pts (+0.39%), max DD 621.50 pts.
Cost check: ~0.03% of 23,000 ≈ 7 pts + 1 pt slip ≈ 8 pts/trade × 123 ≈ 980 pts > +387 gross → negative after costs.
Screenshot: proof/tv_stockburner_full.png
