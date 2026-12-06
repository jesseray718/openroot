#!/usr/bin/env bash
# self_improve_v1.sh — system reads its own receipts/logs, drafts improvement proposals.
# MODE=dry (default): show what it would do, validate proposals, NO file writes outside workarea.
# MODE=live: also append sealed receipt to ledger.
# Doctrine: gate first, receipts after, no pushed-history rewrites, payload never in git.
set -euo pipefail

MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
LOGDIR="$OPENROOT/logs"; mkdir -p "$LOGDIR"
LOG="$LOGDIR/self_improve.log"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
WORKAREA="$OPENROOT/workareas/selfimprove-$STAMP"
MODEL="${MODEL:-qwen2.5:3b}"
OLLAMA_URL="${OLLAMA_URL:-http://127.0.0.1:11434}"

echo "[$STAMP] MODE=$MODE MODEL=$MODEL" | tee -a "$LOG"

[ -d "$OPENROOT" ] || { echo "FATAL: no OPENROOT at $OPENROOT" >&2; exit 1; }

# ---- 1. INTROSPECT: gather measured evidence about our own operation ----
EVID=""
{
  echo "== flood_roots.manifest (pod classification) =="
  head -40 "$OPENROOT/pods/flood_roots.manifest" 2>/dev/null
  echo "== last backup receipt =="
  tail -5 "$OPENROOT/backups/backup_log.txt" 2>/dev/null
  echo "== recent workareas (what we actually built) =="
  ls -1t "$OPENROOT/workareas" 2>/dev/null | head -15
  echo "== ledger pathway count =="
  wc -l < "$OPENROOT/ledger/query_pathways.jsonl" 2>/dev/null
  echo "== recent sealed pods =="
  ls -1t "$OPENROOT/pods"/*.pod.sqlite3 2>/dev/null | head -8
  echo "== self_improve log tail (past proposals) =="
  tail -20 "$LOG" 2>/dev/null
} > "$WORKAREA.evidence.tmp" 2>/dev/null || true
EVID=$(cat "$WORKAREA.evidence.tmp" 2>/dev/null || echo "(no evidence gathered)")
mkdir -p "$WORKAREA"; mv "$WORKAREA.evidence.tmp" "$WORKAREA/evidence.txt"

# ---- 2. PROPOSE: model must output STRICT JSON, max 3 proposals ----
PROMPT="You are the OpenRoot self-improvement proposer. Based ONLY on the evidence below,
propose AT MOST 3 concrete improvements to the tooling itself. Output STRICT JSON only:
[{\"area\":\"...\",\"problem\":\"...\",\"change\":\"...\",\"script_stub\":\"#!/usr/bin/env bash
...\",\"risk\":\"low|medium|high\",\"basis\":\"measured|design_claim\"}]
Rules: script_stub must be complete runnable bash under 60 lines, gates with MODE=dry before
any destructive action, writes receipts, never rewrites git history, never puts payloads in
git. Anchor every problem to a specific line in the evidence.

EVIDENCE:
$EVID"

RESP=$(curl -s --max-time 300 "$OLLAMA_URL/api/generate" \
  -d "$(python3 -c 'import json,sys; print(json.dumps({"model":sys.argv[1],"prompt":sys.argv[2],"stream":False,"options":{"temperature":0.4}}))' "$MODEL" "$PROMPT")" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin).get("response",""))')

echo "$RESP" > "$WORKAREA/raw_response.txt"

# ---- 3. GATE: validate JSON, bash -n every script stub ----
python3 - "$WORKAREA" <<'PYEOF'
import json, sys, subprocess, pathlib, datetime
wa = pathlib.Path(sys.argv[1])
raw = (wa/"raw_response.txt").read_text()
start, end = raw.find("["), raw.rfind("]")
props = []
if start >= 0 and end > start:
    try: props = json.loads(raw[start:end+1])
    except Exception as e: print(f"PARSE_FAIL: {e}")
valid = []
for i, p in enumerate(props[:3]):
    stub = p.get("script_stub","")
    sp = wa/f"proposal_{i}_stub.sh"
    sp.write_text(stub)
    r = subprocess.run(["bash","-n",str(sp)], capture_output=True, text=True)
    verdict = "PASS" if r.returncode==0 else "FAIL: "+r.stderr.strip()[:200]
    rec = {"idx":i,"area":p.get("area"),"problem":p.get("problem"),
           "change":p.get("change"),"risk":p.get("risk"),"basis":p.get("basis"),
           "bash_n":verdict}
    valid.append(rec)
    print(f"[{i}] {p.get('area')} risk={p.get('risk')} basis={p.get('basis')} bash_n={verdict}")
    if verdict != "PASS": sp.unlink()
(wa/"proposals.json").write_text(json.dumps(valid, indent=1))
print(f"VALID_PROPOSALS={len([r for r in valid if r['bash_n']=='PASS'])}")
PYEOF

# ---- 4. SEAL: record proposal set with chain linkage ----
SEAL_INPUT=$(cat "$WORKAREA/proposals.json" 2>/dev/null || echo "[]")
SEAL_SHA=$(printf '%s' "$SEAL_INPUT" | sha256sum | cut -c1-16)
PREV_SEAL="genesis"
LEDGER="$OPENROOT/ledger/receipts/self_improve.jsonl"
if [ -f "$LEDGER" ] && [ -s "$LEDGER" ]; then
  PREV_SEAL=$(tail -1 "$LEDGER" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("seal_sha","genesis"))' 2>/dev/null || echo "genesis")
fi
RECEIPT="{\"ts\":\"$STAMP\",\"mode\":\"$MODE\",\"model\":\"$MODEL\",\"seal_sha\":\"$SEAL_SHA\",\"prev_seal\":\"$PREV_SEAL\",\"proposals_file\":\"$WORKAREA/proposals.json\",\"evidence_file\":\"$WORKAREA/evidence.txt\",\"execution\":\"NONE-human-approval-required\"}"

if [ "$MODE" = "live" ]; then
  mkdir -p "$OPENROOT/ledger/receipts"
  echo "$RECEIPT" >> "$LEDGER"
  echo "SEALED: seal_sha=$SEAL_SHA prev=$PREV_SEAL -> $LEDGER" | tee -a "$LOG"
else
  echo "DRY-RUN: would seal sha=$SEAL_SHA prev=$PREV_SEAL" | tee -a "$LOG"
fi
echo "WORKAREA=$WORKAREA — review proposals.json, approve stubs manually. NOTHING was executed."
