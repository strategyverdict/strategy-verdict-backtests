import json, statistics as st
import bt
res=[]
data={s:bt.to5(bt.load(s)) for s in ("NIFTY","BANKNIFTY")}
for s,b in data.items():
    tr=bt.run(b,s,slip=0,costpct=0)
    print(s,"median risk pts",round(st.median(t["risk"] for t in tr),1),"median price",round(st.median(t["entry"] for t in tr)))
    # realistic-low futures cost: 0.02% + 0.5pt (NIFTY) / 1.5pt (BN)
    lo=bt.run(b,s,slip=0.5 if s=="NIFTY" else 1.5,costpct=0.0002)
    print(" low-cost:",bt.summ(lo))
    for rlen in (6,12,24):
        for rm in (1.5,2.5,4.0):
            for valid in (6,12,24):
                t=bt.run(b,s,rlen=rlen,rmult=rm,valid=valid,slip=0.5 if s=="NIFTY" else 1.5,costpct=0.0002)
                r=bt.summ(t); r.update(sym=s,rlen=rlen,rm=rm,valid=valid); res.append(r)
json.dump(res,open("out/grid.json","w"),indent=0)
for s in ("NIFTY","BANKNIFTY"):
    g=[r for r in res if r["sym"]==s]
    print(s,"grid 27: tp_hit range",min(r["tp_hit"] for r in g),max(r["tp_hit"] for r in g),"| gross avgR range",min(r["avgR"] for r in g),max(r["avgR"] for r in g),"| net>0:",sum(r["avgRnet"]>0 for r in g))
