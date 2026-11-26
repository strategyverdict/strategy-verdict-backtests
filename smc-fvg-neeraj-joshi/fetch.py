#!/usr/bin/env python3
"""BTC candles for the SMC (BOS/CHoCH + FVG) audit, from official exchange sources:
  data/binance_btcusdt_perp_{1h,4h}.csv - Binance USDT-M perpetual, 2020-01 -> now (closed candles only)
  data/binance_btcusdt_perp_1m/...      - not stored; 1m only fetched on demand for intrabar checks
  data/funding.csv                      - Binance BTCUSDT funding (ts, rate), refreshed to now
Columns: ts (UTC open, seconds), o, h, l, c, v."""
import csv
import io
import json
import sys
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE / "data"
D.mkdir(exist_ok=True)
SEC = {"1h": 3600, "4h": 4 * 3600}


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


def klines(sym, iv):
    now, step, rows = int(time.time()), SEC[iv], {}
    months = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-09"]
    for m in months:
        try:
            raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/{iv}/{sym}-{iv}-{m}.zip")
        except SystemExit:
            continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if r and r[0][:1].isdigit():
                t = int(r[0]) // 1000
                rows[t] = (t, *map(float, r[1:6]))
    t = max(rows) + step
    while t < now - step:
        data = json.loads(get(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval={iv}&startTime={t * 1000}&limit=1500"))
        if not data:
            break
        for r in data:
            ts = int(r[0]) // 1000
            if ts + step <= now:
                rows[ts] = (ts, *map(float, r[1:6]))
        t = int(data[-1][0]) // 1000 + step
    # gaps check: every step present
    ts = sorted(rows)
    gaps = [(a, b) for a, b in zip(ts, ts[1:]) if b - a != step]
    print(f"{sym} {iv}: {len(gaps)} gaps", gaps[:5])
    save(f"binance_{sym.lower()}_perp_{iv}.csv", rows)


def funding(sym):
    rows, t = {}, int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()) * 1000
    while True:
        data = json.loads(get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&startTime={t}&limit=1000"))
        if not data:
            break
        for r in data:
            # settlement times are 00/08/16 UTC; round off the few-ms jitter
            ts = round(int(r["fundingTime"]) / 1000 / 3600) * 3600
            rows[ts] = float(r["fundingRate"])
        if len(data) < 1000:
            break
        t = int(data[-1]["fundingTime"]) + 1
    name = "funding.csv" if sym == "BTCUSDT" else f"funding_{sym}.csv"
    with open(D / name, "w", newline="") as f:
        csv.writer(f).writerows(sorted(rows.items()))
    print("funding", len(rows), datetime.fromtimestamp(max(rows), timezone.utc))


if __name__ == "__main__":
    sym = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
    for iv in ("1h", "4h"):
        klines(sym, iv)
    funding(sym)
