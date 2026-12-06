#!/usr/bin/env bash
set -u
# usb dedupe review tool: status | report | missing | verify | all
MODE="${1:-all}"
USB=/mnt/sdb1
REC="$HOME/usb-recovery/01FC-BB8C-20261026T101906-1720175/files"
MIG="$HOME/usb_migration/usb_contents"

status() {
  echo "== usb session/process"
  tmux ls | grep "^usb:" || echo "(gone)"
  pgrep -af openroot_usb_flow_v1.sh || echo "(not running)"
  echo "== log tail"
  tail -n 5 ~/usb_dedupe.log
  echo "== log lines"; wc -l < ~/usb_dedupe.log
}

report() {
  grep -Ei "would|duplicate|report|done|complete|unique|save" ~/usb_dedupe.log | tail -40
}

missing() {
  T=$(mktemp -d)
  find "$USB" -type f -printf "%P\n" 2>/dev/null | LC_ALL=C sort > "$T/usb.list"
  find "$REC" -type f -printf "%P\n" 2>/dev/null | LC_ALL=C sort > "$T/rec.list"
  find "$MIG" -type f -printf "%P\n" 2>/dev/null | LC_ALL=C sort > "$T/mig.list"
  echo "-- counts:"; wc -l "$T/usb.list" "$T/rec.list" "$T/mig.list"
  comm -23 "$T/usb.list" "$T/rec.list" > "$T/miss_rec"
  comm -23 "$T/usb.list" "$T/mig.list" > "$T/miss_mig"
  echo "missing from rec: $(wc -l < "$T/miss_rec")"
  echo "missing from mig: $(wc -l < "$T/miss_mig")"
  echo "-- missing from BOTH (first 60):"
  comm -12 "$T/miss_rec" "$T/miss_mig" | head -60
  cp "$T/miss_rec" "$HOME/openroot/receipts/usb_missing_rec_$(date -u +%Y%m%dT%H%M%SZ).list" 2>/dev/null
  cp "$T/miss_mig" "$HOME/openroot/receipts/usb_missing_mig_$(date -u +%Y%m%dT%H%M%SZ).list" 2>/dev/null
  rm -rf "$T"
}

verify() {
  for f in "$USB"/openroot-backup/20261015T101846Z/ledgers/hash_manifest_optiplex.db "$USB"/openroot-backup/20261015T101846Z/ledgers/hash_manifest_optiplex_smoke.db; do
    echo "-- $f"
    sqlite3 -readonly "$f" "PRAGMA integrity_check;" 2>&1 | head -3
  done
  echo "-- gz test on 20 largest tarballs on stick"
  find "$USB" -xdev \( -name "*.tar.gz" -o -name "*.tgz" \) -printf "%s %p\n" 2>/dev/null | sort -rn | head -20 | cut -d" " -f2- |
  while read -r g; do gzip -t "$g" 2>/dev/null && echo "GZ OK $g" || echo "GZ FAIL $g"; done
}

case "$MODE" in
  status) status ;;
  report) report ;;
  missing) missing ;;
  verify) verify ;;
  all) status; echo; report; echo; missing; echo; verify ;;
  *) echo "usage: $0 [status|report|missing|verify|all]" ;;
esac
