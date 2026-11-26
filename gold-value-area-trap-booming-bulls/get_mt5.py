"""READ-ONLY: export XAUUSD M1 + M5 history from an already-logged-in MT5 terminal (no orders are ever sent).
Usage: python get_mt5.py "<terminal64.exe>" <tag>   -> data/<tag>_XAUUSD_M1.parquet, _M5.parquet"""
import sys
from datetime import datetime
from pathlib import Path

import MetaTrader5 as mt5
import pandas as pd

path, tag = sys.argv[1], sys.argv[2]
out = Path(__file__).resolve().parent / "data"
out.mkdir(exist_ok=True)
if not mt5.initialize(path=path, timeout=60000):
    sys.exit(f"initialize failed: {mt5.last_error()}")
ai = mt5.account_info()
print("server:", ai.server if ai else None)
syms = [s.name for s in (mt5.symbols_get("*XAU*") or [])]
print("gold symbols:", syms)
sym = next((s for s in syms if s.upper().startswith("XAUUSD")), syms[0] if syms else None)
if not sym:
    sys.exit("no gold symbol")
mt5.symbol_select(sym, True)
info = mt5.symbol_info(sym)
print("using", sym, "digits", info.digits, "spread(points)", info.spread, "contract", info.trade_contract_size)
for tf, name in ((mt5.TIMEFRAME_M1, "M1"), (mt5.TIMEFRAME_M5, "M5")):
    frames, end = [], datetime.now()
    r = mt5.copy_rates_range(sym, tf, datetime(2015, 1, 1), end)
    if r is None or len(r) == 0:
        print(name, "range failed", mt5.last_error(), "- trying from_pos")
        r = mt5.copy_rates_from_pos(sym, tf, 0, 2_000_000)
    d = pd.DataFrame(r)
    d["time"] = pd.to_datetime(d.time, unit="s")
    d.to_parquet(out / f"{tag}_XAUUSD_{name}.parquet")
    print(name, len(d), d.time.min(), "->", d.time.max())
mt5.shutdown()
