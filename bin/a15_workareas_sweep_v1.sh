#!/data/data/com.termux/files/usr/bin/bash
set -uo pipefail
MODE="${MODE:-dry}"
TS=$(date -u +%Y%m%dT%H%M%SZ)
Q=~/quarantine/workareas-$TS

echo "workareas sweep MODE=$MODE TS=$TS"
mkdir -p "$Q"

echo "== what is inside backups/ (top 10) =="
du -sh ~/openroot/workareas/backups/* 2>/dev/null | sort -rh | head -10
echo "== what is inside release/ and storage_overhaul_buffer/ =="
du -sh ~/openroot/workareas/release/* 2>/dev/null | sort -rh | head -5
du -sh ~/openroot/workareas/storage_overhaul_buffer/* 2>/dev/null | sort -rh | head -5

# candidates: pre-Dec-1 dirs, EXCLUDING the three named above until inspected
CAND=$(find ~/openroot/workareas -maxdepth 1 -mindepth 1 -type d \
  ! -newermt "2026-12-01" \
  ! -name backups ! -name release ! -name storage_overhaul_buffer 2>/dev/null)
echo "== candidates to move =="
du -sh $CAND 2>/dev/null

if [ "$MODE" != "live" ]; then
  echo "DRY COMPLETE — nothing moved. Inspect, then MODE=live."
  exit 0
fi

echo "$CAND" | while read -r d; do [ -d "$d" ] && mv "$d" "$Q/"; done
echo "RECEIPT: moved=$(ls "$Q" | wc -l) dirs to $Q"
find "$Q" -type f > "$Q/manifest.txt"
df -h ~ | tail -1
