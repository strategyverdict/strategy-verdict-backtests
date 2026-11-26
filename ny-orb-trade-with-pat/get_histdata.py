"""HistData.com free ASCII M1 (EST, no DST) -> data/<OUT>_5m.parquet.  python get_histdata.py NSXUSD NAS100 2019 2026"""
import io
import re
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

D = Path(__file__).resolve().parent / "data"
SYM, OUT, Y0, Y1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
RAW = D / "histdata_raw" / SYM
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}


def get(year, month=None):
    tag = f"{year}" + (f"{month:02d}" if month else "")
    f = RAW / f"{tag}.zip"
    if f.exists():
        return f.read_bytes()
    page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{SYM.lower()}/{year}" + (f"/{month}" if month else "")
    s = requests.Session()
    html = s.get(page, headers=UA, timeout=60).text
    tk = re.search(r'id="tk" value="([^"]+)"', html)
    if not tk:
        return None
    form = dict(tk=tk.group(1), date=str(year), datemonth=tag, platform="ASCII", timeframe="M1", fxpair=SYM)
    r = s.post("https://www.histdata.com/get.php", data=form, headers={**UA, "Referer": page}, timeout=180)
    if r.content[:2] != b"PK":
        return None
    f.write_bytes(r.content)
    time.sleep(2)
    return r.content


frames = []
for y in range(Y0, Y1 + 1):
    blobs = [get(y)]
    if blobs[0] is None:                      # current year comes as monthly files
        blobs = [get(y, m) for m in range(1, 13)]
    for b in blobs:
        if not b:
            continue
        z = zipfile.ZipFile(io.BytesIO(b))
        name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
        df = pd.read_csv(z.open(name), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"])
        frames.append(df)
    print(SYM, y, sum(len(f) for f in frames), flush=True)

d = pd.concat(frames)
# HistData timestamps are New York local time WITH daylight saving (verified vs Dukascopy 9 Nov 2026) -> UTC
d["t"] = (pd.to_datetime(d.t, format="%Y%m%d %H%M%S").dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
          .dt.tz_convert("UTC").dt.tz_localize(None))
d = d.dropna(subset=["t"])
d = d.drop_duplicates("t").set_index("t").sort_index()
r = d.resample("5min", label="left", closed="left")
out = pd.DataFrame({"o": r.o.first(), "h": r.h.max(), "l": r.l.min(), "c": r.c.last()}).dropna()
out["spread"] = 0.0
out.to_parquet(D / f"{OUT}_5m.parquet")
print(OUT, len(out), out.index[0], out.index[-1], "median", round(out.c.median(), 2), flush=True)
