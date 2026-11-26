# 5 EMA "Game Changer" setup — Subasish Pani (Power of Stocks) on Pushkar Raj Thakur
Source: https://youtu.be/uu3zGIXaG8g (15.5M subs, 4.66M views, 2022-09-23). Transcript: own transcription of the video (not included)
Rules written from transcript BEFORE looking at results.

**VERDICT: FAIL**
Main rules, 4 markets: 57,603 trades, 24.8% win (claim 60–70%), −0.034R per trade before fees, **−0.581R per trade after fees**, PF 0.52; positive in 0 of 4 markets and 0 of 8 years. All 13 variants negative after fees. (Source: `bt.py` output, row `main`.)

## SELL — 5 minute chart, EMA(5) of close  [02:34–05:08, 06:00–08:10]
- Alert candle: closes ABOVE EMA5 and its LOW does not touch EMA5 (low > EMA). Colour irrelevant. [03:40–04:17]
- If the next candle is also above and not touching, it becomes the new alert candle. [04:23–04:37, 07:03]
- Entry: the moment price breaks the alert candle's low -> short at that low. [04:37, 07:14]
- SL: alert candle high (or swing high). [04:42, 07:47]
- Tiny SL: "if 10 rupee SL, take nearest 30-40 rupee SL minimum" -> min risk 0.08% of price (≈30-35 pts BankNifty 41k). [07:50–07:58]
- Target: minimum 1:3. [04:47, 08:00]
- Max 3 SL per day, then stop. [11:53–12:03]
## BUY — 15 minute chart, mirror [12:26–14:18]
- Alert: closes BELOW EMA5, HIGH does not touch EMA5. Entry on break of alert high. SL alert low. Target 1:3.
## Claims
- "accuracy 60–70% … even 50–55% is very good because RR 1:3" [08:19]; "90% or more you never miss the trend reversal" [05:00]; "profits huge".

## Test
- Taught on Bank Nifty. Old 5m Bank Nifty not available -> Nasdaq-100 cash session (09:30–16:00 NY, intraday, flat at close) as index proxy + Gold, BTC, ETH. 2019–2026.
- Costs: index/gold = recorded spread + 0.01%; crypto = 0.07% entry + 0.02% TP (limit) / 0.10% stop.
- One open trade per side (sell book and buy book independent, as he says both can run).
- Alert valid only while it is the latest candle (entry must happen on the next candle; if next candle is a new alert it replaces it).
