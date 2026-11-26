import json, multiprocessing as mp, statistics as st
from datetime import date
import importlib.util, pathlib
import ifvg as I
_sp = importlib.util.spec_from_file_location('ifvg_run', str(pathlib.Path(__file__).parent / 'run.py'))
RUN = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(RUN)
E, X, F = I.E, I.X, I.F
SPLIT = E.dnum(date(2022, 1, 1)) * 1440
CF = [dict(I.DEFAULT, tf=tf, R=R, sess=s) for tf in ("H1", "H4") for R in (1.5, 2.0, 3.0) for s in ("all", "lonny")]
CT = {}
def sel(c):
    b, cost, bias, _ = CT[c["tf"]]
    tr = [x for x in I.run(b, c, cost, bias) if x["wi"] < SPLIT]
    return c, RUN.summ(tr)
def frz(sym):
    c = CT["frozen"]; b, cost, bias, _ = I.ctx(sym, c["tf"]); tr = I.run(b, c, cost, bias)
    if sym == "BTCUSD": tr = [x for x in tr if x["wi"] >= SPLIT]
    return sym, RUN.summ(tr), [x["R"] for x in tr]
out = open("htf_report.txt", "w")
def p(*a): print(*a, flush=True); print(*a, file=out, flush=True)
for tf in ("H1", "H4"): CT[tf] = I.ctx("BTCUSD", tf)
with mp.get_context("fork").Pool(6) as pool: res = pool.map(sel, CF)
p("BTC 2017-06..2021-12, IFVG+CISD on higher timeframes:")
for c, s in sorted([r for r in res if r[1]], key=lambda r: -r[1]["t"]):
    p(f"  {c['tf']} {c['R']}R sess={c['sess']:5s} n={s['n']:4d} win={s['win']:3.0f}% gross {s['G']:+.3f} net {s['R']:+.3f} t {s['t']:+.2f}")
ok = [r for r in res if r[1] and r[1]["n"] >= 50]
best = max(ok, key=lambda r: r[1]["t"])[0]; CT["frozen"] = best
p(f"FROZEN: {best['tf']} {best['R']}R sess={best['sess']}")
with mp.get_context("fork").Pool(7) as pool: fr = pool.map(frz, X.SYMS)
for sym, s, _ in fr:
    if s: p(f"  {sym:7s} n={s['n']:4d} win={s['win']:3.0f}% gross {s['G']:+.3f} net {s['R']:+.3f} t {s['t']:+.2f} CI [{s['ci'][0]:+.3f},{s['ci'][1]:+.3f}]" + ("  (BTC 2022-26)" if sym == "BTCUSD" else ""))
exR = [v for sym, s, R in fr if sym != "BTCUSD" for v in R]
lo, hi = F.boot(exR, 10000, 9); npos = sum(1 for sym, s, _ in fr if sym != "BTCUSD" and s and s["R"] > 0)
p(f"POOLED EX-BTC: n={len(exR)} mean {st.fmean(exR):+.3f}R CI [{lo:+.3f},{hi:+.3f}]; positive {npos}/11 -> " +
  ("STRONG" if npos >= 6 and lo > 0 else ("DEAD" if npos <= 2 or st.fmean(exR) < 0 else "WEAK")))
