# IFVG + CISD (Neeraj Joshi & Team video) — backtest verdict

**DEAD.** With the video's exact rules (BTC 15m, IFVG → CISD close → retest within 7 bars → SL beyond the swing → 2R), the strategy lost on all 12 instruments, BTC included: −0.23R per trade over 2,516 BTC trades, t −8.3. Before costs it was already about zero or negative (BTC gross −0.05R). It also did worse than random entries on most markets.

Implementation checked visually against the video before any statistics were run (`verify/verify.html`). Rules are in `DECISIONS.md`, written before running.

```
=== (1) DEFAULT rules exactly as in the video (M15, displacement 1.5x, retest <= 7 bars, 2R, no filters) ===
instr   from           n  n/yr  win%  gross R   net R      t      95% CI net R   1st/2nd half   +yrs  rand R beat
XAUUSD  2019-12-22  2410   354    31   -0.106  -0.203  -7.48 [-0.256,-0.150] -0.220/-0.187  0/8    -0.097 0/100
XAGUSD  2019-12-22  2295   337    35   +0.004  -0.233  -8.04 [-0.290,-0.177] -0.183/-0.282  0/8    -0.249 71/100  (commission unknown -> 0)
EURUSD  2008-05-05  7329   397    33   -0.050  -0.123  -7.76 [-0.153,-0.093] -0.123/-0.122  0/19   -0.084 0/100  (commission unknown -> 0)
GBPUSD  2008-09-04  6918   382    34   -0.037  -0.126  -7.74 [-0.157,-0.094] -0.081/-0.171  3/19   -0.099 5/100  (commission unknown -> 0)
USDJPY  2008-09-04  2602   144    33   -0.041  -0.217  -6.56 [-0.286,-0.155] -0.233/-0.202  1/18   -0.157 6/100  (commission unknown -> 0)
US30    2022-10-20  1291   324    32   -0.109  -0.157  -4.23 [-0.230,-0.084] -0.120/-0.194  0/5    -0.050 0/100  (commission unknown -> 0)
NDX100  2022-10-20  1332   334    32   -0.086  -0.131  -3.55 [-0.202,-0.060] -0.162/-0.100  1/5    -0.044 2/100  (commission unknown -> 0)
SPX500  2022-10-20  1297   325    33   -0.043  -0.111  -2.91 [-0.187,-0.036] -0.099/-0.122  0/5    -0.072 23/100  (commission unknown -> 0)
GER30   2022-06-22   988   229    34   -0.011  -0.089  -1.89 [-0.181,+0.004] -0.167/-0.011  1/5    -0.065 28/100  (commission unknown -> 0)
BTCUSD  2017-06-12  2516   269    33   -0.051  -0.232  -8.30 [-0.285,-0.177] -0.208/-0.255  1/10   -0.179 5/100
ETHUSD  2017-10-17  2469   274    36   +0.014  -0.056  -1.86 [-0.115,+0.003] -0.056/-0.056  2/10   -0.050 46/100  (commission unknown -> 0)
USOUSD  2022-10-19  1319   330    32   -0.085  -0.208  -5.43 [-0.283,-0.133] -0.192/-0.224  0/5    -0.127 3/100  (commission unknown -> 0)
POOLED ALL 12: n=32766 mean -0.152R t -19.52 CI [-0.167,-0.136]
POOLED EX-BTC 11: n=30250 mean -0.145R t -17.93 CI [-0.160,-0.129]
Non-BTC positive: 0/11 -> VERDICT (default): DEAD

=== (2) Robustness grid on BTC 2017-06..2021-12 (96 configs), best frozen ===
configs positive in BTC 2017-21: 3/93 (n>=100); t>=2: 0
  {'tf': 'M15', 'disp': 1.5, 'retest': 7, 'trend': 'none', 'bpr': True, 'sweep': True, 'R': 2.0} n=175 win=41% gross +0.237 net +0.049 t +0.43
  {'tf': 'M15', 'disp': 1.0, 'retest': 7, 'trend': 'none', 'bpr': True, 'sweep': True, 'R': 2.0} n=191 win=40% gross +0.200 net +0.014 t +0.13
  {'tf': 'M15', 'disp': 1.5, 'retest': 7, 'trend': 'none', 'bpr': True, 'sweep': False, 'R': 2.0} n=238 win=40% gross +0.210 net +0.001 t +0.01
  {'tf': 'M15', 'disp': 2.0, 'retest': 7, 'trend': 'none', 'bpr': True, 'sweep': True, 'R': 2.0} n=145 win=40% gross +0.178 net -0.014 t -0.11
  {'tf': 'M15', 'disp': 1.5, 'retest': 20, 'trend': 'none', 'bpr': True, 'sweep': True, 'R': 2.0} n=196 win=39% gross +0.158 net -0.019 t -0.18
  {'tf': 'M15', 'disp': 1.0, 'retest': 20, 'trend': 'none', 'bpr': True, 'sweep': True, 'R': 2.0} n=214 win=38% gross +0.151 net -0.027 t -0.25
  {'tf': 'M15', 'disp': 2.0, 'retest': 20, 'trend': 'h4ema', 'bpr': True, 'sweep': False, 'R': 2.0} n=124 win=37% gross +0.126 net -0.048 t -0.39
  {'tf': 'M15', 'disp': 2.0, 'retest': 7, 'trend': 'none', 'bpr': True, 'sweep': False, 'R': 2.0} n=189 win=39% gross +0.158 net -0.049 t -0.47
FROZEN: {'tf': 'M15', 'disp': 1.5, 'retest': 7, 'trend': 'none', 'bpr': True, 'sweep': True, 'R': 2.0}
  XAUUSD  n=  822 win= 32% gross -0.085 net -0.172 t -3.76 CI [-0.264,-0.079]
  XAGUSD  n=  803 win= 33% gross -0.064 net -0.265 t -5.68 CI [-0.354,-0.173]
  EURUSD  n= 2648 win= 36% gross +0.017 net -0.045 t -1.71 CI [-0.096,+0.008]
  GBPUSD  n= 2438 win= 37% gross +0.031 net -0.047 t -1.72 CI [-0.101,+0.006]
  USDJPY  n=  907 win= 38% gross +0.081 net -0.062 t -1.34 CI [-0.153,+0.033]
  US30    n=  456 win= 36% gross -0.017 net -0.063 t -1.00 CI [-0.184,+0.063]
  NDX100  n=  482 win= 33% gross -0.079 net -0.124 t -2.03 CI [-0.243,-0.004]
  SPX500  n=  438 win= 35% gross +0.018 net -0.044 t -0.67 CI [-0.182,+0.087]
  GER30   n=  339 win= 36% gross +0.008 net -0.068 t -0.86 CI [-0.220,+0.087]
  BTCUSD  n=  634 win= 35% gross -0.009 net -0.154 t -2.83 CI [-0.261,-0.045]  (BTC 2022-26 out-of-sample)
  ETHUSD  n=  853 win= 38% gross +0.063 net -0.005 t -0.10 CI [-0.100,+0.087]
  USOUSD  n=  468 win= 36% gross +0.029 net -0.083 t -1.29 CI [-0.207,+0.047]
POOLED EX-BTC (frozen): n=10654 mean -0.077R CI [-0.102,-0.051]; positive 0/11 -> VERDICT: DEAD

```

