#!/usr/bin/env python3
"""Extra checks for the subjective parts he mentions:
 A) only the FIRST trade of each day (no over-trading)
 B) only SWING levels (he calls them highest probability), first swing trade of the day
 C) partial booking: half at 1:2, rest trailed (stop to breakeven after 1:2, exit at 1:4 or day end)
"""
import backtest as B

bars = B.load()
lv = B.levels_for_days(bars, 5)
tr = B.run(bars, lv, 2.0, "break")

first = {}
for t in tr:
    first.setdefault(t["day"], t)
print("A) first trade per day   NET:", B.stats(list(first.values()), "r_net"))
print("                        GROSS:", B.stats(list(first.values()), "r_gross"))

swing_first = {}
for t in tr:
    if t["level"] == "swing":
        swing_first.setdefault(t["day"], t)
print("B) first SWING trade/day NET:", B.stats(list(swing_first.values()), "r_net"))
print("                        GROSS:", B.stats(list(swing_first.values()), "r_gross"))

# C) partial: run 1:4 engine, then re-evaluate each trade path with half off at 2R and BE stop on the rest
tr4 = B.run(bars, lv, 4.0, "break")
tr2 = {(t["entry_utc"], t["side"]): t for t in tr}
res = []
for t in tr4:
    k = (t["entry_utc"], t["side"])
    t2 = tr2.get(k)
    if not t2:
        continue
    if t2["why"] != "TP":                  # never reached 2R: same as the 1:2 trade
        g = t2["r_gross"]
        fee_r = t2["r_gross"] - t2["r_net"]
    else:                                  # half at +2R, other half: 4R if reached, else BE or day-end (>=0)
        rest = t["r_gross"] if t["why"] == "TP" else max(0.0, t["r_gross"])
        g = 0.5 * 2 + 0.5 * rest
        fee_r = t2["r_gross"] - t2["r_net"]
    res.append({"r_gross": g, "r_net": g - fee_r})
print("C) half at 1:2 + trail   NET:", B.stats(res, "r_net"))
print("                        GROSS:", B.stats(res, "r_gross"))
