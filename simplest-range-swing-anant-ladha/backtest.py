#!/usr/bin/env python3
"""Backtest of Anant Ladha's range + swing reversal strategy, exactly as locked in RULES.md.

python3 backtest.py [N=5] [RR=2] [entry=break|close] -> prints summary; writes out/trades_N{N}_R{RR}_{entry}.csv
"""
import csv
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
IST = 19800
FEE = 0.0007            # per side, our standard
SIGNAL_VALID = 4        # candles a pending stop order stays valid
LOOKBACK_DAYS = 30      # how far back to look for the previous swing
OPTIMISTIC = False      # True: when SL and TP are both inside one 15m candle, count TP (best-case bound)
# realistic (default): a stop order or stop-loss hit by a candle that OPENS beyond the price fills at that open
# (gap = worse price). "ideal" fills exactly at the order price. Limit take-profits always fill at the target.
FILL = __import__("os").environ.get("FILL", "realistic")
AMBIGUOUS = [0]


def load():
    rows = []
    with open(HERE / "data" / "btcusd_15m.csv") as f:
        for r in csv.DictReader(f):
            rows.append((int(r["ts"]), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])))
    return rows


def pivots(bars, n):
    """Confirmed fractal pivots: (confirm_index, price). A pivot at i is known only at i+n."""
    ph, pl = [], []
    for i in range(n, len(bars) - n):
        h, l = bars[i][2], bars[i][3]
        if all(h > bars[j][2] for j in range(i - n, i)) and all(h >= bars[j][2] for j in range(i + 1, i + n + 1)):
            ph.append((i + n, h, i))
        if all(l < bars[j][3] for j in range(i - n, i)) and all(l <= bars[j][3] for j in range(i + 1, i + n + 1)):
            pl.append((i + n, l, i))
    return ph, pl


