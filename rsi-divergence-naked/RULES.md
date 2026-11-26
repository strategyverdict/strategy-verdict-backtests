# A video circulated on WhatsApp (3:02) — RSI "hidden bullish" divergence, XRPUSDT 1h Binance
Source: a short video circulated on WhatsApp (not included). Speaker calls it "hidden bullish" but describes REGULAR bullish divergence
("market neeche aayi, RSI upar khara hai" = price lower low, RSI higher low). Entry on candle close; "1 percent de ke bahar aa jana";
example "4 percent pump". No stop loss mentioned. He himself says (2:41, 2:57) "kabhi kaam karti hai, kabhi nahi".

## Test (14 Nov 2026) bt.py
- TradingView RSI-divergence pivot logic (RSI14 pivot low lbL5/lbR5, prev pivot 5–60 bars back), entry at confirm-bar close, long only.
- 19 Binance perps 1h 2020–Oct 2026 (XRP = his coin). Costs taker 0.05%+0.02% slip, TP maker 0.02%, stop taker+0.03% extra.
- MAIN (both div types, TP 1%, no stop, 10-day time exit): 10,709 trades, 92.6% win, gross −0.009%/trade, NET −0.105%, PF 0.89,
  worst trade −64.8%, 2/7 years up. XRP: 552 trades, net −0.22%, worst −64.8%.
- RANDOM entries same exit (TP 1%, no stop): 92.6% win, gross +0.069%, net −0.027% → the 92% win comes from "no stop + tiny target", NOT from the signal; signal is WORSE than random.
- With stops: SL1% 46% win −0.21%/trade 0/19 coins; SL2% −0.21%; swing-low SL −0.17%; TP2/SL2 −0.22%; TP4/swing −0.19%. All 0/19 coins, 0/7 yrs.
- Regular only: ≈0 (−0.008%), hidden only −0.15%. Fast pivot (lbR2) XRP only +0.068% PF1.09 but worst −27.7%, 3/7 yrs, all-coins −0.02% → noise.
- VERDICT: FAIL. High win rate is an illusion of no stop; a few large losses wipe hundreds of 1% wins.
