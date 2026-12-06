#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
GEN_MODEL="/opt/models/qwen2.5-coder-7b-instruct-q4_k_m.gguf"
VFY_MODEL="$HOME/models/qwen2.5-coder-1.5b-q8_0.gguf"
LLAMA_BIN="${LLAMA_BIN:-/opt/llama.cpp/build/bin/llama-cli}"
MIN_BM25=3.0
MAX_TOKENS=320
TIMEOUT_S=240
TASK="${TASK:-default question}"
RUN="$OPENROOT/workareas/conductor-$(date -u +%Y%m%dT%H%M%SZ)"
LEDGER="$OPENROOT/ledger/conductor_receipts.jsonl"
export RUN LEDGER MODE OPENROOT

echo "MODE=$MODE"
if [ "$MODE" = "dry" ]; then
  echo "PLAN: retrieve -> verify(1.5B) -> generate(7B) -> critique -> revise -> seal"
  for f in "$GEN_MODEL" "$VFY_MODEL"; do
    [ -f "$f" ] && echo "OK $f" || echo "MISSING $f"
  done
  echo "DRY-RUN OK"
  exit 0
fi

LOAD1=$(cut -d' ' -f1 /proc/loadavg)
echo "load=$LOAD1"
awk -v l="$LOAD1" 'BEGIN{exit !(l<=2.0)}' || { echo MACHINE_HOT; exit 1; }

mkdir -p "$RUN"
H="$RUN/HANDOFF.md"; : > "$H"
START_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)

echo "== STAGE 1: retrieve =="
python3 "$OPENROOT/bin/fts5_bm25_dossier.py" "$TASK" > "$RUN/dossier.json"
python3 -c "
import json,sys
d=json.load(open('$RUN/dossier.json'))
top=d['evidence'][0]['score'] if d['evidence'] else 0
print('pods=%s raw=%s pruned=%s top=%.2f'%(d['fts5_pods_scanned'],d['raw_hits'],d['pruned_count'],top))
sys.exit(3 if d['pruned_count']==0 or top < $MIN_BM25 else 0)
" || { echo ABSTAIN_NO_PRUNED_EVIDENCE; exit 3; }

EV=$(python3 -c "
import json
d=json.load(open('$RUN/dossier.json'))
for e in d['evidence']:
    print('#%d %s'%(e['rank'],e['snippet'][:400]))
")

echo "== STAGE 2: verify-evidence (1.5B) =="
printf 'You are a strict evidence reviewer.\nTASK: %s\nEVIDENCE:\n%s\nReply one line: VERDICT=SUFFICIENT or VERDICT=INSUFFICIENT plus one sentence.\n' "$TASK" "$EV" > "$RUN/v.txt"
V=$(timeout $TIMEOUT_S "$LLAMA_BIN" -m "$VFY_MODEL" -f "$RUN/v.txt" -no-cnv -n 80 --temp 0.1 -t 4 2>/dev/null | tail -5)
echo "$V" | tee -a "$H"
echo "$V" | grep -qi SUFFICIENT || { echo HALT_INSUFFICIENT; exit 4; }

echo "== STAGE 3: generate (7B) =="
printf 'Answer using ONLY the evidence. Cite as [#rank] or reply INSUFFICIENT_EVIDENCE.\nTASK: %s\nEVIDENCE:\n%s\n' "$TASK" "$EV" > "$RUN/g.txt"
G=$(timeout $TIMEOUT_S "$LLAMA_BIN" -m "$GEN_MODEL" -f "$RUN/g.txt" -no-cnv -n $MAX_TOKENS --temp 0.1 -t 4 2>/dev/null | tail -40)
{ echo; echo "## DRAFT"; echo "$G"; } >> "$H"

echo "== STAGE 4: critique (1.5B) =="
printf 'List unsupported claims in the draft (absent from evidence) prefixed CLAIM_UNSUPPORTED, else reply SUPPORTED.\nEVIDENCE:\n%s\nDRAFT:\n%s\n' "$EV" "$G" > "$RUN/c.txt"
C=$(timeout $TIMEOUT_S "$LLAMA_BIN" -m "$VFY_MODEL" -f "$RUN/c.txt" -no-cnv -n 120 --temp 0.1 -t 4 2>/dev/null | tail -10)
{ echo; echo "## CRITIQUE"; echo "$C"; } >> "$H"

echo "== STAGE 5: revise (7B) =="
printf 'Revise per critique. Remove unsupported claims, keep citations, concise.\nDRAFT:\n%s\nCRITIQUE:\n%s\n' "$G" "$C" > "$RUN/r.txt"
R=$(timeout $TIMEOUT_S "$LLAMA_BIN" -m "$GEN_MODEL" -f "$RUN/r.txt" -no-cnv -n $MAX_TOKENS --temp 0.1 -t 4 2>/dev/null | tail -40)
{ echo; echo "## FINAL"; echo "$R"; } >> "$H"

echo "== STAGE 6: seal =="
END_J=$(sudo -n /usr/local/bin/rapl_read.sh 2>/dev/null || echo 0)
python3 - "$LEDGER" "$RUN" "$H" "$((END_J - START_J))" <<'PY'
import sys, json, hashlib
from pathlib import Path
led, run, hf, dj = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
steps = ["retrieve","verify","generate","critique","revise","seal"]
lines = [l for l in led.read_text().splitlines() if l.strip()] if led.exists() else []
prev = json.loads(lines[-1])["ph"] if lines else None
for s in steps:
    body = {"step": s, "ts": "2026", "run": run, "prev": prev, "algo": "blake2b-256"}
    body["ph"] = hashlib.blake2b(json.dumps(
        {k: v for k, v in body.items() if k != "ph"}, sort_keys=True,
        separators=(",", ":")).encode(), digest_size=32).hexdigest()
    with led.open("a") as f:
        f.write(json.dumps(body, sort_keys=True) + "\n")
    prev = body["ph"]
    print("SEALED %s ph=%s" % (s, body["ph"][:12]))
body = {"step": "seal_meta", "handoff_sha": hashlib.sha256(open(hf,'rb').read()).hexdigest()[:16],
        "joules_delta": dj, "prev": prev, "algo": "blake2b-256"}
body["ph"] = hashlib.blake2b(json.dumps(
    {k: v for k, v in body.items() if k != "ph"}, sort_keys=True,
    separators=(",", ":")).encode(), digest_size=32).hexdigest()
with led.open("a") as f:
    f.write(json.dumps(body, sort_keys=True) + "\n")
print("SEALED seal_meta ph=%s joules=%d" % (body["ph"][:12], dj))
PY
echo "HANDOFF=$H"
echo "CONDUCTOR_DONE"
