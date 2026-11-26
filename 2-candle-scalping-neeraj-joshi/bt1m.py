"""Same signals as bt.py (15m), but every trade's exit is resolved on 1-minute bars (see DECISIONS.md addendum)."""
import bisect
import json
import pickle
import random
from datetime import datetime, timezone
from pathlib import Path

import bt

H = Path(__file__).parent
M_T, M_H, M_L = pickle.load(open(H / "data" / "m1.pkl", "rb"))


def simulate_1m(T, O, Hh, L, C, sigs, rr=2.0, cost_side=bt.COST_R_SIDE, entry_mode="close"):
    trades, busy_until_ms, both_1m = [], -1, 0
    for j, side, lvl, i in sigs:
        t_entry = T[j] + 900_000 if entry_mode == "close" else T[j] + 900_000   # both enter at end of breakout candle
        if t_entry <= busy_until_ms:
            continue
        e = C[j] if entry_mode == "close" else (O[j + 1] if j + 1 < len(O) else None)
        if e is None:
            continue
        sl = L[j] if side > 0 else Hh[j]
        risk = (e - sl) * side
        if risk <= 0.0002 * e:
            continue
        tp = e + side * rr * risk
        k = bisect.bisect_left(M_T, t_entry)
        res = None
        while k < len(M_T):
            hs = (M_L[k] <= sl) if side > 0 else (M_H[k] >= sl)
            ht = (M_H[k] >= tp) if side > 0 else (M_L[k] <= tp)
            if hs and ht:
                both_1m += 1
            if hs:
                res = ("SL", -1.0); break
            if ht:
                res = ("TP", rr); break
            k += 1
        if res is None:
            break
        cost_r = cost_side * (e + (sl if res[0] == "SL" else tp)) / risk
        trades.append(dict(t=T[j], pattern_t=T[i], side=side, entry=e, sl=sl, tp=tp, exit_t=M_T[k], res=res[0],
                           R=res[1], Rnet=res[1] - cost_r, risk_pct=100 * risk / e, mins=(M_T[k] - t_entry) // 60000))
        busy_until_ms = M_T[k]
    return trades, both_1m


if __name__ == "__main__":
    T, O, Hh, L, C = bt.load()
    cut = datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp() * 1000
    a = datetime(2026, 9, 1, 2, 30, tzinfo=timezone.utc).timestamp() * 1000
    b = datetime(2026, 9, 5, tzinfo=timezone.utc).timestamp() * 1000
    res = {}
    for bm in (True, False):
        for em in ("close", "open"):
            sigs = bt.signals(T, O, Hh, L, C, bigmove=bm)
            tr, both = simulate_1m(T, O, Hh, L, C, sigs, entry_mode=em)
            key = f"bigmove={'on' if bm else 'off'} entry={em}"
            res[key] = dict(all=bt.summ(tr), sel=bt.summ([t for t in tr if t["t"] < cut]), hold=bt.summ([t for t in tr if t["t"] >= cut]),
                            sep2026=bt.summ([t for t in tr if a <= t["t"] < b]), both_1m=both,
                            years={y: bt.summ([t for t in tr if datetime.fromtimestamp(t["t"] / 1000, timezone.utc).year == y]) for y in range(2020, 2027)})
            print(key, "| 1m candles with both:", both, "\n  ALL", res[key]["all"], "\n  SEL", res[key]["sel"], "\n  HOLD", res[key]["hold"], "\n  1-4 Sep 2026", res[key]["sep2026"], flush=True)
            if bm and em == "close":
                json.dump(tr, open(H / "out_trades_1m_primary.json", "w"))
                for y, s in res[key]["years"].items():
                    print("   ", y, s)
                for c in (0.0, 0.0002, 0.0004):
                    t2, _ = simulate_1m(T, O, Hh, L, C, sigs, cost_side=c)
                    print(f"   cost/side {100 * c:.2f}%: ALL avgRnet {bt.summ(t2)['avgRnet']} HOLD {bt.summ([t for t in t2 if t['t'] >= cut])['avgRnet']}")
                rng = random.Random(7)
                rs = []
                for _ in range(100):
                    t3, _ = simulate_1m(T, O, Hh, L, C, [(j, rng.choice((1, -1)), lv, i) for j, s, lv, i in sigs])
                    rs.append(sum(t["R"] for t in t3) / len(t3))
                rs.sort()
                real = sum(t["R"] for t in tr) / len(tr)
                print(f"   random-side gross avgR median {rs[50]:.3f} p95 {rs[94]:.3f} | strategy {real:.3f} rank {sum(r < real for r in rs)}/100")
                res[key]["random"] = dict(median=rs[50], p95=rs[94], real=real)
    json.dump(res, open(H / "results_1m.json", "w"), indent=1)
