#!/usr/bin/env bash
# ots_audit_v2.sh — match detached .ots receipts to their sha256-named payloads
set -u

OPENROOT="${OPENROOT:-$HOME/openroot}"
OTS_DIR="$OPENROOT/ledger/receipts/ots"
LOG="$HOME/ads_verify/verify_receipts.log"
OTS_BIN="$HOME/.local/bin/ots"
command -v ots >/dev/null && OTS_BIN="$(command -v ots)"

CONFIRMED=0; PENDING=0; FAILED=0; NOFILE=0

# index every file under openroot by sha256 (once)
echo "Indexing payloads under $OPENROOT (may take a minute)..."
IDX="$(mktemp)"
find "$OPENROOT" -type f ! -name '*.ots' -size -20M 2>/dev/null | while read -r p; do
  h="$(sha256sum "$p" | cut -d' ' -f1)"
  echo "$h  $p"
done > "$IDX"
echo "Indexed $(wc -l < "$IDX") files."

cd "$OTS_DIR" || exit 1
shopt -s nullglob
for f in *.ots; do
  WANT="${f%.ots}"
  TARGET="$(awk -v w="$WANT" '$1==w{print $2; exit}' "$IDX")"
  if [ -z "$TARGET" ]; then
    echo "NOFILE   $f  (no matching payload found)"
    echo "$(date -u +%FT%TZ) OTS_NOFILE $f" >> "$LOG"
    NOFILE=$((NOFILE+1))
    continue
  fi
  OUT="$("$OTS_BIN" verify "$TARGET" "$f" 2>&1)"
  if echo "$OUT" | grep -q "Success! Bitcoin attests data existed as of"; then
    TS="$(echo "$OUT" | grep -o 'as of .*')"
    echo "OK       $f -> $TARGET  $TS"
    echo "$(date -u +%FT%TZ) OTS_OK $f target=$TARGET $TS" >> "$LOG"
    CONFIRMED=$((CONFIRMED+1))
  elif echo "$OUT" | grep -qi "Pending"; then
    echo "PENDING  $f -> $TARGET"
    PENDING=$((PENDING+1))
  else
    echo "FAIL     $f -> $TARGET"
    echo "$OUT" | head -3 | sed 's/^/         /'
    echo "$(date -u +%FT%TZ) OTS_FAIL $f :: $OUT" >> "$LOG"
    FAILED=$((FAILED+1))
  fi
done

echo
echo "=== SUMMARY: $CONFIRMED confirmed / $PENDING pending / $FAILED failed / $NOFILE no-payload ==="
echo "$(date -u +%FT%TZ) OTS_AUDIT_V2 ok=$CONFIRMED pend=$PENDING fail=$FAILED nofile=$NOFILE" >> "$LOG"
rm -f "$IDX"
