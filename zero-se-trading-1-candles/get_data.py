"""Download BTCUSDT perpetual klines (Binance public API) to data/BTCUSDT_5m.parquet and data/BTCUSDT_1h.parquet."""
import json, time, urllib.request
from pathlib import Path
import pandas as pd
OUT = Path(__file__).parent / "data"; OUT.mkdir(exist_ok=True)
START = 1577836800 * 1000   # 2020-01-01 00:00 UTC
END = 1790812800 * 1000     # 2026-10-01 00:00 UTC
for iv, ms in (("5m", 300000), ("1h", 3600000)):
    rows, st = [], START
    while st < END:
        u = f"https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval={iv}&startTime={st}&limit=1500"
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "x"}), timeout=30))
        if not r: break
        rows += [[x[0], float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5])] for x in r if x[0] < END]
        st = r[-1][0] + ms; time.sleep(0.2)
    d = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v"]).drop_duplicates("t")
    d.to_parquet(OUT / f"BTCUSDT_{iv}.parquet"); print(iv, len(d))
