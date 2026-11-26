"""Dukascopy 1-minute BID candles (per-day .bi5), slow + polite, resumable -> data/<OUT>_5m.parquet.
python get_duka.py USATECHIDXUSD NAS100 2023-01-01 2026-10-31"""
import lzma
import struct
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent / "data"
SRC, OUT, A, B = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
RAW = D / "duka_raw" / SRC
RAW.mkdir(parents=True, exist_ok=True)


def fetch(day):
    f = RAW / f"{day:%Y%m%d}.bi5"
    if f.exists():
        return f.read_bytes()
    url = f"https://datafeed.dukascopy.com/datafeed/{SRC}/{day.year}/{day.month - 1:02d}/{day.day:02d}/BID_candles_min_1.bi5"
    for attempt in range(12):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
            f.write_bytes(raw)
            time.sleep(1.0)
            return raw
        except urllib.error.HTTPError as e:
            if e.code == 404:
                f.write_bytes(b"")
                return b""
            time.sleep(min(300, 15 * (attempt + 1)))
        except OSError:
            time.sleep(min(300, 15 * (attempt + 1)))
    print("gave up", day, flush=True)
    return None


rows = []
days = [d for d in pd.date_range(A, B, freq="D") if d.weekday() < 5]
for n, day in enumerate(days):
    raw = fetch(day)
    if not raw:
        continue
    b = lzma.decompress(raw)
    for k in range(len(b) // 24):
        t, o, c, lo, hi, v = struct.unpack(">IIIIIf", b[k * 24:(k + 1) * 24])
        rows.append((day + pd.Timedelta(seconds=t), o, hi, lo, c))
    if n % 50 == 0:
        print(f"{SRC} {day.date()} {n}/{len(days)}", flush=True)

df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"]).set_index("t").sort_index()
# Dukascopy stores prices as integers; scale so the median matches a sane price level
scale = 1000.0
df = df / scale
r = df.resample("5min", label="left", closed="left")
out = pd.DataFrame({"o": r.o.first(), "h": r.h.max(), "l": r.l.min(), "c": r.c.last()}).dropna()
out["spread"] = 0.0
out.to_parquet(D / f"{OUT}_5m.parquet")
print(OUT, len(out), out.index[0], out.index[-1], "median close", out.c.median(), flush=True)
