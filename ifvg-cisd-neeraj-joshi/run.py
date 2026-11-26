"""IFVG + CISD: (1) DEFAULT rules on all instruments, (2) robustness grid on BTC 2017-21 -> frozen -> rest."""
import json
import multiprocessing as mp
import random
import statistics as st
from datetime import date
from pathlib import Path

import ifvg as I

E, X, F = I.E, I.X, I.F
HERE = Path(__file__).parent
SPLIT = E.dnum(date(2022, 1, 1)) * 1440
CTXS = {}


def summ(tr):
    if len(tr) < 3:
        return None
    R = [x["R"] for x in tr]
    G = [x["gross"] / x["rf"] for x in tr]
    lo, hi = F.boot(R, 5000)
    return dict(n=len(R), win=sum(r > 0 for r in R) / len(R) * 100, R=st.fmean(R), G=st.fmean(G), t=F.tstat(R), ci=(lo, hi))


def random_ctrl(b, tr, cost, R, runs=200, seed=1):
    """Same count, random bar, random direction, same stop % and 2R, same 96-bar max hold."""
    rng = random.Random(seed)
    rfs = [x["rf"] for x in tr] or [0.003]
    means = []
    for _ in range(runs):
        acc = []
        for _ in range(len(tr)):
            i = rng.randrange(30, b.n - 100)
            d = rng.choice((1, -1))
            j = i + 1; pi = b.O[j]; rf = rng.choice(rfs)
            stop, tgt = pi * (1 - d * rf), pi * (1 + d * R * rf)
            res = None
            for q in range(j, min(b.n - 1, j + 95) + 1):
                if d > 0:
                    if b.L[q] <= stop: res = (q, min(b.O[q], stop) if q > j else stop); break
                    if q > j and b.H[q] >= tgt: res = (q, max(b.O[q], tgt)); break
                else:
                    if b.H[q] >= stop: res = (q, max(b.O[q], stop) if q > j else stop); break
                    if q > j and b.L[q] <= tgt: res = (q, min(b.O[q], tgt)); break
            if res is None:
                e = min(b.n - 1, j + 95); res = (e, b.C[e])
            acc.append(cost(d, b.W[j], pi, b.W[res[0]], res[1], rf)["R"])
        means.append(st.fmean(acc) if acc else 0)
    return means


