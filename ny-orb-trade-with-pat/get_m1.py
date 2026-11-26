"""FXCM public 1-minute archive -> 5-minute BID candles (UTC) + spread, 2016-01 -> 2026-10.
python get_m1.py [PAIRS...]  -> data/<SYM>_5m.parquet"""
import gzip
import io
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent / "data"
RAW = D / "m1_raw"
RAW.mkdir(parents=True, exist_ok=True)
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "GBPJPY"]
WEEKS = [(y, w) for y in range(2016, 2027) for w in range(1, 54)]


def week(sym, y, w):
    f = RAW / f"{sym}_{y}_{w:02d}.csv.gz"
    if not f.exists():
        url = f"https://candledata.fxcorporate.com/m1/{sym}/{y}/{w}.csv.gz"
        for attempt in range(6):
            try:
                raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                                             timeout=60).read()
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 404):
                    f.write_bytes(b"")
                    return None
                time.sleep(3 + 3 * attempt)
            except OSError:
                time.sleep(3 + 3 * attempt)
        else:
            raise RuntimeError(f"{sym} {y}w{w} failed")
        f.write_bytes(raw)
    raw = f.read_bytes()
    if not raw:
        return None
    return pd.read_csv(io.BytesIO(gzip.decompress(raw)))


def pair(sym):
    with ThreadPoolExecutor(8) as ex:
        fr = [x for x in ex.map(lambda yw: week(sym, *yw), WEEKS) if x is not None and len(x)]
    d = pd.concat(fr)
    d["t"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    d = d.drop_duplicates("t").set_index("t").sort_index()
    d = d[d.index < "2026-11-01"]
    d["sp"] = d.AskClose - d.BidClose
    r = d.resample("5min", label="left", closed="left")
    out = pd.DataFrame({"o": r.BidOpen.first(), "h": r.BidHigh.max(), "l": r.BidLow.min(), "c": r.BidClose.last(),
                        "spread": r.sp.median()}).dropna(subset=["o"])
    out.to_parquet(D / f"{sym}_5m.parquet")
    sp = (out.spread / out.c).median() * 100
    return f"{sym} {len(out)} 5m bars {out.index[0]} -> {out.index[-1]} | median spread {sp:.4f}% of price"


if __name__ == "__main__":
    for r in map(pair, sys.argv[1:] or PAIRS):
        print(r, flush=True)
