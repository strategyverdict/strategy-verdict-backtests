"""IFVG + CISD strategy, exact rules from DECISIONS.md."""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "gold-search-v2"))
sys.path.insert(0, str(Path.home() / "sweep-cross"))
sys.path.insert(0, str(Path.home() / "fvg-study"))
sys.path.insert(0, str(Path.home() / "gold-sweep"))
import engine as E  # noqa: E402
import cross as X  # noqa: E402
import fvg as F  # noqa: E402
import sweep as W  # noqa: E402

DEFAULT = dict(tf="M15", disp=1.5, retest=7, trend="none", bpr=False, sweep=False, R=2.0)


def pivots(b, N=5):
    """Confirmed pivot lows/highs: list of (confirm_index, price)."""
    lows, highs = [], []
    for p in range(N, b.n - N):
        if b.L[p] == min(b.L[p - N:p + N + 1]):
            lows.append((p + N, b.L[p], p))
        if b.H[p] == max(b.H[p - N:p + N + 1]):
            highs.append((p + N, b.H[p], p))
    return lows, highs


def run(b, cfg, cost, bias=None, piv=None):
    H, L, O, C, A = b.H, b.L, b.O, b.C, b.atr
    n = b.n
    body = [abs(C[i] - O[i]) for i in range(n)]
    # rolling mean body of the 20 bars before index m
    pre = [0.0] * (n + 1)
    for i in range(n):
        pre[i + 1] = pre[i] + body[i]

    def avg_body(m):
        return (pre[m] - pre[m - 20]) / 20 if m >= 20 else None

    trades = []
    busy = -1
    if cfg["sweep"] and piv is None:
        piv = pivots(b)
    for i in range(22, n - 3):
        if i <= busy:
            continue
        m = i - 1  # middle candle
        ab = avg_body(m)
        if not ab or body[m] < cfg["disp"] * ab:
            continue
        if H[i] < L[i - 2] and C[m] < O[m]:
            fd, lo, hi = -1, H[i], L[i - 2]   # bearish FVG -> may invert to a bullish IFVG (BUY)
        elif L[i] > H[i - 2] and C[m] > O[m]:
            fd, lo, hi = 1, H[i - 2], L[i]    # bullish FVG -> may invert to a bearish IFVG (SELL)
        else:
            continue
        d = -fd  # trade direction after inversion
        # inversion: a close through the far side within 20 bars
        inv = None
        for j in range(i + 1, min(n - 2, i + 21)):
            if (d > 0 and C[j] > hi) or (d < 0 and C[j] < lo):
                inv = j; break
        if inv is None:
            continue
        # CISD level: open of the first candle of the latest opposite-colour run before the inversion bar
        k = inv - 1
        opp = (lambda q: C[q] < O[q]) if d > 0 else (lambda q: C[q] > O[q])
        floor = max(1, i - 22)
        while k > floor and not opp(k):
            k -= 1
        if not opp(k):
            continue
        while k - 1 > floor and opp(k - 1):
            k -= 1
        cisd_lvl = O[k]
        cisd = None
        for j in range(inv, min(n - 2, inv + 11)):
            if (d > 0 and C[j] > cisd_lvl) or (d < 0 and C[j] < cisd_lvl):
                cisd = j; break
        if cisd is None:
            continue
        if cfg["trend"] == "h4ema" and bias is not None and bias[cisd] != d:
            continue
        if cfg.get("sess") == "lonny" and not (3 <= b.hr[cisd] < 12):
            continue
        # swing for the stop: extreme from the FVG's first candle to the CISD bar
        sw_i0 = i - 2
        swing = min(L[sw_i0:cisd + 1]) if d > 0 else max(H[sw_i0:cisd + 1])
        if cfg["sweep"]:
            lows, highs = piv
            ref = [x for x in (lows if d > 0 else highs) if x[0] < sw_i0]
            if not ref:
                continue
            prior = ref[-1][1]
            if not ((d > 0 and swing < prior) or (d < 0 and swing > prior)):
                continue
        if cfg["bpr"]:
            ok = False
            for q in range(i + 1, cisd + 1):
                if d > 0 and L[q] > H[q - 2] and min(L[q], hi) > max(H[q - 2], lo):
                    ok = True; break
                if d < 0 and H[q] < L[q - 2] and min(L[q - 2], hi) > max(H[q], lo):
                    ok = True; break
            if not ok:
                continue
        a = A[cisd]
        if a <= 0:
            continue
        ent = hi if d > 0 else lo   # tap of the IFVG's near side (top for a bullish IFVG)
        stop = swing - 0.1 * a if d > 0 else swing + 0.1 * a
        risk = (ent - stop) * d
        if risk <= 0:
            continue
        tgt = ent + d * cfg["R"] * risk
        fill = None
        last = min(n - 1, cisd + cfg["retest"])
        jj = cisd
        for j in range(cisd + 1, last + 1):
            jj = j
            if d > 0:
                if H[j] >= tgt and L[j] > ent:
                    break
                if L[j] <= ent:
                    fill = (j, O[j] if O[j] < ent else ent); break
            else:
                if L[j] <= tgt and H[j] < ent:
                    break
                if H[j] >= ent:
                    fill = (j, O[j] if O[j] > ent else ent); break
        if fill is None:
            busy = max(busy, jj)
            continue
        j, pi = fill
        res = None
        end = min(n - 1, j + 95)
        for q in range(j, end + 1):
            if d > 0:
                if L[q] <= stop:
                    res = (q, min(O[q], stop) if q > j else stop); break
                if q > j and H[q] >= tgt:
                    res = (q, max(O[q], tgt)); break
            else:
                if H[q] >= stop:
                    res = (q, max(O[q], stop) if q > j else stop); break
                if q > j and L[q] <= tgt:
                    res = (q, min(O[q], tgt)); break
        if res is None:
            res = (end, C[end])
        q, po = res
        rf = abs(pi - stop) / pi
        if rf <= 0:
            continue
        t = cost(d, b.W[j], pi, b.W[q], po, rf)
        t.update(fvg_i=i, inv=inv, cisd=cisd, cisd_k=k, cisd_lvl=cisd_lvl, lo=lo, hi=hi, entry_i=j, exit_i=q,
                 stop=stop, tgt=tgt, pi=pi, po=po, swing=swing)
        trades.append(t)
        busy = q
    return trades


def ctx(sym, tf):
    meta = json.loads((X.DATA / "meta.json").read_text())
    syms = {s["name"]: s for s in json.loads((Path.home() / "sweep-cross" / "symbols.json").read_text())}
    m, Sp, _ = X.load(sym)
    b5 = E.Bars(m, "M5")
    b = b5 if tf == "M5" else E.Bars(m, tf)
    h4 = E.Bars(m, "H4")
    prof = X.spread_profile(b5, Sp)
    cm = meta["_commission_per_lot_side"].get(sym)
    comm_unit = abs(2 * cm / meta[sym]["contract"]) if cm else 0.0
    pt = meta[sym]["point"]
    ref = st.median(b.C[i] for i in range(0, b.n, max(1, b.n // 500)))
    cost = F.make_cost(prof, comm_unit, -syms[sym]["swap_long"] * pt / ref, -syms[sym]["swap_short"] * pt / ref)
    bias = W.h4_bias(b, h4)
    return b, cost, bias, bool(cm)
