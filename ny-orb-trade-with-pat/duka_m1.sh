#!/bin/bash
# Polite Dukascopy 1-minute per-day fetch for the ORB audit. Resumable. Low priority.
OUT=./duka_m1
for pass in 1 2 3 4 5; do
  missing=0
  for s in USATECHIDXUSD XAUUSD; do
    mkdir -p "$OUT/$s"
    d=2023-01-02
    while [ "$d" \< 2026-11-01 ]; do
      dow=$(date -d "$d" +%u)
      if [ "$dow" -le 5 ]; then
        f="$OUT/$s/$(date -d "$d" +%Y%m%d).bi5"
        if [ ! -e "$f" ]; then
          y=$(date -d "$d" +%Y); m=$(( $(date -d "$d" +%-m) - 1 )); dd=$(date -d "$d" +%d)
          code=$(curl -s -A "Mozilla/5.0" -o "$f.tmp" -w "%{http_code}" --max-time 60 \
            "https://datafeed.dukascopy.com/datafeed/$s/$y/$(printf %02d $m)/$dd/BID_candles_min_1.bi5")
          if [ "$code" = "200" ]; then mv "$f.tmp" "$f"
          elif [ "$code" = "404" ]; then : > "$f"; rm -f "$f.tmp"
          else rm -f "$f.tmp"; missing=$((missing+1)); sleep 20; fi
          sleep 1.5
        fi
      fi
      d=$(date -d "$d + 1 day" +%F)
    done
  done
  echo "pass $pass missing $missing"
  [ "$missing" -eq 0 ] && break
  sleep 120
done
echo DONE