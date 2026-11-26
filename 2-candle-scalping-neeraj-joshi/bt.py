"""Video 3 backtest — Neeraj Joshi 2-candle 'open = close' breakout scalping (see DECISIONS.md)."""
import json
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path

H = Path(__file__).parent
IST = timezone(timedelta(hours=5, minutes=30))
COST_R_SIDE = 0.0007            # 0.05% taker + 0.02% slippage, per side, fraction of notional


def load():
    rows = json.load(open(H / "data" / "BTCUSDT_15m.json"))
    T = [r[0] for r in rows]; O = [r[1] for r in rows]; Hh = [r[2] for r in rows]; L = [r[3] for r in rows]; C = [r[4] for r in rows]
    return T, O, Hh, L, C


def atr(Hh, L, C, n=14):
    out, a = [], None
    for i in range(len(C)):
        tr = Hh[i] - L[i] if i == 0 else max(Hh[i] - L[i], abs(Hh[i] - C[i - 1]), abs(L[i] - C[i - 1]))
        a = tr if a is None else a + (tr - a) / n
        out.append(a)
    return out


def in_session(t_ms):
    h = datetime.fromtimestamp(t_ms / 1000, IST).hour
    return h >= 8                      # 08:00–23:59 IST


def signals(T, O, Hh, L, C, tol=0.0005, window=3, bigmove=True, bm_lookback=8, bm_mult=2.0):
    """Yield (breakout_index, side, level). Pattern c1=i, c2=i+1; breakout in i+2..i+1+window."""
    A = atr(Hh, L, C)
    out = []
    n = len(C)
    for i in range(bm_lookback + 15, n - 2):
        g1, r1 = C[i] > O[i], C[i] < O[i]
        g2, r2 = C[i + 1] > O[i + 1], C[i + 1] < O[i + 1]
        if abs(O[i + 1] - C[i]) > tol * C[i]:
            continue
        if g1 and r2:
            side, lvl = 1, max(C[i], O[i + 1])
        elif r1 and g2:
            side, lvl = -1, min(C[i], O[i + 1])
        else:
            continue
        if not (in_session(T[i]) and in_session(T[i + 1])):
            continue
        if bigmove and abs(C[i] - C[i - bm_lookback]) > bm_mult * A[i]:
            continue
        for j in range(i + 2, min(i + 2 + window, n)):
            if (side > 0 and C[j] > lvl) or (side < 0 and C[j] < lvl):
                if in_session(T[j]):
                    out.append((j, side, lvl, i))
                break
    return out


def simulate(T, O, Hh, L, C, sigs, entry_mode="close", rr=2.0):
    trades, busy_until = [], -1
    n = len(C)
    for j, side, lvl, i in sigs:
        if j <= busy_until:
            continue
        if entry_mode == "close":
            e, k0 = C[j], j + 1
        else:
            if j + 1 >= n:
                continue
            e, k0 = O[j + 1], j + 1
        sl = L[j] if side > 0 else Hh[j]
        risk = (e - sl) * side
        if risk <= 0.0002 * e:
            continue
        tp = e + side * rr * risk
        res, k = None, k0
        while k < n:
            if entry_mode == "open" and k == k0:
                pass
            hit_sl = (L[k] <= sl) if side > 0 else (Hh[k] >= sl)
            hit_tp = (Hh[k] >= tp) if side > 0 else (L[k] <= tp)
            if hit_sl:
                res = ("SL", -1.0); break
            if hit_tp:
                res = ("TP", rr); break
            k += 1
        if res is None:
            break
        cost_r = COST_R_SIDE * (e + (sl if res[0] == "SL" else tp)) / risk
        trades.append(dict(t=T[j], pattern_t=T[i], side=side, entry=e, sl=sl, tp=tp, exit_t=T[k], res=res[0],
                           R=res[1], Rnet=res[1] - cost_r, risk_pct=100 * risk / e, bars=k - j))
        busy_until = k
    return trades


def summ(tr):
    if not tr:
        return dict(n=0)
    n = len(tr); w = sum(t["res"] == "TP" for t in tr)
    return dict(n=n, win_pct=round(100 * w / n, 1), avgR=round(sum(t["R"] for t in tr) / n, 3),
                avgRnet=round(sum(t["Rnet"] for t in tr) / n, 3), totRnet=round(sum(t["Rnet"] for t in tr), 1),
                med_risk_pct=round(sorted(t["risk_pct"] for t in tr)[n // 2], 3))


def ist(t):
    return datetime.fromtimestamp(t / 1000, IST).strftime("%d %b %H:%M")


if __name__ == "__main__":
    T, O, Hh, L, C = load()
    cut = datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp() * 1000
    res = {}
    for bm in (True, False):
        for em in ("close", "open"):
            tr = simulate(T, O, Hh, L, C, signals(T, O, Hh, L, C, bigmove=bm), em)
            key = f"bigmove={'on' if bm else 'off'} entry={em}"
            res[key] = dict(all=summ(tr), sel=summ([t for t in tr if t["t"] < cut]), hold=summ([t for t in tr if t["t"] >= cut]),
                            years={y: summ([t for t in tr if datetime.fromtimestamp(t["t"] / 1000, timezone.utc).year == y]) for y in range(2020, 2027)})
            print(key, "\n  ALL", res[key]["all"], "\n  SEL", res[key]["sel"], "\n  HOLD", res[key]["hold"], flush=True)
            if bm and em == "close":
                json.dump(tr, open(H / "out_trades_primary.json", "w"))
                for y, s in res[key]["years"].items():
                    print("   ", y, s)
    json.dump(res, open(H / "results.json", "w"), indent=1)
