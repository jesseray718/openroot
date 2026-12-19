#!/usr/bin/env bash
set -uo pipefail
# Scans heart WORKLOG for NEW healer failure receipts, enqueues each unique one
# to its class (coder for llm_seat/supervisor/syncthing FAIL shapes, analyst for DISK PRESSURE).
# Idempotent via blake2b dedupe in the queue itself (SKIP already queued).
WORKLOG="$HOME/openroot/state/heart/WORKLOG.md"
TQ="python3 $HOME/openroot/bin/task_queue_v1.py"
STATE="$HOME/openroot/state/crew/intake.state"

TOUCHED=0
while IFS= read -r line; do
  case "$line" in
    *"NEEDS-HUMAN"*|*"FIX FAILED"*)
      CLS=coder
      ACC="fix verified by re-running cappass with the patch applied and a FIX OK receipt"
      ;;
    *"DISK PRESSURE"*)
      CLS=analyst
      ACC="human-reviewed disk plan; healer never deletes"
      ;;
    *) continue ;;
  esac
  # dedupe marker: hash of the receipt line
  MARK="$(printf '%s' "$line" | sha256sum | cut -c1-16)"
  grep -q "$MARK" "$STATE" 2>/dev/null && continue
  echo "$MARK" >> "$STATE"
  $TQ enqueue --class "$CLS" --origin "heart/WORKLOG autohealer receipt" \
    --accept "$ACC" --text "$line" >/dev/null && TOUCHED=$((TOUCHED+1))
done < "$WORKLOG"
echo "[INTAKE] enqueued $TOUCHED new tasks (idempotent against $(wc -l < "$STATE" 2>/dev/null || echo 0) seen receipts)"
$TQ stats
