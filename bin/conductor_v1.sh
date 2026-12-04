#!/usr/bin/env bash
# conductor_v1.sh — sequential model handoff loop with sealed receipts.
# Stages: retrieve -> verify -> generate -> critique -> revise -> seal.
# One model at a time. HANDOFF.md is the only inter-stage channel.
# MODE=dry (default): print plan. MODE=live: run against TASK question.
set -euo pipefail

MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
GEN_MODEL="/opt/models/qwen2.5-coder-7b-instruct-q4_k_m.gguf"
VFY_MODEL="$HOME/models/qwen2.5-coder-1.5b-q8_0.gguf"
LLAMA_BIN="${LLAMA_BIN:-/opt/llama.cpp/build/bin/llama-cli}"
MIN_BM25=3.0          # below this, refuse to generate
MAX_TOKENS=320
TIMEOUT_S=240
TASK="${TASK:-How does a sealed OpenRoot bundle cross a Reticulum/LXMF mesh — minimum payload, verification on a constrained node with no model and no internet, and the first unproven link?"

RUN="$OPENROOT/workareas/conductor-$(date -u +%Y%m%dT%H%M%SZ)"
LEDGER="$OPENROOT/ledger/conductor_receipts.jsonl"

llama_stage() {  # $1=model $2=promptfile $3=name
  timeout "$TIMEOUT_S" "$LLAMA_BIN" -m "$1" -f "$2" -no-cnv \
    -n "$MAX_TOKENS" --temp 0.1 -t 4 2>/dev/null
}

seal_step() {  # $1=json-body-string  (hash-chained append, blake2b-256)
python3 - "$LEDGER" "$1" <<'PY'
import sys, json, hashlib
from pathlib import Path
led, body = Path(sys.argv[1]), json.loads(sys.argv[2])
lines = [l for l in led.read_text().splitlines() if l.strip()] if led.exists() else []
body["prev"] = json.loads(lines[-1])["ph"] if lines else None
body["algo"] = "blake2b-256"
body["ph"] = hashlib.blake2b(json.dumps(
    {k: v for k, v in body.items() if k != "ph"}, sort_keys=True,
    separators=(",", ":")).encode(), digest_size=32).hexdigest()
with led.open("a") as f:
    f.write(json.dumps(body, sort_keys=True) + "\n")
print("SEALED step=%s ph=%s" % (body.get("step"), body["ph"][:12]))
PY
}

echo "MODE=$MODE"
echo "TASK=$TASK"
echo "GEN=$GEN_MODEL  VFY=$VFY_MODEL"
if [ "$MODE" = "dry" ]; then
  echo "PLAN: retrieve(no model) -> verify(1.5B) -> generate(7B) -> critique(1.5B) -> revise(7B) -> seal(no model)"
  [ -f "$GEN_MODEL" ] && echo "GEN_MODEL present" || echo "GEN_MODEL MISSING"
  [ -f "$VFY_MODEL" ] && echo "VFY_MODEL present" || echo "VFY_MODEL MISSING"
  [ -x "$LLAMA_BIN" ] && echo "llama-cli present" || echo "llama-cli MISSING"
  echo "DRY-RUN OK — rerun with MODE=live and TASK='...' to execute."
  exit 0
fi

LOAD1=$(cut -d' ' -f1 /proc/loadavg)
echo "load=${LOAD1} (abort if >2.0)"
python3 -c "import sys; sys.exit(0 if float('$LOAD1') <= 2.0 else 1)" || {
  echo "MACHINE_HOT — joules not citable, refusing to run"; exit 1; }

mkdir -p "$RUN"; export RUN
H="$RUN/HANDOFF.md"; : > "$H"
START_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)

echo "== STAGE 1: retrieve (FTS5/BM25, no model) =="
python3 "$OPENROOT/bin/fts5_bm25_dossier.py" "$TASK" > "$RUN/dossier.json"
python3 - "$RUN/dossier.json" "$MIN_BM25" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); top = d["evidence"][0]["score"] if d["evidence"] else 0
print("dossier: pods=%s raw=%s pruned=%s top_score=%.2f" % (
    d["fts5_pods_scanned"], d["raw_hits"], d["pruned_count"], top))
if d["pruned_count"] == 0 or top < float(sys.argv[2]):
    print("GATE: evidence below threshold — generating forbidden (zero-LLM doctrine)")
    sys.exit(3)
PY
RC=$?; [ $RC -eq 3 ] && { echo "ABSTAIN_NO_PRUNED_EVIDENCE"; exit 3; } || true