def levels_for_days(bars, n):
    days = defaultdict(list)
    for i, b in enumerate(bars):
        days[(b[0] + IST) // 86400].append(i)
    ph, pl = pivots(bars, n)
    out = {}
    keys = sorted(days)
    for k_prev, k in zip(keys, keys[1:]):
        if k - k_prev != 1:
            continue
        prev = days[k_prev]
        rh = max(bars[i][2] for i in prev)
        rl = min(bars[i][3] for i in prev)
        start = days[k][0]
        lo_ts = bars[start][0] - LOOKBACK_DAYS * 86400
        sh = next((p for c, p, i in reversed(ph) if c < start and p > rh and bars[i][0] >= lo_ts), None)
        sl = next((p for c, p, i in reversed(pl) if c < start and p < rl and bars[i][0] >= lo_ts), None)
        out[k] = dict(idx=days[k], rh=rh, rl=rl, sh=sh, sl=sl)
    return out


def run(bars, lv, rr, entry_mode):
    trades = []
    for day, L in sorted(lv.items()):
        idx = L["idx"]
        highs = [("range", L["rh"])] + ([("swing", L["sh"])] if L["sh"] else [])
        lows = [("range", L["rl"])] + ([("swing", L["sl"])] if L["sl"] else [])
        pos = None
        setup = {"S": None, "L": None}         # armed state per side
        for j, i in enumerate(idx):
            ts, o, h, l, c = bars[i]
            last = j == len(idx) - 1
            # ---------- manage open position
            if pos:
                hit_sl = (h >= pos["sl"]) if pos["side"] == "S" else (l <= pos["sl"])
                hit_tp = (l <= pos["tp"]) if pos["side"] == "S" else (h >= pos["tp"])
                if hit_sl or hit_tp or last:
                    if hit_sl and hit_tp:
                        AMBIGUOUS[0] += 1
                    if hit_sl and not (OPTIMISTIC and hit_tp):
                        px, why = gap_fill(pos["side"], pos["sl"], o, exit_stop=True), "SL"
                    elif hit_tp:
                        px, why = pos["tp"], "TP"
                    else:
                        px, why = c, "EOD"
                    trades.append(close(pos, px, why, ts))
                    pos = None
                    setup = {"S": None, "L": None}
                continue
            # ---------- pending orders / arming
            for side in ("S", "L"):
                s = setup[side]
                lvls = highs if side == "S" else lows
                touched = [(t, p) for t, p in lvls if (h >= p if side == "S" else l <= p)]
                if s is None and touched:
                    t, p = (max if side == "S" else min)(touched, key=lambda x: x[1])
                    s = setup[side] = dict(level=p, kind=t, ext=h if side == "S" else l, signal=None)
                if s is None:
                    continue
                # pending stop order from a previous signal candle
                if s["signal"] is not None:
                    trig, slpx, born = s["signal"]
                    if j - born > SIGNAL_VALID:
                        s["signal"] = None
                    else:
                        filled = (l <= trig) if side == "S" else (h >= trig)
                        if entry_mode == "close":
                            filled = (c < trig) if side == "S" else (c > trig)
                        if filled and pos is None:
                            e = gap_fill(side, trig, o) if entry_mode == "break" else c
                            risk = (slpx - e) if side == "S" else (e - slpx)
                            if risk > 0:
                                pos = dict(side=side, entry=e, sl=slpx, risk=risk, ts=ts, kind=s["kind"], level=s["level"],
                                           tp=e - rr * risk if side == "S" else e + rr * risk, day=day)
                                # same candle after the fill: stop first (conservative), then target, then day end
                                if (h >= slpx) if side == "S" else (l <= slpx):
                                    done = (slpx, "SL")
                                elif (l <= pos["tp"]) if side == "S" else (h >= pos["tp"]):
                                    done = (pos["tp"], "TP")
                                else:
                                    done = (c, "EOD") if last else None
                                if done:
                                    trades.append(close(pos, done[0], done[1], ts))
                                    pos = None
                                    setup = {"S": None, "L": None}
                                break
                            s["signal"] = None
                # keep the setup extreme; a new extreme beyond the stop invalidates the old signal
                if side == "S":
                    if h > s["ext"]:
                        s["ext"] = h
                        s["signal"] = None
                    if c < o and h >= s["level"] and s["signal"] is None:
                        s["signal"] = (l, s["ext"], j)
                else:
                    if l < s["ext"]:
                        s["ext"] = l
                        s["signal"] = None
                    if c > o and l <= s["level"] and s["signal"] is None:
                        s["signal"] = (h, s["ext"], j)
        if pos:  # day's last candle missing from the data: close at the last candle we have
            trades.append(close(pos, bars[idx[-1]][4], "EOD", bars[idx[-1]][0]))
    return trades


def gap_fill(side, price, open_, exit_stop=False):
    """Stop order price -> real fill. Short entry / long stop-loss sell; long entry / short stop-loss buy.
    If the candle opened already beyond the price, the fill is the (worse) open."""
    if FILL == "ideal":
        return price
    sells = (side == "S") != exit_stop
    return min(price, open_) if sells else max(price, open_)


def close(pos, px, why, ts):
    sgn = -1 if pos["side"] == "S" else 1
    r_gross = sgn * (px - pos["entry"]) / pos["risk"]
    fee_r = FEE * (pos["entry"] + px) / pos["risk"]
    return dict(day=datetime.fromtimestamp(pos["day"] * 86400, timezone.utc).strftime("%Y-%m-%d"),
                entry_utc=datetime.fromtimestamp(pos["ts"], timezone.utc).strftime("%Y-%m-%d %H:%M"),
                side="SHORT" if pos["side"] == "S" else "LONG", level=pos["kind"], entry=round(pos["entry"], 2),
                sl=round(pos["sl"], 2), tp=round(pos["tp"], 2), exit=round(px, 2), why=why,
                risk_pct=round(100 * pos["risk"] / pos["entry"], 3), r_gross=round(r_gross, 4),
                r_net=round(r_gross - fee_r, 4))


def stats(tr, key):
    if not tr:
        return "no trades"
    rs = [t[key] for t in tr]
    w = [x for x in rs if x > 0]
    lo = [x for x in rs if x <= 0]
    pf = sum(w) / -sum(lo) if lo and sum(lo) else float("inf")
    eq, peak, dd = 1.0, 1.0, 0.0
    for x in rs:                                # 1% risk per trade, compounding
        eq *= 1 + 0.01 * x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    return (f"trades {len(rs):5d} | win {100 * len(w) / len(rs):5.1f}% | avg {sum(rs) / len(rs):+.3f}R | "
            f"total {sum(rs):+8.1f}R | PF {pf:4.2f} | 1%-risk equity {100 * (eq - 1):+7.1f}% | maxDD {100 * dd:6.1f}%")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    rr = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    mode = sys.argv[3] if len(sys.argv) > 3 else "break"
    bars = load()
    lv = levels_for_days(bars, n)
    tr = run(bars, lv, rr, mode)
    (HERE / "out").mkdir(exist_ok=True)
    with open(HERE / "out" / f"trades_N{n}_R{rr}_{mode}.csv", "w", newline="") as f:
        if tr:
            w = csv.DictWriter(f, fieldnames=list(tr[0]))
            w.writeheader()
            w.writerows(tr)
    print(f"N={n} RR=1:{rr} entry={mode}  days={len(lv)}")
    print("  GROSS:", stats(tr, "r_gross"))
    print("  NET  :", stats(tr, "r_net"))
    by_year = defaultdict(list)
    for t in tr:
        by_year[t["day"][:4]].append(t)
    for y in sorted(by_year):
        print(f"   {y} net:", stats(by_year[y], "r_net"))
    oos = [t for t in tr if t["day"] >= "2024-01-01"]
    print("  OOS 2024+ net:", stats(oos, "r_net"))
    for k in ("range", "swing"):
        print(f"  level={k:5s} net:", stats([t for t in tr if t["level"] == k], "r_net"))
    med = sorted(t["risk_pct"] for t in tr)[len(tr) // 2] if tr else 0
    print(f"  median stop distance {med:.3f}% of price -> round-trip fee ≈ {0.14 / med if med else 0:.2f}R per trade")
    print("  exits:", {k: sum(1 for t in tr if t['why'] == k) for k in ('TP', 'SL', 'EOD')})
