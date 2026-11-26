#!/usr/bin/env python3
"""Video extras: Monte Carlo (bootstrap 1 year of trades, $1,000 @ 1% risk, real fees vs no fees)
and heatmap (stop buffer x target rule, real-fee PF). Reads out/main_btc_1m.csv for Monte Carlo."""
import csv
import random
import statistics
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
tr = list(csv.DictReader(open(HERE / "out/main_btc_1m.csv")))
real = [float(t["real"]) for t in tr]
gross = [float(t["gross"]) for t in tr]
per_year = round(len(tr) / ((2026 + 10 / 12) - 2020))
print(f"trades {len(tr)}  ~{per_year}/year")


def mc(rs, runs=1000, seed=11):
    rnd = random.Random(seed)
    fin, dds, streaks = [], [], []
    for _ in range(runs):
        eq, pk, dd, s, best = 1000.0, 1000.0, 0.0, 0, 0
        for _ in range(per_year):
            r = rnd.choice(rs)
            eq *= 1 + 0.01 * r
            pk = max(pk, eq)
            dd = min(dd, eq / pk - 1)
            s = s + 1 if r < 0 else 0
            best = max(best, s)
        fin.append(eq)
        dds.append(dd)
        streaks.append(best)
    fin.sort()
    return {"median": statistics.median(fin), "p5": fin[int(0.05 * runs)], "p95": fin[int(0.95 * runs)],
            "loss_years": sum(f < 1000 for f in fin) / runs, "dd_med": statistics.median(dds),
            "streak_med": statistics.median(streaks), "streak_p95": sorted(streaks)[int(0.95 * runs)]}


for name, rs in (("no fees", gross), ("real fees", real)):
    m = mc(rs)
    print(f"MC {name:9s}: median ${m['median']:.0f}  bad5% ${m['p5']:.0f}  good5% ${m['p95']:.0f}  "
          f"losing years {m['loss_years']*100:.0f}%  median DD {m['dd_med']*100:.0f}%  "
          f"losing streak median {m['streak_med']:.0f} / bad5% {m['streak_p95']}")

print("\nHEATMAP real-fee PF (rows stop buffer x ATR, cols target)")
targets = ["swing", "pivot", "rr2", "rr3"]
print("buf    " + "  ".join(f"{t:>6s}" for t in targets))
for buf in ("0", "0.25", "0.5", "0.75", "1.0"):
    row = []
    for t in targets:
        out = subprocess.run(["python3", str(HERE / "bt.py"), "--quiet", "--buf", buf, "--target", t],
                             capture_output=True, text=True).stdout
        pf = out.split("| REAL")[1].split("PF")[1].split()[0]
        row.append(pf)
    print(f"{buf:5s}  " + "  ".join(f"{p:>6s}" for p in row))
