#!/data/data/com.termux/files/usr/bin/bash
set -uo pipefail
MODE="${MODE:-dry}"
REMOTE="${REMOTE:-jesse@100.122.169.43}"
RDIR="~/openroot/offloads/a15-bigblobs"
TS=$(date -u +%Y%m%dT%H%M%SZ)
Q=~/quarantine/offload-$TS
mkdir -p "$Q"
stream_sha() { tar -C "$(dirname "$1")" -cf - "$(basename "$1")" | sha256sum | cut -d' ' -f1; }
transfer() {
  local src="$1" base dir L R
  base=$(basename "$src"); dir=$(dirname "$src")
  echo "-- offloading $base ($(du -sh "$src" | cut -f1))"
  L=$(stream_sha "$src")
  tar -C "$dir" -cf - "$base" | ssh "$REMOTE" "tar -C $RDIR -xf -" || { echo "TRANSFER FAILED: $base"; return 1; }
  R=$(ssh "$REMOTE" "tar -C $RDIR -cf - \"$base\" | sha256sum" | cut -d' ' -f1)
  if [ -n "$L" ] && [ "$L" = "$R" ]; then mv "$src" "$Q/"; echo "VERIFIED+MOVED: $base (${L:0:16})"
  else echo "HASH MISMATCH: $base — kept original"; return 1; fi
}
CANDS=(
  ~/openroot/workareas/backups/openroot_backup_20261123_220103.tar.gz
  ~/openroot/workareas/release/openroot_turing_toolkit_20261113T044828Z.tar.gz
  ~/openroot_census_20261117T194435Z
  ~/openroot_census_20261118T185939Z
  ~/j0_phone_extract
)
echo "tar-offload v2 MODE=$MODE TS=$TS"
for c in "${CANDS[@]}"; do [ -e "$c" ] && du -sh "$c"; done
[ "$MODE" != "live" ] && { echo "DRY COMPLETE"; exit 0; }
OK=0
for c in "${CANDS[@]}"; do [ -e "$c" ] || continue; transfer "$c" && OK=$((OK+1)); done
echo "RECEIPT: verified+moved=$OK/5 to $Q"
find "$Q" -type f > "$Q/manifest.txt"
df -h ~ | tail -1
