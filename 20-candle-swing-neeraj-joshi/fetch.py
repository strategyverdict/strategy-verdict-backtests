#!/usr/bin/env python3
"""BTC 4h candles from two official sources:
  data/binance_btcusdt_perp_4h.csv  - Binance USDT-M perpetual (where a futures trader would actually trade), 2019-09 ->
  data/bitstamp_btcusd_4h.csv       - Bitstamp BTCUSD spot (cross-check; long history), 2015 ->
Columns: ts (UTC open, seconds), o, h, l, c, v. Only closed candles."""
import csv
import io
import json
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE / "data"
D.mkdir(exist_ok=True)
H4 = 4 * 3600


def get(url):
    for a in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=60).read()
        except Exception:
            time.sleep(2 * (a + 1))
    raise SystemExit("failed " + url)


def save(name, rows):
    with open(D / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts", "o", "h", "l", "c", "v"])
        w.writerows(sorted(rows.values()))
    print(name, len(rows), datetime.fromtimestamp(min(rows), timezone.utc), "->", datetime.fromtimestamp(max(rows), timezone.utc))


now = int(time.time())
# Binance perp: monthly archive + REST for the current month
rows = {}
months = [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13) if "2019-09" <= f"{y}-{m:02d}" <= "2026-09"]
for m in months:
    try:
        raw = urllib.request.urlopen(f"https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/4h/BTCUSDT-4h-{m}.zip",
                                     timeout=60).read()
    except Exception:
        continue
    for r in csv.reader(io.TextIOWrapper(zipfile.ZipFile(io.BytesIO(raw)).open(zipfile.ZipFile(io.BytesIO(raw)).namelist()[0]))):
        if r and r[0][:1].isdigit():
            t = int(r[0]) // 1000
            rows[t] = (t, *map(float, r[1:6]))
t = max(rows) + H4
while t < now - H4:
    data = json.loads(get(f"https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=4h&startTime={t * 1000}&limit=1500"))
    if not data:
        break
    for r in data:
        ts = int(r[0]) // 1000
        if ts + H4 <= now:
            rows[ts] = (ts, *map(float, r[1:6]))
    t = int(data[-1][0]) // 1000 + H4
save("binance_btcusdt_perp_4h.csv", rows)

# Bitstamp spot 4h (step 14400)
rows = {}
t = int(datetime(2015, 1, 1, tzinfo=timezone.utc).timestamp())
while t < now - H4:
    data = json.loads(get(f"https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=14400&limit=1000&start={t}"))["data"]["ohlc"]
    if not data:
        t += 1000 * H4
        continue
    for b in data:
        ts = int(b["timestamp"])
        if ts + H4 <= now:
            rows[ts] = (ts, float(b["open"]), float(b["high"]), float(b["low"]), float(b["close"]), float(b["volume"]))
    t = int(data[-1]["timestamp"]) + H4
save("bitstamp_btcusd_4h.csv", rows)
