#!/usr/bin/env bash
# safe_metered_cycle.sh — gate the producer: ollama health x3 backoff + 50min spacing.
set -euo pipefail
STAMP=/home/jesse/openroot/logs/.last_cycle_epoch
NOW=$(date +%s)
if [ -f "$STAMP" ]; then
    AGE=$(( NOW - $(cat "$STAMP") ))
    if [ "$AGE" -lt 3000 ]; then
        echo "[skip] last cycle ${AGE}s ago (<50min)"; exit 0
    fi
fi
for i in 1 2 3; do
    curl -s --max-time 5 localhost:11434/api/tags >/dev/null && { HEALTHY=1; break; }
    echo "[retry] ollama down, backoff $((2**i))s"; sleep $((2**i)); HEALTHY=0
done
[ "${HEALTHY:-0}" -eq 1 ] || { echo "[FAIL] ollama unreachable"; exit 1; }
bash /home/jesse/openroot/sessions/popw_rapl_ots.sh
date +%s > "$STAMP"
