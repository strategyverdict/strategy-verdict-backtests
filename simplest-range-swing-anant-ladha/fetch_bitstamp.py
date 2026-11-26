#!/usr/bin/env python3
"""Download Bitstamp BTCUSD 15-minute OHLC (public API, no key) — same symbol/exchange as the video (BITSTAMP:BTCUSD).
Usage: python3 fetch_bitstamp.py [start=2020-01-01]  -> data/btcusd_15m.csv (UTC open time, o,h,l,c,v)"""
import csv
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data" / "btcusd_15m.csv"
STEP = 900
start = int(datetime.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else "2020-01-01").replace(tzinfo=timezone.utc).timestamp())
OUT.parent.mkdir(exist_ok=True)
rows = {}
if OUT.exists():
    with open(OUT) as f:
        for r in csv.DictReader(f):
            rows[int(r["ts"])] = r
    start = max(start, max(rows) + STEP) if rows else start
now = int(time.time())
t = start
while t < now - STEP:
    url = f"https://www.bitstamp.net/api/v2/ohlc/btcusd/?step={STEP}&limit=1000&start={t}"
    for attempt in range(6):
        try:
            data = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=30))
            break
        except Exception as e:
            time.sleep(2 * (attempt + 1))
    else:
        raise SystemExit(f"failed at {t}")
    bars = data["data"]["ohlc"]
    if not bars:
        t += 1000 * STEP
        continue
    for b in bars:
        ts = int(b["timestamp"])
        if ts + STEP <= now:                       # only closed candles
            rows[ts] = {"ts": ts, "o": b["open"], "h": b["high"], "l": b["low"], "c": b["close"], "v": b["volume"]}
    t = int(bars[-1]["timestamp"]) + STEP
    time.sleep(0.25)
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["ts", "o", "h", "l", "c", "v"])
    w.writeheader()
    for ts in sorted(rows):
        w.writerow(rows[ts])
ks = sorted(rows)
print(f"{len(ks)} bars  {datetime.fromtimestamp(ks[0], timezone.utc)} -> {datetime.fromtimestamp(ks[-1], timezone.utc)}")
gaps = sum(1 for a, b in zip(ks, ks[1:]) if b - a != STEP)
print("gaps:", gaps)
