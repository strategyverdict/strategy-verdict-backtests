# P4 Provider — "Millionaires' Crypto Strategy: Intraday Trading Guide for Beginners"
Source: https://youtu.be/J4Tl2shzZzU (P4 Provider, 656K subs, uploaded 2025-03-08, 22:21). Thumbnail claim: "$2,000 Per Month".
Transcript: own transcription of the video (not included) (Whisper medium re-pass). Chart in video: SOLUSDT.P, 15m, Binance, bar chart, Volume + MA(14).
Rules written BEFORE any result was seen (12 Nov 2026).

## His 5 rules (on-screen list, 02:13–03:35)
1. Market direction: bullish or bearish; range = no trade (02:23–02:32).
2. POI (point of interest): area where market must come before you look for a trade (02:36–02:50).
3. Reason to take trade (02:52–03:02).
4. Calculate SL, TP and trade size before entry (03:05–03:22). Risk ~1% (15:46).
5. Manual close reason — none; don't break rules (03:22–03:35).
Only crypto, top coins, no meme coins (00:12–00:18). Timeframe 15m, no other TF needed (18:57).

## Exact mechanics (his words → our rule)
- Direction (04:42–05:41): after a high, a Change of Character (CHoCH) = break of the low that formed before the high; then a further break of a low = Break of Structure (BoS). "BoS hone ke baad hum trade dhoondna start karte hain" (05:32).
  → Swings = fractal pivots (MAIN: 3 bars each side, confirmed 3 bars later). A CLOSE beyond the latest confirmed swing low/high = break. First break against prior direction = CHoCH; second consecutive break same direction = BoS. Trade only after a BoS, in its direction.
- POI (05:41–06:09): POI1 = the level that was broken (BoS level). POI2 = the high that formed before the BoS (for sells; mirror for buys).
  → POI1 = broken swing level; POI2 = latest confirmed opposite swing before the break. Each new BoS moves POI1/POI2 (08:51, 14:01–14:17).
- Reason (07:41–10:57, 18:40–18:54): when price comes near POI1/POI2, find a counter bar (blue/up bar for sells) whose volume "touches the black line" (volume MA14), "thora upar theek hai, double nahi" (07:52–08:10). Then a red bar breaks that bar's low with volume ~30% lower (08:17–08:32); "clearly kam" (08:39–08:43). If a higher-volume bar breaks it → don't consider (10:14–10:17). If a new qualifying blue bar forms before the break, it becomes the reference (09:45–09:56). The breaking bar = trigger bar (10:35–10:57).
  → Armed when bar high ≥ POI1 − 0.25×ATR14 (sell) [price reached POI zone]; stays armed until next BoS/flip or close beyond POI2+0.25ATR (invalid).
  → Reference bar: up bar (sell) with MA14 ≤ vol < 2×MA14 while armed. Latest qualifying bar replaces earlier.
  → Trigger bar: next down bar CLOSING below ref low with vol ≤ 0.70×ref vol, within 10 bars of ref. A higher-vol (>0.70×) close-break cancels that ref.
- Entry (11:00–11:08, 15:11): stop order just below trigger bar low (sell) → sell-stop at trigger low, valid 3 bars, else cancel.
- SL (11:08–11:20, 12:14–12:58, 15:17–15:35, 19:10–19:31): above recent swing high + small gap for stop hunts → highest high from BoS bar to trigger bar + 0.1×ATR14.
- TP (11:20–11:32, 13:14–13:27, 15:58–16:07, 19:43–20:01): TP1 at 1:1, close 50–70% (MAIN 50%), move SL to entry; remainder TP2 at 1:2.
- One open trade per coin at a time.

## Test
- Markets (MAIN): 19 Binance USDT perps (all in data/futures/intraday/data except DOGE = meme): ADA ALGO ATOM AVAX BCH BNB BTC DOT ETC ETH FIL LINK LTC NEAR SOL TRX UNI XLM XRP. Jan 2022 – Oct 2026, 15m.
- Costs: entry stop = taker 0.05% + slip 0.02%; TP = maker 0.02%; SL = taker 0.05% + 0.02% + 0.03% stop extra. Report R before and after costs.
- Same-bar SL+TP ambiguity → SL first (conservative); also report TP-first.
- Pass line (same as all our audits): avg ≥ +0.10R after costs AND PF ≥ 1.2 AND positive in majority of markets and years.
- Variants (fairness): pivot 2/5; no volume-drop filter; vol ref no upper cap; proximity 0 / 0.5 ATR; CHoCH allowed (no BoS needed); TP all-at-1R / all-at-2R; SL buffer 0 / 0.3 ATR; 1h timeframe.

## RESULTS (12 Nov 2026) — bt.py / checks.py, out/summary.csv
- Code check: our structure matches his chart on SOL 15 Feb 2025 (BoS 09:45 UTC, POI1 195.13, POI2 196.65 vs his 196.69; vol 78.16K/MA 80.73K identical). His shown trade (evening) used only ~13% lower volume (not 30%) and SL above POI2 -> covered by variants vdrop_lower / sl_poi2 / his_example.
- MAIN 19 coins 2022-2026 15m: 12,741 trades, win 48.9%, gross -0.010R, NET -0.178R, PF 0.71, 0/19 coins, 0/5 years, 0/57 months positive. Median stop 1.06% -> fees ~0.17R/trade.
- SOL only: 648 trades, gross +0.025R, net -0.102R, PF 0.82, 0/5 yrs. After video (>=2025-03-08): 4,430 trades, net -0.177R.
- Random-entry control (same stops/TP plan): gross -0.001R, net -0.159R -> strategy no better than random.
- 17 variants: gross between -0.021 and +0.001R; net -0.096 (1h) to -0.189R. Best his_example/sl_poi2 ~-0.10R PF 0.82. None near pass line.
- VERDICT: FAIL. Exit types: 50.5% full SL, 24.7% TP1 then BE, 24.8% TP1+TP2.
