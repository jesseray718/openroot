#!/usr/bin/env bash
# conductor_v3_1.sh — peer negotiation via llama-server chat API (warm, templated).
# Changes from v3: HTTP /v1/chat/completions (correct chat template, model
# loaded once), pre-flight health gate, tightened reply-format rule, top-4
# evidence per turn, receipts chained as before.
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
ENDPOINT="${ENDPOINT:-http://127.0.0.1:8080/v1/chat/completions}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8080/health}"
GEN_ALIAS="${GEN_ALIAS:-qwen2.5-coder-7b}"   # server's model alias
PEERS=(A B)
MIN_BM25=3.0
MAX_TOKENS=420
TIMEOUT_S=300; export TIMEOUT_S
MAX_TURNS=6
TOP_EVIDENCE=4
TASK="${TASK:-default question}"
RUN="$OPENROOT/workareas/conductor-v3_1-$(date -u +%Y%m%dT%H%M%SZ)"
LEDGER="$OPENROOT/ledger/conductor_receipts.jsonl"
export RUN LEDGER MODE OPENROOT

echo "MODE=$MODE"
if [ "$MODE" = "dry" ]; then
  echo "PEERS: A=$GEN_ALIAS B=$GEN_ALIAS (different chat-temp turns, same server)"
  echo "NOTE: v3 used two GGUFs alternately; v3_1 uses the warm server. For"
  echo "true family diversity later, start a second llama-server on :8012."
  echo "RULES: alternate turns; reply must end with DIRECTIVE: or TASK_COMPLETE:; cap $MAX_TURNS"
  echo "DRY-RUN OK"
  exit 0
fi

echo "== PREFLIGHT =="
curl -sf --max-time 3 "$HEALTH_URL" >/dev/null || {
  echo "LLAMA_SERVER_DOWN at $HEALTH_URL"
  echo "hint: pgrep -af llama-server; start with:"
  echo "  nohup llama-server -m $HOME/models/<model>.gguf --host 127.0.0.1 --port 8080 -c 4096 -t 4 --no-webui >/dev/null 2>&1 &"
  exit 2; }
echo "health OK"

LOAD1=$(cut -d' ' -f1 /proc/loadavg)
echo "load=$LOAD1"
awk -v l="$LOAD1" 'BEGIN{exit !(l<=2.0)}' || { echo MACHINE_HOT; exit 1; }

mkdir -p "$RUN"
H="$RUN/HANDOFF.md"; : > "$RUN/dossier.json"
START_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)

echo "== GATE: evidence =="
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
for e in d['evidence'][:$TOP_EVIDENCE]: print('#%d %s'%(e['rank'],e['snippet'][:400]))
")
{ echo "## MISSION"; echo "$TASK"; echo; echo "## EVIDENCE (top-$TOP_EVIDENCE)"; echo "$EV"; } >> "$H"

chat_turn() {  # $1=system_role $2=user_content $3=out_prefix
python3 - "$ENDPOINT" "$GEN_ALIAS" "$1" "$2" "$MAX_TOKENS" > "$RUN/turn_raw.txt" <<'PY'
import sys, json, os, urllib.request
endpoint, alias, role, user, mt = sys.argv[1:6]
req = urllib.request.Request(endpoint, data=json.dumps({
    "model": alias, "temperature": 0.1, "max_tokens": int(mt),
    "messages": [
        {"role": "user", "content": role + "\n\n" + user},
    ]}).encode(), headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=int(os.environ["TIMEOUT_S"])) as r:
    resp = json.load(r)
print(resp["choices"][0]["message"]["content"])
PY
}

SYS='You are one of two collaborating analysts. You and your peer alternate turns, directing each other. Reply format (MANDATORY): your analysis first, then a final line beginning with exactly TASK_COMPLETE: or DIRECTIVE: followed by instructions for your peer. Work ONLY from the provided evidence; cite evidence as [#rank].'

DIRECTIVE="Begin. Read the evidence, state what you can establish from it, and direct your peer to do the next most useful thing."
TURN=0; PEER=A
while [ "$TURN" -lt "$MAX_TURNS" ]; do
  TURN=$((TURN+1))
  echo "== TURN $TURN: peer $PEER =="
  USER_CONTENT="MISSION: $TASK

EVIDENCE (ground truth — cite as [#rank]; nothing else is trustworthy):
$EV

DIRECTIVE FROM PEER: $DIRECTIVE"
  chat_turn "$SYS" "$USER_CONTENT" | tee "$RUN/turn_${TURN}.txt" | tee -a "$H" || { echo "MODEL_TIMEOUT_OR_ERROR at turn $TURN"; break; }
  OUT=$(cat "$RUN/turn_${TURN}.txt")
  { echo; echo "## TURN $TURN — peer $PEER"; echo "$OUT"; } >> "$H"
  echo "--- turn $TURN head ---"; echo "$OUT" | head -15

  if echo "$OUT" | grep -q "TASK_COMPLETE:"; then
    echo "PEERS_DECLARED_COMPLETE at turn $TURN"; break
  fi
  D=$(echo "$OUT" | grep "^DIRECTIVE:" | tail -1 | cut -c1-500)
  if [ -z "$D" ]; then
    echo "NO_DIRECTIVE at turn $TURN — halting"; break
  fi
  DIRECTIVE="$D"
  [ "$PEER" = "A" ] && PEER=B || PEER=A
done

echo "== SEAL =="
END_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)
python3 - "$LEDGER" "$RUN" "$H" "$TURN" "$((END_J - START_J))" <<'PY'
import sys, json, hashlib
from pathlib import Path
led, run, hf, turns, dj = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
lines = [l for l in led.read_text().splitlines() if l.strip()] if led.exists() else []
prev = json.loads(lines[-1])["ph"] if lines else None
body = {"step": "v3_1_peer_negotiation", "run": run, "turns": turns,
        "handoff_sha": hashlib.sha256(open(hf, 'rb').read()).hexdigest()[:16],
        "joules_delta": dj, "prev": prev, "algo": "blake2b-256"}
body["ph"] = hashlib.blake2b(json.dumps(
    {k: v for k, v in body.items() if k != "ph"}, sort_keys=True,
    separators=(",", ":")).encode(), digest_size=32).hexdigest()
with led.open("a") as f:
    f.write(json.dumps(body, sort_keys=True) + "\n")
print("SEALED turns=%s ph=%s joules=%d" % (turns, body["ph"][:12], dj))
PY
echo "HANDOFF=$H"
echo "CONDUCTOR_V3_1_DONE turns=$TURN"
