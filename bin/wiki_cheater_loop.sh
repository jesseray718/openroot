#!/usr/bin/env bash
set -euo pipefail
HOME="${HOME:-$PWD}"
BIN="$HOME/openroot/bin"
POD="$HOME/openroot/pods/wiki_cheater/wikipedia_cheater.pod.sqlite3"
LOOP_DIR="${LOOP:-$HOME/openroot-loop}"
ZIM=$(ls -t "$HOME/zim"/wikipedia_en_all_*.zim 2>/dev/null | head -n 1 || true)

echo "=== 1. gap check (bots_v1 + gap_loop_v1) ==="
if [ -f "$BIN/bots_v1.py" ]; then
  python3 "$BIN/bots_v1.py" selftest | tail -n 3 || true
  python3 "$BIN/bots_v1.py" exam | tail -n 8 || true
fi
if [ -f "$HOME/gap_loop_v1.py" ]; then
  python3 "$HOME/gap_loop_v1.py" eval --view recall 2>/dev/null | tail -n 6 || true
fi

echo "=== 2. build/update cheater pod & dedup mistake signatures ==="
python3 "$BIN/build_wiki_cheater_pod.py" \
  --pod "$POD" \
  --zim "${ZIM:-}" \
  --exam "$LOOP_DIR/exam.json" \
  --queue-db "$HOME/openroot/state/crew/task_queue.sqlite" \
  --chain "$LOOP_DIR/bot_chain.jsonl" \
  --max-per-seed 2

echo "=== 3. verify hash chain ==="
if [ -f "$BIN/bots_v1.py" ]; then
  python3 "$BIN/bots_v1.py" verify-chain || true
fi
echo "=== done ==="
