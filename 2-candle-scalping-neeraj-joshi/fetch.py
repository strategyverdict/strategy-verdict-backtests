import json,time,urllib.request
from pathlib import Path
out=Path(__file__).parent/"data"/"BTCUSDT_15m.json"
rows=[];st=1577836800*1000  # 2020-01-01 00:00 UTC in ms
end=int(time.time()*1000)
while st<end:
    u=f"https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=15m&startTime={st}&limit=1500"
    for i in range(6):
        try: r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"x"}),timeout=30)); break
        except Exception: time.sleep(5+5*i)
    if not r: break
    rows+=[[x[0],float(x[1]),float(x[2]),float(x[3]),float(x[4]),x[6]] for x in r]
    st=r[-1][0]+900000; time.sleep(0.25)
now=int(time.time()*1000); rows=[x for x in rows if x[5]<now]
json.dump(rows,open(out,"w")); print(len(rows),rows[0][0],rows[-1][0])