def default_worker(sym):
    b, cost, bias, cm = I.ctx(sym, "M15")
    tr = I.run(b, I.DEFAULT, cost, bias)
    first, last = E.ddate(b.W[0] // 1440), E.ddate(b.W[-1] // 1440)
    rm = random_ctrl(b, tr, cost, 2.0, runs=100, seed=hash(sym) & 0xffff)
    mid = len(tr) // 2
    yrs = {}
    for x in tr:
        y = E.ddate(x["wi"] // 1440).year
        yrs[y] = yrs.get(y, 0) + x["R"]
    return dict(sym=sym, first=str(first), years=(last - first).days / 365.25, s=summ(tr), h1=summ(tr[:mid]), h2=summ(tr[mid:]),
                rand=st.fmean(rm), beat=sum(st.fmean(x["R"] for x in tr) > v for v in rm) if tr else 0,
                pos_years=sum(v > 0 for v in yrs.values()), nyears=len(yrs), comm=cm, R=[x["R"] for x in tr])


def grid():
    out = []
    for tf in ("M15", "M5"):
        for disp in (1.0, 1.5, 2.0):
            for rt in (7, 20):
                for trend in ("none", "h4ema"):
                    for bpr in (False, True):
                        for sw in (False, True):
                            out.append(dict(tf=tf, disp=disp, retest=rt, trend=trend, bpr=bpr, sweep=sw, R=2.0))
    return out


def grid_worker(c):
    b, cost, bias, _ = CTXS[c["tf"]]
    tr = [x for x in I.run(b, c, cost, bias, piv=CTXS[c["tf"] + "_piv"]) if x["wi"] < SPLIT]
    return c, summ(tr)


def frozen_worker(sym):
    c = CTXS["frozen"]
    b, cost, bias, cm = I.ctx(sym, c["tf"])
    tr = I.run(b, c, cost, bias)
    if sym == "BTCUSD":
        tr = [x for x in tr if x["wi"] >= SPLIT]
    return sym, summ(tr), [x["R"] for x in tr]


def main():
    out = open(HERE / "report.txt", "w")

    def p(*a):
        print(*a, flush=True); print(*a, file=out, flush=True)

    p("=== (1) DEFAULT rules exactly as in the video (M15, displacement 1.5x, retest <= 7 bars, 2R, no filters) ===")
    p(f"{'instr':7s} {'from':10s} {'n':>5} {'n/yr':>5} {'win%':>5} {'gross R':>8} {'net R':>7} {'t':>6} {'95% CI net R':>17} "
      f"{'1st/2nd half':>14} {'+yrs':>6} {'rand R':>7} beat")
    with mp.get_context("fork").Pool(7) as pool:
        res = pool.map(default_worker, X.SYMS)
    for r in res:
        s = r["s"]
        if not s:
            p(f"{r['sym']:7s} too few trades"); continue
        p(f"{r['sym']:7s} {r['first']:10s} {s['n']:5d} {s['n'] / r['years']:5.0f} {s['win']:5.0f} {s['G']:+8.3f} {s['R']:+7.3f} {s['t']:+6.2f} "
          f"[{s['ci'][0]:+.3f},{s['ci'][1]:+.3f}] {r['h1']['R']:+.3f}/{r['h2']['R']:+.3f} {r['pos_years']:>2}/{r['nyears']:<3} {r['rand']:+7.3f} {r['beat']}/100"
          + ("" if r["comm"] else "  (commission unknown -> 0)"))
    allR = [v for r in res for v in r["R"]]
    exR = [v for r in res if r["sym"] != "BTCUSD" for v in r["R"]]
    for nm, R in (("ALL 12", allR), ("EX-BTC 11", exR)):
        lo, hi = F.boot(R, 10000, 3)
        p(f"POOLED {nm}: n={len(R)} mean {st.fmean(R):+.3f}R t {F.tstat(R):+.2f} CI [{lo:+.3f},{hi:+.3f}]")
    npos = sum(1 for r in res if r["sym"] != "BTCUSD" and r["s"] and r["s"]["R"] > 0)
    lo, _ = F.boot(exR, 10000, 3)
    p(f"Non-BTC positive: {npos}/11 -> VERDICT (default): " + ("STRONG" if npos >= 6 and lo > 0 else ("DEAD" if npos <= 2 or st.fmean(exR) < 0 else "WEAK")))

    p("\n=== (2) Robustness grid on BTC 2017-06..2021-12 (96 configs), best frozen ===")
    for tf in ("M15", "M5"):
        b, cost, bias, cm = I.ctx("BTCUSD", tf)
        CTXS[tf] = (b, cost, bias, cm)
        CTXS[tf + "_piv"] = I.pivots(b)
    with mp.get_context("fork").Pool(7) as pool:
        g = pool.map(grid_worker, grid())
    ok = [x for x in g if x[1] and x[1]["n"] >= 100]
    p(f"configs positive in BTC 2017-21: {sum(1 for x in ok if x[1]['R'] > 0)}/{len(ok)} (n>=100); t>=2: {sum(1 for x in ok if x[1]['t'] >= 2)}")
    for c, s in sorted(ok, key=lambda x: -x[1]["t"])[:8]:
        p(f"  {c} n={s['n']} win={s['win']:.0f}% gross {s['G']:+.3f} net {s['R']:+.3f} t {s['t']:+.2f}")
    best = max(ok, key=lambda x: x[1]["t"])[0]
    CTXS["frozen"] = best
    (HERE / "frozen.json").write_text(json.dumps(best))
    p(f"FROZEN: {best}")
    with mp.get_context("fork").Pool(7) as pool:
        fr = pool.map(frozen_worker, X.SYMS)
    for sym, s, _ in fr:
        if s:
            p(f"  {sym:7s} n={s['n']:5d} win={s['win']:3.0f}% gross {s['G']:+.3f} net {s['R']:+.3f} t {s['t']:+.2f} CI [{s['ci'][0]:+.3f},{s['ci'][1]:+.3f}]"
              + ("  (BTC 2022-26 out-of-sample)" if sym == "BTCUSD" else ""))
    exR = [v for sym, s, R in fr if sym != "BTCUSD" for v in R]
    lo, hi = F.boot(exR, 10000, 4)
    npos = sum(1 for sym, s, _ in fr if sym != "BTCUSD" and s and s["R"] > 0)
    p(f"POOLED EX-BTC (frozen): n={len(exR)} mean {st.fmean(exR):+.3f}R CI [{lo:+.3f},{hi:+.3f}]; positive {npos}/11 -> VERDICT: "
      + ("STRONG" if npos >= 6 and lo > 0 else ("DEAD" if npos <= 2 or st.fmean(exR) < 0 else "WEAK")))


if __name__ == "__main__":
    main()
