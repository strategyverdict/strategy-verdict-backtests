"""Fairness checks for the MAIN version: long/short split, years, random-entry control, FTMO simulation, worst day."""
import numpy as np
import pandas as pd

import bt

D = bt.D
rng = np.random.default_rng(7)
bt.M5 = pd.read_parquet(r"data/orb/data/XAUUSD_5m.parquet")[["o", "h", "l", "c"]]

for src in ("duka", "hist"):
    t = pd.read_csv(D / f"trades_{src}_MAIN.csv", parse_dates=["t", "exit"])
    x = t[t.t >= "2021-11-01"]
    print(f"\n===== {src}  (last 5y, MAIN) =====")
    for nm, g in (("LONG", x[x.dir == 1]), ("SHORT", x[x.dir == -1])):
        print(nm, bt.stats(g))
    print("years:", x.groupby(x.t.dt.year).net.agg(["count", "sum"]).round(1).T.to_dict())
    # worst calendar day at 1% risk (exit day)
    day = x.groupby(x.exit.dt.date).net.sum()
    print("worst day %:", round(day.min(), 2), " best run of targets:",
          max((len(list(g)) for k, g in __import__("itertools").groupby(x.R > 0) if k), default=0))
    # FTMO: start at each trade, 1% risk, +10% target, -10% max loss (equity from start), -5% daily, 365 days
    r = x.net.to_numpy() / 100
    days = x.exit.dt.date.to_numpy()
    tt = x.t.to_numpy()
    passed = failed = unfinished = 0
    for s in range(len(r)):
        eqv, peak_day, cur_day, day_start = 1.0, None, None, 1.0
        res = "unf"
        for j in range(s, len(r)):
            if (tt[j] - tt[s]) / np.timedelta64(1, "D") > 365:
                break
            if days[j] != cur_day:
                cur_day, day_start = days[j], eqv
            eqv += r[j]
            if eqv - day_start <= -0.05 or eqv <= 0.90:
                res = "fail"; break
            if eqv >= 1.10:
                res = "pass"; break
        if res == "pass": passed += 1
        elif res == "fail": failed += 1
        else: unfinished += 1
    n = passed + failed + unfinished
    print(f"FTMO-style (rolling start, {n} starts): pass {passed/n*100:.0f}%  fail {failed/n*100:.0f}%  unfinished {unfinished/n*100:.0f}%")

# random-entry control: same trend filter + same stop/target geometry, entry at a random bar instead of the pattern
d = bt.load_1h("duka")
d = d[d.index >= "2021-06-01"]
o, h, l, c = (d[k].to_numpy() for k in "ohlc")
m14, m200 = d.c.rolling(14).mean().to_numpy(), d.c.rolling(200).mean().to_numpy()
main = pd.read_csv(D / "trades_duka_MAIN.csv", parse_dates=["t"])
main = main[main.t >= "2021-11-01"]
nlong, nshort = (main.dir == 1).sum(), (main.dir == -1).sum()
cand_l = [k for k in range(202, len(c) - 2) if c[k] > m14[k] and c[k] > m200[k] and d.index[k] >= pd.Timestamp("2021-11-01")]
cand_s = [k for k in range(202, len(c) - 2) if c[k] < m14[k] and c[k] < m200[k] and d.index[k] >= pd.Timestamp("2021-11-01")]


def sim(k, s):
    trig = h[k] if s == 1 else l[k]
    stop = l[k - 2:k + 1].min() if s == 1 else h[k - 2:k + 1].max()
    j = k + 1
    if not ((h[j] > trig) if s == 1 else (l[j] < trig)):
        return None
    entry = max(o[j], trig) if s == 1 else min(o[j], trig)
    risk = s * (entry - stop)
    if risk <= 0:
        return None
    tgt = entry + s * 2 * risk
    for q in range(j + 1, len(c)):
        ls = (l[q] <= stop) if s == 1 else (h[q] >= stop)
        ht = (h[q] >= tgt) if s == 1 else (l[q] <= tgt)
        if ls:
            return -1 - bt.COST * entry / risk
        if ht:
            return 2 - bt.COST * entry / risk
    return None


exps = []
for it in range(200):
    rs = []
    for k in rng.choice(cand_l, nlong * 3, replace=False):
        v = sim(k, 1)
        if v is not None:
            rs.append(v)
        if sum(1 for _ in rs) >= nlong:
            break
    rs2 = []
    for k in rng.choice(cand_s, nshort * 3, replace=False):
        v = sim(k, -1)
        if v is not None:
            rs2.append(v)
        if len(rs2) >= nshort:
            break
    exps.append(np.mean(rs[:nlong] + rs2[:nshort]))
exps = np.array(exps)
real = main.net.mean()
print(f"\nRANDOM CONTROL (duka, last 5y, same filter+stop+2R, 200 runs): random mean {exps.mean():+.3f}R  "
      f"95th pct {np.percentile(exps, 95):+.3f}R  | Morning Star {real:+.3f}R  -> beats {np.mean(real > exps)*100:.0f}% of random")
