# Audit: Anant Ladha "Bumper profit strategy – Reversal 5 EMA" (10:54, 1.78 lakh views)

**Faisla: ❌ FAIL.** 6.75 saal ke asli BTC aur ETH data pe (fees ke saath) yeh strategy **har version mein nuqsan** deti hai. Fees ke baghair bhi munafa nahi.

## 1. Video mein kya kaha gaya (awaaz + screen)
- **Daawe:**
  - "Aisi magical strategy jis se market ka reversal **15 minute ke andar** pata chal jayega"
  - "Stop loss **bahut chhota**, risk-reward **1:4 aaram se**"
  - "Bumper profit", "Nifty, Bitcoin, Ethereum, kahin bhi lagao, amazing kaam karti hai"
  - "Lambe arse tak kaam kiya, properly testing karke share kar raha hoon"
- **Promotion:** neeche ek trading platform ka link, aur **"100x leverage"** ki tareef. Saath mein "community / form bharo" wala funnel.
- **Disclaimer** neeche patti mein: "Only for information and education purpose".

## 2. Strategy ke rules (jo dikhaye gaye)
| Cheez | Rule |
|---|---|
| Chart | 15 minute (Bitcoin, Nifty bhi dikhaya) |
| Indicators | 5 EMA + 20 EMA |
| Trigger candle | Jo candle **5 EMA ko bilkul na chhooye** (long: poori 5 EMA ke neeche; short: poori upar). Agli candle bhi na chhooye to woh nayi trigger |
| Entry | Trigger candle ka **high toote** (long) / **low toote** (short) |
| Stop loss | Trigger candle ka doosra kinara (isi liye "chhota SL") |
| Exit | Trail karte raho, jab tak candle **20 EMA cross** na kare |

Video mein sirf **2–3 chune hue examples** dikhaye gaye (jahan kaam kiya). Na koi poori list, na win/loss ka hisaab, na fees.

## 3. Hamara test
- **Data:** Binance BTCUSDT aur ETHUSDT futures, 15 min, **Jan 2020 se Sep 2026** (6.75 saal, har coin 2.36 lakh candles)
- **Kharcha:** har taraf 0.05% taker fee + 0.02% slippage (asal trading jaisa)
- **Har trade:** account ka 1% risk
- **Ihtiyat:** jahan rule mein do matlab ho sakte thay, **dono test kiye**:
  - Entry: (a) high chhoote hi, (b) candle high ke upar close ho
  - Exit: (a) 20 EMA cross, (b) jaisa daawa tha, fixed 1:4 target

## 4. Nateeja (fees ke saath)
| Coin | Entry | Exit | Trades | Jeet | Haar | Avg per trade | Profit Factor |
|---|---|---|---|---|---|---|---|
| BTC | high chhoote | 20 EMA | 23,959 | 4,149 | 19,810 | **−0.81R** | 0.22 |
| BTC | high chhoote | 1:4 | 9,061 | 1,708 | 7,353 | **−0.62R** | 0.51 |
| BTC | close upar | 20 EMA | 13,230 | 2,009 | 11,221 | **−0.53R** | 0.25 |
| BTC | close upar | 1:4 | 4,730 | 967 | 3,763 | **−0.36R** | 0.67 |
| ETH | high chhoote | 20 EMA | 23,564 | 5,153 | 18,411 | **−0.59R** | 0.30 |
| ETH | high chhoote | 1:4 | 7,742 | 1,481 | 6,261 | **−0.44R** | 0.61 |
| ETH | close upar | 20 EMA | 13,061 | 2,474 | 10,587 | **−0.38R** | 0.32 |
| ETH | close upar | 1:4 | 5,373 | 1,117 | 4,256 | **−0.25R** | 0.75 |

- **Har saal (2020 se 2026) har version nuqsan mein.** Ek bhi saal munafe ka nahi.
- 1% risk per trade pe **har version ne account khatam kar diya.**
- **Fees zero bhi kar dein** (namumkin), tab bhi average **−0.04R se −0.10R**: yani strategy mein asal "edge" hai hi nahi.

## 5. Kyun fail hoti hai
1. **"Chhota stop loss" hi sab se bara masla hai.** BTC pe aam stop sirf **0.27–0.47%** hai. Itne chhote stop pe fees aur slippage (aana jaana ~0.14%) **har trade ka 30–50% risk** kha jate hain.
2. **Bahut zyada trades:** roz 2–10 trades. Har trade pe fees.
3. **1:4 milta nahi:** 1:4 target pe sirf ~**5 mein se 1** trade jeeti. Itni jeet barabar hone ke liye bhi mushkil se kaafi hai, fees ke baad nuqsan.
4. **20 EMA trailing:** chhote stop ke saath zyada tar trades jaldi stop ho jati hain. Bari jeet kam aur der se aati hai.
5. **"15 minute mein reversal":** 15 min chart pe 5 EMA se door candle **reversal ki nishani nahi**. Aksar trend chalta rehta hai aur stop lagta hai.
6. **100x leverage ki tareef khatarnak hai:** 0.3% stop pe 100x leverage ka matlab ek stop = **account ka ~30%**. Do teen stop aur account khatam.

## 6. Video ki ghaltiyan (audit)
- ❌ Sirf kaam karne wale 2–3 examples (cherry-picking), haarne wali trades nahi dikhayi
- ❌ Koi win rate, trade count ya fees ka hisaab nahi
- ❌ "1:4 aaram se" aur "bumper profit" jaise daawe, bina data ke
- ❌ 100x leverage platform ka link: beginners ke liye sab se khatarnak cheez
- ✅ Rules saaf aur seedhe thay, is liye test karna aasaan tha

**Khulasa:** rules aasaan hain aur chart pe khoobsurat lagti hai, lekin 6.75 saal ke asli data pe **fees ke baad har tareeqe se nuqsan**. **VERDICT: FAIL ❌**

*Files: this folder (backtest.py, summary.csv, har test ki trades CSV).*
*Note: video ke 2:30–4:45 wale hisse ki awaaz saaf transcribe nahi hui. Rules screen ke charts aur baaqi awaaz se liye gaye, aur shak wali jagah dono tareeqe test kiye.*
