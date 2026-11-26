#!/usr/bin/env python3
"""ETHUSDT / SOLUSDT perp 4h candles + funding from Binance's official archive (data.binance.vision) + fapi for the tail.
python3 fetch_alt.py ETHUSDT SOLUSDT
-> data/binance_<sym>_perp_4h.csv (ts,o,h,l,c,v; from 2020-01-01 or listing) and data/funding_<SYM>.csv (ts,rate; hour-rounded
   exactly like bt.funding). Only closed candles (closeTime < Binance server time)."""
import csv
import io
import json
import sys
import time
import urllib.request
import zipfile

from bt import HERE

D = HERE / "data"
H4 = 4 * 3600
START = 1577836800        # 2020-01-01, same first candle as the BTC file


def get(url, binary=False):
    for a in range(6):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=60).read()
            return raw if binary else json.loads(raw)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (a + 1))
        except Exception:
            time.sleep(2 * (a + 1))
    raise SystemExit("failed " + url)


def months():
    return [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13) if "2019-12" <= f"{y}-{m:02d}" <= "2026-09"]


def fetch(sym):
    server = get("https://fapi.binance.com/fapi/v1/time")["serverTime"] / 1000
    rows = {}
    for m in months():
        raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/4h/{sym}-4h-{m}.zip", binary=True)
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                if r and r[0][:1].isdigit() and int(r[0]) // 1000 >= START:
                    rows[int(r[0]) // 1000] = (int(r[0]) // 1000, *map(float, r[1:6]))
    t = max(rows) + H4
    while True:
        data = get(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=4h&startTime={t * 1000}&limit=1500")
        new = [r for r in data if int(r[6]) / 1000 < server]
        for r in new:
            rows[int(r[0]) // 1000] = (int(r[0]) // 1000, *map(float, r[1:6]))
        if len(data) < 1500:
            break
        t = int(data[-1][0]) // 1000 + H4
    ts = sorted(rows)
    for a, b in [(a, b) for a, b in zip(ts, ts[1:]) if b - a != H4]:     # archive holes -> fill from the REST API
        for r in get(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=4h&startTime={(a + H4) * 1000}"
                     f"&endTime={(b - 1) * 1000}&limit=1500"):
            rows[int(r[0]) // 1000] = (int(r[0]) // 1000, *map(float, r[1:6]))
    ts = sorted(rows)
    gaps = [(a, b) for a, b in zip(ts, ts[1:]) if b - a != H4]
    with open(D / f"binance_{sym.lower()}_perp_4h.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts", "o", "h", "l", "c", "v"])
        w.writerows(rows[k] for k in ts)
    fund = {}
    for m in months():
        raw = get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{m}.zip", binary=True)
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                if r and r[0][:1].isdigit():
                    fund[(int(r[0]) // 1000 + 1800) // 3600 * 3600] = float(r[-1])
    st = (max(fund) + 3600) * 1000
    while True:
        data = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&startTime={st}&limit=1000")
        for r in data:
            fund[(int(r["fundingTime"]) // 1000 + 1800) // 3600 * 3600] = float(r["fundingRate"])
        if len(data) < 1000:
            break
        st = int(data[-1]["fundingTime"]) + 1
    with open(D / f"funding_{sym}.csv", "w", newline="") as f:
        csv.writer(f).writerows(sorted(fund.items()))
    print(f"{sym}: {len(ts)} candles {time.strftime('%Y-%m-%d', time.gmtime(ts[0]))} -> "
          f"{time.strftime('%Y-%m-%d %H:%M', time.gmtime(ts[-1]))} | gaps {len(gaps)} {gaps[:3]} | funding {len(fund)} "
          f"-> {time.strftime('%Y-%m-%d %H:%M', time.gmtime(max(fund)))}")


if __name__ == "__main__":
    for s in sys.argv[1:] or ["ETHUSDT", "SOLUSDT"]:
        fetch(s)