## Reading it
- **Default (exact video rules):** win rate 31–36% against the 33.3% that a 2R target needs to break even before costs. The gross result is between −0.11 and +0.01R, and the net between −0.06 and −0.23R. 0 of 11 non-BTC instruments are positive, and almost no year is profitable (0/8 on gold, 0/19 on EURUSD).
- **Random entries** with the same stop size, 2R and hold do about as well or better: the strategy beats them in 0–71 of 100 runs, and in fewer than 10 on most markets.
- **Robustness grid (96 configs on BTC 2017–21):** only 3 configs were positive, and none was significant. The best adds both of the video's "extra strength" filters (BPR + liquidity sweep): gross +0.24R in-sample. **Out of sample** it went to gross −0.01R / net −0.15R on BTC 2022–26, and it was net negative on all 11 other markets.
- The video shows only winning examples picked with TradingView bar replay, and it is sponsored by Delta Exchange.

## ADDED: higher-timeframe angle (H1/H4, 12 configs) — also DEAD
```
BTC 2017-06..2021-12, IFVG+CISD on higher timeframes:
  H1 1.5R sess=lonny n= 131 win= 51% gross +0.331 net +0.166 t +1.27
  H1 2.0R sess=lonny n= 125 win= 44% gross +0.334 net +0.151 t +1.03
  H4 2.0R sess=lonny n=  27 win= 44% gross +0.297 net +0.115 t +0.35
  H1 3.0R sess=lonny n= 117 win= 31% gross +0.224 net +0.025 t +0.14
  H4 1.5R sess=lonny n=  26 win= 50% gross +0.197 net +0.030 t +0.10
  H4 3.0R sess=all   n=  48 win= 33% gross +0.203 net -0.019 t -0.07
  H4 3.0R sess=lonny n=  26 win= 31% gross +0.151 net -0.066 t -0.17
  H1 3.0R sess=all   n= 173 win= 29% gross +0.130 net -0.051 t -0.36
  H1 2.0R sess=all   n= 193 win= 37% gross +0.101 net -0.065 t -0.59
  H1 1.5R sess=all   n= 205 win= 41% gross +0.047 net -0.103 t -1.07
  H4 1.5R sess=all   n=  50 win= 38% gross -0.112 net -0.276 t -1.51
  H4 2.0R sess=all   n=  49 win= 31% gross -0.158 net -0.358 t -1.73
FROZEN: H1 1.5R sess=lonny
  XAUUSD  n= 472 win= 40% gross -0.005 net -0.098 t -1.78 CI [-0.204,+0.013]
  XAGUSD  n= 418 win= 45% gross +0.103 net -0.030 t -0.49 CI [-0.150,+0.092]
  EURUSD  n=1195 win= 41% gross +0.011 net -0.032 t -0.91 CI [-0.102,+0.038]
  GBPUSD  n=1104 win= 40% gross -0.000 net -0.056 t -1.53 CI [-0.126,+0.019]
  USDJPY  n= 419 win= 40% gross -0.016 net -0.151 t -2.54 CI [-0.267,-0.034]
  US30    n= 292 win= 39% gross -0.003 net -0.038 t -0.53 CI [-0.176,+0.101]
  NDX100  n= 290 win= 39% gross -0.032 net -0.060 t -0.84 CI [-0.204,+0.084]
  SPX500  n= 273 win= 37% gross -0.093 net -0.141 t -1.94 CI [-0.280,+0.003]
  GER30   n= 216 win= 43% gross +0.060 net +0.006 t +0.07 CI [-0.165,+0.180]
  BTCUSD  n= 335 win= 41% gross +0.025 net -0.098 t -1.41 CI [-0.233,+0.040]  (BTC 2022-26)
  ETHUSD  n= 430 win= 43% gross +0.119 net +0.017 t +0.25 CI [-0.115,+0.143]
  USOUSD  n= 287 win= 37% gross -0.087 net -0.159 t -2.18 CI [-0.299,-0.012]
POOLED EX-BTC: n=5396 mean -0.060R CI [-0.093,-0.028]; positive 2/11 -> DEAD
```
Cost per trade fell to about 0.05–0.15R on H1, as expected, but the gross edge out of sample was also about zero, so it did not help.
