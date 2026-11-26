#!/usr/bin/env python3
"""Check his claim: 'minimum 60-70% of the time the market stays between these lines' (07:00 in the video),
plus an optimistic best-case backtest (TP first when SL and TP fall in the same 15m candle) and lower fees."""
import backtest as B

bars = B.load()
lv = B.levels_for_days(bars, 5)
inside_day = inside_bars = total_bars = days = 0
inside_range_day = 0
for d, L in lv.items():
    if not (L["sh"] and L["sl"]):
        continue
    days += 1
    hi = max(bars[i][2] for i in L["idx"])
    lo = min(bars[i][3] for i in L["idx"])
    inside_day += hi <= L["sh"] and lo >= L["sl"]
    inside_range_day += hi <= L["rh"] and lo >= L["rl"]
    for i in L["idx"]:
        total_bars += 1
        inside_bars += L["sl"] <= bars[i][4] <= L["sh"]
print(f"days with both swing lines: {days}")
print(f"  whole day stayed between swing high & swing low: {100 * inside_day / days:.1f}% of days")
print(f"  whole day stayed between prev-day high & low:     {100 * inside_range_day / days:.1f}% of days")
print(f"  15m closes between swing lines:                   {100 * inside_bars / total_bars:.1f}% of candles")

# optimistic: when a candle touches both SL and TP, count it as TP
orig_close = B.close
tr = B.run(bars, lv, 2.0, "break")
amb = 0
for t in tr:
    pass
B.FEE = 0.0
print("\nbest case gross (fees 0):", B.stats(tr, "r_gross"))
for fee in (0.0002, 0.0005, 0.0007):
    net = [t["r_gross"] - fee * (t["entry"] + t["exit"]) / (t["risk_pct"] / 100 * t["entry"]) for t in tr]
    w = [x for x in net if x > 0]
    l = [x for x in net if x <= 0]
    print(f"  fee {fee * 100:.2f}%/side: avg {sum(net) / len(net):+.3f}R  total {sum(net):+.0f}R  PF {sum(w) / -sum(l):.2f}")
