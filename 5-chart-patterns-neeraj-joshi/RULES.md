# Neeraj Joshi — "Master These 5 Chart Patterns for 2027!" youtu.be/3wa3PgeJtLM (5.36M subs, 17 Nov 2026, 24:02, 51K views)
Transcript: own transcription of the video (not included) (0–10:46) + slides (frames). Rules written before results (20 Nov 2026).

## His 5 patterns (slides + speech)
1. Rising wedge (bearish) / Falling wedge (bullish) — 0:16–4:36. Converging HH/HL with liquidity sweeps; trade the break of the
   lower (upper) line; SL just beyond last resistance (support); target = first R1–S1 height.
2. Bull / Bear flag — 5:05–8:50. Strong pole, small counter-channel; enter on breakout + a confirmation; SL beyond the flag low/high;
   target = pole length ("utna hi target").
3. Bullish / Bearish rectangle — 10:12–. Repeated equal resistance and support; trade the break in trend direction.
4. Double top / Double bottom — slide: "Two failed attempts... CONFIRM: Close below neckline + failed retest".
5. Head & Shoulders / Inverse — slide: "Neckline connects swing points... CONFIRM: Close below neckline + retest".

## Coded (bt.py)
- Swings = ATR zigzag (k=3·ATR14 main; 2 and 4 variants). Patterns from last 4–6 swings, flat = within 0.5·ATR.
- Entry: candle CLOSE beyond the level within 48 bars (main) / RETEST variant (touch level then close back beyond, 24 bars).
- SL = pattern extreme ± 0.2·ATR. Target = measured move (his rule); variants 1R / 2R.
- 19 crypto perps (2022–26) + Gold + Nasdaq (2019–26); 15m / 1h / 4h. Real fees (crypto taker/maker, gold/nas spread).
- Pass line: ≥ +0.10R after costs, PF ≥ 1.2, majority markets & years.

## RESULTS (20 Nov 2026)
- 1h main (close break, measured target): 7,448 trades, 57.9% win, gross +0.018R, NET −0.003R, PF 0.99, 11/21 mkts, 5/8 yrs. CI −0.023..+0.017.
- 15m: 29,393 tr, −0.047R, 0/21 mkts, 1/8 yrs. 4h: 1,807 tr, −0.009R.
- Per pattern (1h): wedge −0.006 (3,325), double −0.023 (1,599), H&S +0.021 (2,286, CI −0.017..+0.058), rectangle −0.002 (163), flag −0.137 (75).
- Retest variant 1h −0.027R; 4h retest +0.009R. 4h rectangle +0.11/+0.20R on only 35/20 trades (CI includes −0.14/−0.18) = noise.
- Random entries same geometry: −0.021R; main beats 97% (slightly better than random, still ~0).
- Monte Carlo 1% risk, 7,448 trades: median −39.5%, P(loss) 74%, median maxDD −67%.
- Heatmap zz×target: best zz2 + 2R target +0.047R PF1.08 17/21 — still below pass line; measured-move (his target) ≤0 everywhere.
- VERDICT: FAIL (≈ zero edge; no pattern passes; 15m clearly negative).
