"""Download Binance USDT-M futures 15m klines (monthly zips from data.binance.vision) -> one parquet per symbol."""
import io
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent / "data"
D.mkdir(exist_ok=True)
sym = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
tf = sys.argv[2] if len(sys.argv) > 2 else "5m"
frames = []
for y in range(2020, 2027):
    for mth in range(1, 13):
        if (y, mth) > (2026, 9):
            break
        url = f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/{tf}/{sym}-{tf}-{y}-{mth:02d}.zip"
        try:
            raw = urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError:
            continue
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            with z.open(z.namelist()[0]) as f:
                df = pd.read_csv(f, header=None, usecols=range(6))
        if not str(df.iloc[0, 0]).isdigit():
            df = df.iloc[1:]
        df.columns = ["t", "o", "h", "l", "c", "v"]
        frames.append(df.astype(float))
d = pd.concat(frames).drop_duplicates("t").sort_values("t").reset_index(drop=True)
d["t"] = d["t"].astype("int64")
d.to_parquet(D / f"{sym}_{tf}.parquet")
print(sym, len(d), pd.to_datetime(d.t.iloc[0], unit="ms"), pd.to_datetime(d.t.iloc[-1], unit="ms"))

