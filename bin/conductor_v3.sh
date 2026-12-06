#!/usr/bin/env bash
# conductor_v3.sh — peer negotiation loop between 7B-class models.
# Models direct each other via DIRECTIVE lines; conductor referees only.
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
PEER_A="/opt/models/qwen2.5-coder-7b-instruct-q4_k_m.gguf"
PEER_B="/opt/models/llama3.1-8b-q4.gguf"
LLAMA_BIN="${LLAMA_BIN:-/opt/llama.cpp/build/bin/llama-cli}"
MIN_BM25=3.0
MAX_TOKENS=420
TIMEOUT_S=300
MAX_TURNS=6
TASK="${TASK:-default question}"
RUN="$OPENROOT/workareas/conductor-v3-$(date -u +%Y%m%dT%H%M%SZ)"
LEDGER="$OPENROOT/ledger/conductor_receipts.jsonl"
export RUN LEDGER MODE OPENROOT

echo "MODE=$MODE"
if [ "$MODE" = "dry" ]; then
  echo "PEERS: A=$(basename $PEER_A) B=$(basename $PEER_B)"
  echo "RULES: alternate turns; each reply ends with DIRECTIVE or TASK_COMPLETE; cap $MAX_TURNS turns"
  for f in "$PEER_A" "$PEER_B"; do [ -f "$f" ] && echo "OK $f" || echo "MISSING $f"; done
  echo "DRY-RUN OK"
  exit 0
fi

LOAD1=$(cut -d' ' -f1 /proc/loadavg)
echo "load=$LOAD1"
awk -v l="$LOAD1" 'BEGIN{exit !(l<=2.0)}' || { echo MACHINE_HOT; exit 1; }

mkdir -p "$RUN"
H="$RUN/HANDOFF.md"; : > "$H"
START_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)

echo "== GATE: evidence (no model) =="
python3 "$OPENROOT/bin/fts5_bm25_dossier.py" "$TASK" > "$RUN/dossier.json"
python3 -c "
import json,sys
d=json.load(open('$RUN/dossier.json'))
top=d['evidence'][0]['score'] if d['evidence'] else 0
print('pods=%s pruned=%s top=%.2f'%(d['fts5_pods_scanned'],d['pruned_count'],top))
sys.exit(3 if d['pruned_count']==0 or top < $MIN_BM25 else 0)
" || { echo ABSTAIN_NO_PRUNED_EVIDENCE; exit 3; }
EV=$(python3 -c "
import json
d=json.load(open('$RUN/dossier.json'))
for e in d['evidence']: print('#%d %s'%(e['rank'],e['snippet'][:400]))
")
{ echo "## MISSION"; echo "$TASK"; echo; echo "## EVIDENCE"; echo "$EV"; } >> "$H"

DIRECTIVE="Begin. Read the evidence, state what you can establish from it, and direct your peer to do the next most useful thing."
TURN=0; MODEL="$PEER_A"; PEER_NAME=A
while [ "$TURN" -lt "$MAX_TURNS" ]; do
  TURN=$((TURN+1))
  echo "== TURN $TURN: peer $PEER_NAME =="
  printf '%s\n\nMISSION: %s\n\nEVIDENCE (ground truth — cite as [#rank]; nothing else is trustworthy):\n%s\n\nDIRECTIVE FROM PEER: %s\n\nRules: work from evidence only. End your reply with a line starting either TASK_COMPLETE: or DIRECTIVE: followed by instructions for your peer.\nReply:\n' \
    "You are one of two collaborating analysts. You and your peer alternate turns, directing each other." \
    "$TASK" "$EV" "$DIRECTIVE" > "$RUN/prompt_$TURN.txt"
  OUT=$(timeout $TIMEOUT_S "$LLAMA_BIN" -m "$MODEL" -f "$RUN/prompt_$TURN.txt" -no-cnv \
        -n $MAX_TOKENS --temp 0.1 -t 4 2>/dev/null | tail -60)
  { echo; echo "## TURN $TURN — peer $PEER_NAME ($MODEL)"; echo "$OUT"; } >> "$H"
  echo "$OUT" | tail -20

  if echo "$OUT" | grep -q "^TASK_COMPLETE:"; then
    echo "PEERS_DECLARED_COMPLETE at turn $TURN"
    break
  fi
  D=$(echo "$OUT" | grep "^DIRECTIVE:" | tail -1 | cut -c1-500)
  if [ -z "$D" ]; then
    echo "NO_DIRECTIVE — turn $TURN produced no directive; halting loop"
    break
  fi
  DIRECTIVE="$D"
  if [ "$PEER_NAME" = "A" ]; then MODEL="$PEER_B"; PEER_NAME=B; else MODEL="$PEER_A"; PEER_NAME=A; fi
done

echo "== SEAL =="
END_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)
python3 - "$LEDGER" "$RUN" "$H" "$TURN" "$((END_J - START_J))" <<'PY'
import sys, json, hashlib
from pathlib import Path
led, run, hf, turns, dj = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
lines = [l for l in led.read_text().splitlines() if l.strip()] if led.exists() else []
prev = json.loads(lines[-1])["ph"] if lines else None
body = {"step": "v3_peer_negotiation", "run": run, "turns": turns,
        "handoff_sha": hashlib.sha256(open(hf, 'rb').read()).hexdigest()[:16],
        "joules_delta": dj, "prev": prev, "algo": "blake2b-256"}
body["ph"] = hashlib.blake2b(json.dumps(
    {k: v for k, v in body.items() if k != "ph"}, sort_keys=True,
    separators=(",", ":")).encode(), digest_size=32).hexdigest()
with led.open("a") as f:
    f.write(json.dumps(body, sort_keys=True) + "\n")
print("SEALED turns=%d ph=%s joules=%d" % (turns, body["ph"][:12], dj))
PY
echo "HANDOFF=$H"
echo "CONDUCTOR_V3_DONE turns=$TURN"
