#!/usr/bin/env python3
"""Pre-registration numbers for the paper run + Binance vs Bitstamp trade reconciliation.
python3 prereg.py   (needs out/main_trades.csv and out/bitstamp_trades.csv from bt.py)"""
import csv
from collections import defaultdict
from datetime import datetime, timedelta

from bt import HERE


def trades(name):
    return list(csv.DictReader(open(HERE / "out" / f"{name}_trades.csv")))


def d(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


main = trades("main")
first, last = d(main[0]["entry_utc"]), d(main[-1]["exit_utc"])

# monthly net R by exit month, empty months count as 0R
months = defaultdict(float)
count = defaultdict(int)
for t in main:
    months[t["exit_utc"][:7]] += float(t["r_net"])
    count[t["entry_utc"][:7]] += 1
keys, m = [], first.replace(day=1)
while m <= last:
    keys.append(m.strftime("%Y-%m"))
    m = (m + timedelta(days=32)).replace(day=1)
mr = [months[k] for k in keys]
mc = [count[k] for k in keys]
print(f"months {len(keys)} | trades/month median {pct(mc, .5)} | negative months {100 * sum(x < 0 for x in mr) / len(mr):.0f}% "
      f"| 5th pct month {pct(mr, .05):+.2f}R | worst {min(mr):+.2f}R")

# longest losing streak
streak = best = 0
for t in main:
    streak = streak + 1 if float(t["r_net"]) <= 0 else 0
    best = max(best, streak)
print(f"longest losing streak {best} trades")

# rolling 30 / 90 day windows (daily step), trades counted by exit time
for days in (30, 90):
    w, day = [], first
    while day + timedelta(days=days) <= last:
        end = day + timedelta(days=days)
        w.append((sum(float(t["r_net"]) for t in main if day <= d(t["exit_utc"]) < end),
                  sum(1 for t in main if day <= d(t["entry_utc"]) < end)))
        day += timedelta(days=1)
    rs = [x for x, _ in w]
    print(f"{days}-day windows {len(w)} | median trades {pct([n for _, n in w], .5)} | negative {100 * sum(x < 0 for x in rs) / len(rs):.0f}% "
          f"| 5th pct {pct(rs, .05):+.2f}R | median {pct(rs, .5):+.2f}R | worst {min(rs):+.2f}R")

# reconciliation: same rules on Binance perp vs Bitstamp spot
bs = trades("bitstamp")
kb = {(t["entry_utc"], t["side"]): t for t in main}
ks = {(t["entry_utc"], t["side"]): t for t in bs}
both = sorted(set(kb) & set(ks))
print(f"\nRECON binance {len(main)} trades | bitstamp {len(bs)} trades | same entry candle+side {len(both)} "
      f"| only binance {len(set(kb) - set(ks))} | only bitstamp {len(set(ks) - set(kb))}")
same_exit = sum(kb[k]["exit_utc"] == ks[k]["exit_utc"] for k in both)
print(f"  of the matched: same exit candle {same_exit} | mean |R diff| "
      f"{sum(abs(float(kb[k]['r_gross']) - float(ks[k]['r_gross'])) for k in both) / len(both):.3f}R (gross)")
print(f"  net R total: binance {sum(float(t['r_net']) for t in main):+.1f}R | bitstamp {sum(float(t['r_net']) for t in bs):+.1f}R")
with open(HERE / "out" / "recon_binance_bitstamp.csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["entry_utc", "side", "in", "binance_exit", "bitstamp_exit", "binance_r_net", "bitstamp_r_net"])
    for k in sorted(set(kb) | set(ks)):
        a, b = kb.get(k), ks.get(k)
        wr.writerow([k[0], k[1], "both" if a and b else ("binance" if a else "bitstamp"),
                     a and a["exit_utc"], b and b["exit_utc"], a and a["r_net"], b and b["r_net"]])
print("  -> out/recon_binance_bitstamp.csv")
