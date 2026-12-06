#!/usr/bin/env bash
# session_backup_v1.sh — tar snapshot of scripts/manifests/ledgers/new pods with
# sha256 manifest receipt. Backup target: ~/openroot/backups (create if absent).
# Payload-never-in-git doctrine: this is the out-of-git restore point.
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
DEST="$OPENROOT/backups"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
ARCHIVE="$DEST/openroot-session-$STAMP.tgz"
MANIFEST="$DEST/openroot-session-$STAMP.sha256manifest"

BACKUP_LIST=(
  "bin"
  "pods/flood_roots.manifest"
  "pods/reticulum-lxmf-sealedbundles-v1.pod.sqlite3"
  "ledger/conductor_receipts.jsonl"
  "ledger/query_pathways.jsonl"
)

export MODE OPENROOT DEST ARCHIVE MANIFEST STAMP

if [ "$MODE" = "dry" ]; then
  echo "MODE=dry"
  echo "ARCHIVE=$ARCHIVE"
  for item in "${BACKUP_LIST[@]}"; do
    if [ -e "$OPENROOT/$item" ]; then echo "  OK  $item"; else echo "  MISSING $item"; fi
  done
  echo "DRY-RUN OK — rerun with MODE=live to write the archive"
  exit 0
fi

mkdir -p "$DEST"
cd "$OPENROOT"

# build the file list (bin is recursive; single items as-is)
ITEMS=()
for item in "${BACKUP_LIST[@]}"; do
  [ -e "$item" ] && ITEMS+=("$item")
done

tar -czf "$ARCHIVE" "${ITEMS[@]}"

# per-file sha256 manifest inside the archive for restore verification
find "${ITEMS[@]}" -type f -exec sha256sum {} \; | sort -k2 > "$MANIFEST"

ARCHIVE_SHA=$(sha256sum "$ARCHIVE" | cut -d' ' -f1)
FILES_N=$(wc -l < "$MANIFEST" | tr -d ' ')
BYTES=$(du -h "$ARCHIVE" | cut -f1)

# gzip integrity gate — same check used on the consolidation-backups
gzip -t "$ARCHIVE" && TAR_OK=yes || TAR_OK=no

# receipt appended to the backup log
printf '%s archive=%s bytes=%s files=%s archive_sha256=%s gzip_check=%s\n' \
  "$STAMP" "$ARCHIVE" "$BYTES" "$FILES_N" "$ARCHIVE_SHA" "$TAR_OK" \
  >> "$DEST/backup_log.txt"

echo "ARCHIVE=$ARCHIVE"
echo "MANIFEST=$MANIFEST"
echo "FILES=$FILES_N BYTES=$BYTES GZIP_CHECK=$TAR_OK"
echo "ARCHIVE_SHA256=$ARCHIVE_SHA"
echo "SESSION_BACKUP_COMPLETE"
