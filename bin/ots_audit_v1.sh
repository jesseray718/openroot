#!/usr/bin/env bash
# ots_audit_v1.sh — verify all OpenTimestamps receipts in ledger/receipts/ots
set -u

OPENROOT="${OPENROOT:-$HOME/openroot}"
OTS_DIR="$OPENROOT/ledger/receipts/ots"
LOG="$HOME/ads_verify/verify_receipts.log"

OTS_BIN="$(command -v ots || true)"
if [ -z "$OTS_BIN" ]; then
  for p in "$HOME/.local/bin/ots" /usr/local/bin/ots; do
    [ -x "$p" ] && OTS_BIN="$p" && break
  done
fi
if [ -z "$OTS_BIN" ]; then
  echo "FAIL: ots CLI not found. Install with: pipx install opentimestamps-client"
  exit 1
fi
echo "Using ots at: $OTS_BIN"

mkdir -p "$(dirname "$LOG")"
CONFIRMED=0; PENDING=0; FAILED=0

cd "$OTS_DIR" || { echo "FAIL: no $OTS_DIR"; exit 1; }

shopt -s nullglob
FILES=(*.ots)
if [ ${#FILES[@]} -eq 0 ]; then
  echo "NO .ots RECEIPTS FOUND in $OTS_DIR"
  exit 1
fi

for f in "${FILES[@]}"; do
  OUT="$("$OTS_BIN" verify "$f" 2>&1)"
  if echo "$OUT" | grep -q "Success! Bitcoin attests data existed as of"; then
    TS="$(echo "$OUT" | grep -o 'as of .*')"
    echo "OK       $f  $TS"
    echo "$(date -u +%FT%TZ) OTS_OK $f $TS" >> "$LOG"
    CONFIRMED=$((CONFIRMED+1))
  elif echo "$OUT" | grep -qi "Pending"; then
    echo "PENDING  $f  (anchor not in a Bitcoin block yet)"
    PENDING=$((PENDING+1))
  else
    echo "FAIL     $f"
    echo "$OUT" | head -3 | sed 's/^/         /'
    echo "$(date -u +%FT%TZ) OTS_FAIL $f :: $OUT" >> "$LOG"
    FAILED=$((FAILED+1))
  fi
done

echo
echo "=== SUMMARY: $CONFIRMED confirmed / $PENDING pending / $FAILED failed ==="
echo "$(date -u +%FT%TZ) OTS_AUDIT confirmed=$CONFIRMED pending=$PENDING failed=$FAILED host=$(hostname)" >> "$LOG"

printf '\n## %s - OTS audit\n- dir: %s\n- confirmed: %s, pending: %s, failed: %s\n- log: %s\n' \
  "$(date -u +%FT%TZ)" "$OTS_DIR" "$CONFIRMED" "$PENDING" "$FAILED" "$LOG" >> "$OPENROOT/WORK_LOG.md"
echo "Worklog receipt appended."
