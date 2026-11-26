"""PAT-EXACT backtest (RULES.md, Addendum 2): rules taken word-for-word from Trade with Pat's video.
python pat.py [SYMBOLS...]   (default: the 6 FX pairs; data/<SYM>_5m.parquet must exist)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from bt import COST, bias_map, eq, load, stats

D = Path(__file__).resolve().parent
K = 1.2
COST = {**COST, "NAS100": .010, "XAUUSD": .012, "BTCUSDT": .10, "ETHUSDT": .10}


def find_trade(s, i, e, o, h, l, c, med, m, entry_model, tp_mode, close_min=960, cutoff=720):
    """Move = candles i..e (same colour, big). Returns trade dict or None."""
    n = len(c)
    # demand / supply = last opposite-colour candle within 5 candles before the move (order block)
    ob = None
    for k in range(i - 1, max(i - 6, -1), -1):
        if s * (c[k] - o[k]) < 0:
            ob = k
            break
    if ob is None:
        return None
    z_far = l[ob] if s == 1 else h[ob]          # far side (stop side)
    z_near = h[ob] if s == 1 else l[ob]         # near side (touch side)
    # FVGs inside the move: nearest edge that price meets first on the way back
    touch = z_near
    for k in range(i, e - 1):
        if s == 1 and l[k + 2] > h[k]:
            touch = max(touch, l[k + 2])
        if s == -1 and h[k + 2] < l[k]:
            touch = min(touch, h[k + 2])
    height = abs(z_near - z_far)
    if height <= 0:
        return None
    stop = z_far - s * 0.1 * height
    extreme = max(h[i:e + 1]) if s == 1 else min(l[i:e + 1])
    touched_at = None
    for j in range(e + 1, n):
        if m[j] >= cutoff:
            return None
        if s * (c[j] - z_far) < 0:
            return None
        if touched_at is None and ((l[j] <= touch) if s == 1 else (h[j] >= touch)):
            touched_at = j
        if touched_at is None:
            continue
        ok = False
        if entry_model == "A":      # engulfing: body engulfs previous opposite-colour body
            ok = (s * (c[j] - o[j]) > 0 and s * (c[j - 1] - o[j - 1]) < 0
                  and abs(c[j] - o[j]) > abs(c[j - 1] - o[j - 1])
                  and s * (c[j] - o[j - 1]) >= 0 and s * (o[j] - c[j - 1]) <= 0)
        else:                       # B: close beyond the touching candle's high/low
            ok = j > touched_at and s * (c[j] - (h[touched_at] if s == 1 else l[touched_at])) > 0
        if not ok:
            continue
        entry = c[j]
        risk = s * (entry - stop)
        if risk <= 0:
            return None
        tgt = entry + s * 1.5 * risk if tp_mode == "1.5R" else extreme
        if s * (tgt - entry) <= 0:
            return None
        for k in range(j + 1, n):
            if (l[k] <= stop) if s == 1 else (h[k] >= stop):
                return dict(dir=s, entry=entry, risk=risk, R=-1.0)
            if (h[k] >= tgt) if s == 1 else (l[k] <= tgt):
                return dict(dir=s, entry=entry, risk=risk, R=s * (tgt - entry) / risk)
            if m[k] >= close_min:
                return dict(dir=s, entry=entry, risk=risk, R=s * (c[k] - entry) / risk)
        return dict(dir=s, entry=entry, risk=risk, R=s * (c[-1] - entry) / risk)
    return None


def run(sym, d, entry_model="A", tp_mode="1.5R", session=True):
    bias = bias_map(d) if session else None
    out = []
    for day, g in d.groupby("day", sort=False):
        if session and day not in bias:
            continue
        want = bias[day] if session else 0
        o, h, l, c, med, m = (g[k].to_numpy() for k in ("o", "h", "l", "c", "med", "mins"))
        rng = np.where((m >= 570) & (m < 585))[0]
        if len(rng) != 3:
            continue
        hi, lo = h[rng].max(), l[rng].min()
        i, n, trade = rng[-1] + 1, len(c), None
        while i + 2 < n and m[i] < 720 and trade is None:
            step = 1
            for s in (1, -1):
                if want and s != want:
                    continue
                e = i
                while e < n and s * (c[e] - o[e]) > 0 and abs(c[e] - o[e]) >= K * med[e]:
                    e += 1
                e -= 1
                if e - i + 1 < 3:
                    continue
                if not any(s * (c[k] - (hi if s == 1 else lo)) > 0 for k in range(i, e + 1)):
                    continue
                prior = slice(max(0, i - 12), i)
                if i - 12 < 0 or not (s * ((max(h[i:e + 1]) if s == 1 else min(l[i:e + 1]))
                                         - (h[prior].max() if s == 1 else l[prior].min())) > 0):
                    continue
                trade = find_trade(s, i, e, o, h, l, c, med, m, entry_model, tp_mode)
                step = e - i + 1
                break
            i += step
        if trade is not None:
            trade.update(pair=sym, day=day)
            trade["net"] = trade["R"] - COST[sym] / 100 * trade["entry"] / trade["risk"]
            out.append(trade)
    return out


if __name__ == "__main__":
    syms = [a for a in sys.argv[1:] if not a.startswith("-")] or ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "GBPJPY"]
    data = {p: load(p) for p in syms}
    rows = []
    for em in ("A", "B"):
        for tpm in ("1.5R", "prevhigh"):
            for sess in (True, False):
                name = f"Entry {em} ({'engulfing' if em == 'A' else 'demand holds'}), TP {tpm}, {'Step2 ON' if sess else 'Step2 off'}"
                t = pd.DataFrame([x for p in syms for x in run(p, data[p], em, tpm, sess)])
                if t.empty:
                    rows.append(dict(variant=name, trades=0))
                    continue
                t["day"] = pd.to_datetime(t.day)
                t.to_csv(D / f"pat_{('_'.join(syms) if len(syms) < 6 else 'FX')}_{em}_{tpm}_{'s' if sess else 'n'}.csv", index=False)
                a, g = stats(t), stats(t, "R")
                last = t[t.day >= "2025-11-01"]
                pos = sum(stats(t[t.pair == p])["exp"] > 0 for p in syms if (t.pair == p).any())
                rows.append(dict(variant=name, trades=a["n"], win=a["win"], avgR_win=round(t.R[t.R > 0].mean(), 2),
                                 exp_gross=g["exp"], exp_net=a["exp"], pf=a["pf"], pos=f"{pos}/{len(syms)}",
                                 last12_n=len(last), last12_win=stats(last)["win"] if len(last) else None,
                                 ret1pct_last12=eq(last)[0] if len(last) else None))
                print(name, a, flush=True)
    s = pd.DataFrame(rows)
    s.to_csv(D / f"pat_summary_{('_'.join(syms) if len(syms) < 6 else 'FX')}.csv", index=False)
    print(s.to_string(index=False))