{ echo "## TASK"; echo "$TASK"; echo; echo "## EVIDENCE (top-8, from dossier.json)"; \
  python3 -c "import json;d=json.load(open('$RUN/dossier.json'));[print('#%d [%s] %s\n%s\n'%(e['rank'],e['matched_term'],e['snippet_hash_b2'][:12],e['snippet'])) for e in d['evidence']]"; } >> "$H"
seal_step "{\"step\":\"retrieve\",\"ts\":\"$(date -u +%FT%TZ)\",\"dossier_hash\":\"$(python3 -c "import json,hashlib;d=json.load(open('$RUN/dossier.json'));print(hashlib.blake2b(json.dumps({k:v for k,v in d.items() if k!='dossier_hash_b2'},sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(),digest_size=32).hexdigest())")\"}"

echo "== STAGE 2: verify-evidence (1.5B) =="
cat > "$RUN/verify_prompt.txt" <<VP
You are a strict evidence reviewer. Below is a task and retrieved evidence.
Reply with one line: VERDICT=SUFFICIENT or VERDICT=INSUFFICIENT, then 1-2 sentences why.
TASK: $TASK
EVIDENCE:
$(sed -n '/## EVIDENCE/,$p' "$H" | head -60)
VP
V=$(llama_stage "$VFY_MODEL" "$RUN/verify_prompt.txt" | tail -5)
echo "$V" | tee -a "$H"
seal_step "{\"step\":\"verify\",\"ts\":\"$(date -u +%FT%TZ)\",\"verdict_head\":\"$(echo "$V" | head -1 | cut -c1-80)\"}"
echo "$V" | grep -qi "SUFFICIENT" || { echo "CONDUCTOR HALT: verifier says evidence insufficient"; exit 4; }

echo "== STAGE 3: generate (7B) =="
cat > "$RUN/gen_prompt.txt" <<GP
Answer the task using ONLY the evidence below. Cite evidence as [#rank].
If evidence is insufficient, reply exactly INSUFFICIENT_EVIDENCE.
TASK: $TASK
EVIDENCE:
$(sed -n '/## EVIDENCE/,$p' "$H" | head -60)
GP
G=$(llama_stage "$GEN_MODEL" "$RUN/gen_prompt.txt" | tail -40)
{ echo; echo "## DRAFT (7B)"; echo "$G"; } >> "$H"
seal_step "{\"step\":\"generate\",\"ts\":\"$(date -u +%FT%TZ)\",\"draft_head\":\"$(echo "$G" | head -1 | cut -c1-80)\"}"

echo "== STAGE 4: critique (1.5B) =="
cat > "$RUN/crit_prompt.txt" <<CP
Review this draft against the evidence. List unsupported claims (not in evidence) as CLAIM_UNSUPPORTED, else reply SUPPORTED.
$(sed -n '/## EVIDENCE/,$p' "$H" | head -60)
DRAFT: $G
CP
C=$(llama_stage "$VFY_MODEL" "$RUN/crit_prompt.txt" | tail -10)
{ echo; echo "## CRITIQUE"; echo "$C"; } >> "$H"
seal_step "{\"step\":\"critique\",\"ts\":\"$(date -u +%FT%TZ)\",\"critique_head\":\"$(echo "$C" | head -1 | cut -c1-80)\"}"

echo "== STAGE 5: revise (7B, one pass) =="
cat > "$RUN/rev_prompt.txt" <<RP
Revise the draft per the critique: remove unsupported claims, keep citations, be concise.
DRAFT: $G
CRITIQUE: $C
RP
R=$(llama_stage "$GEN_MODEL" "$RUN/rev_prompt.txt" | tail -40)
{ echo; echo "## FINAL"; echo "$R"; } >> "$H"
seal_step "{\"step\":\"revise\",\"ts\":\"$(date -u +%FT%TZ)\",\"final_head\":\"$(echo "$R" | head -1 | cut -c1-80)\"}"

echo "== STAGE 6: seal (no model) =="
END_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)
seal_step "{\"step\":\"seal\",\"ts\":\"$(date -u +%FT%TZ)\",\"handoff_sha\":\"$(sha256sum "$H" | cut -c1-16)\",\"joules_delta\":$((END_J - START_J))}"
python3 "$OPENROOT/bin/verify_pathway_chain_v2.py" "$LEDGER" | tail -3
echo "HANDOFF=$H"
echo "CONDUCTOR_DONE"
