#!/bin/bash
cd "$(dirname "$0")/data/m1"
for y in 2020 2021 2022 2023 2024 2025 2026; do for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  f="BTCUSDT-1m-$y-$m.zip"; [ -s "$f" ] && continue
  curl -sf -o "$f" "https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1m/$f" || rm -f "$f"
done; done
# current month daily files
for d in $(seq -w 1 18); do f="BTCUSDT-1m-2026-10-$d.zip"; [ -s "$f" ] && continue; curl -sf -o "$f" "https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/1m/$f" || rm -f "$f"; done
ls | wc -l
