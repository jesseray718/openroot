#!/data/data/com.termux/files/usr/bin/bash
set -uo pipefail
MODE="${MODE:-dry}"
TS=$(date -u +%Y%m%dT%H%M%SZ)
Q=~/quarantine/sweep-$TS
A=~/attic-repos/strays-$TS

echo "sweep MODE=$MODE TS=$TS"
mkdir -p "$Q" "$A"

# 1. zero-byte paste fragments (unambiguous junk)
ZERO=$(find ~ -maxdepth 1 -type f -size 0 2>/dev/null)
echo "== zero-byte fragments =="
echo "$ZERO"

# 2. oversized stale dumps >1MB in home
BIG=$(find ~ -maxdepth 1 -type f -size +1M 2>/dev/null)
echo "== home files >1MB =="
ls -lh $BIG 2>/dev/null | awk '{print $5, $NF}'

# 3. identical-tree dupes (stability-fix pair, stage patch pairs)
echo "== likely twins (same size, same day) =="
find ~ -maxdepth 1 -type f -name "*.py" -newer ~/whitepaper_v14.txt -size +3k 2>/dev/null | head -8

if [ "$MODE" != "live" ]; then
  echo "DRY COMPLETE — nothing moved. Inspect, then MODE=live."
  exit 0
fi

# live: quarantine zeros and stale trees; attic the one-off scripts
echo "$ZERO" | while read -r f; do [ -f "$f" ] && mv "$f" "$Q/"; done
for f in tree_output.txt tree_snapshot_20261201T234942.txt tree_snapshot_20261201T234857.txt; do
  [ -f ~/"$f" ] && mv ~/"$f" "$A/"
done
echo "RECEIPT: quarantined=$(ls "$Q" | wc -l) atticked=$(ls "$A" | wc -l)"
echo "freed_target_list_saved: $Q/manifest.txt"
find "$Q" "$A" -type f > "$Q/manifest.txt"
df -h ~ | tail -1
