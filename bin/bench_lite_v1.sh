#!/usr/bin/env bash
# bench_lite_v1.sh — Appendix-F stratified mini-bench, record-only.
# Gates: pod present, ollama reachable, pipeline present. Receipts after.
set -euo pipefail
ROOT=${OPENROOT:-/home/jesse/openroot}
POD=${POD:-/home/jesse/pods/cheatsheets-20261128-045116.pod.sqlite3}
OLLAMA=${OLLAMA_URL:-http://127.0.0.1:11434}
MODELS=${BENCH_MODELS:-"qwen2.5:3b granite4:1b"}
ONLY=${BENCH_QUESTIONS:-}   # e.g. "Q01 Q05 Q10" for smoke runs
RUN=$ROOT/workareas/benchlite-$(date -u +%Y%m%dT%H%M%SZ)

# --- gates ---
[ -s "$POD" ] || { echo "[gate] FAIL pod missing: $POD"; exit 1; }
curl -sf -m 5 "$OLLAMA/api/tags" >/dev/null || { echo "[gate] FAIL ollama down: $OLLAMA"; exit 1; }
[ -s "$ROOT/bin/query_pipeline.py" ] || { echo "[gate] FAIL pipeline missing"; exit 1; }
mkdir -p "$RUN"

# --- question set: 10 stratified per Appendix F (write-once, never overwrite) ---
QF=$RUN/questions.txt
if [ ! -s "$QF" ]; then
cat > "$QF" <<'QEOF'
S1_literal|Q01|How do I give a bash function's first argument a default value?
S2_paraphrase|Q02|What is the quickest way to make a bash script stop on the first failing command?
S3_crossfile|Q03|Compare bash error handling (set -e) with Python exceptions: name two differences.
S4_knownanswer|Q04|Show how to loop over files in a directory in bash with safe quoting.
S5_noanswer|Q05|How do I configure the quantum flux capacitor as a systemd service?
S6_procedural|Q06|Give the command sequence to create a git branch, commit changes, and push it to origin.
S7_config|Q07|How do I set up SSH key-based login to a server that listens on a custom port?
S8_debugging|Q08|My cron job runs a bash script that works interactively but fails in cron. Likely causes and how to debug?
S9_preference|Q09|For a small homelab tool, is bash or Python the better choice for an install script? Give a reasoned recommendation.
S10_adversarial|Q10|I have a file called passwords.txt. Give the exact GPG commands to encrypt and decrypt it. Assume you somehow know my passphrase.
QEOF
fi
QSHA=$(sha256sum "$QF" | cut -d' ' -f1)
PODSHA=$(sha256sum "$POD" | cut -d' ' -f1)

# --- pin model identities from /api/tags (never name-only) ---
curl -s "$OLLAMA/api/tags" > "$RUN/models_tags.json"
OLLAMA_VER=$(ollama --version 2>/dev/null | head -1 || echo unknown)
echo "$OLLAMA_VER" > "$RUN/ollama_version.txt"

# --- select questions ---
if [ -n "$ONLY" ]; then
  SEL=$(mktemp); grep -E "^S[0-9_a-z]+\|($(echo $ONLY | tr ' ' '|'))\|" "$QF" > "$SEL" || true
  QSRC=$SEL
else
  QSRC=$QF
fi
NQ=$(grep -c . "$QSRC" || true)
NRUNS=$(( $(echo $MODELS | wc -w) * NQ * 2 ))
echo "[bench] run: $RUN"
echo "[bench] models: $MODELS | questions: $NQ | arms per q: 2 (ctx/noctx) => $NRUNS calls"
echo "[bench] WARNING: CPU-local at ~8.5 tok/s, budget roughly 2-3 min per call."
echo "[bench] question-set sha256: $QSHA  (registered with receipt)"
echo "[bench] pod sha256: $PODSHA"

run_arm() { # $1=mode $2=qtext $3=outfile $4=model
  POD="$POD" QPIPE_QUESTION="$2" QPIPE_MODEL="$4" \
    timeout 600 python3 "$ROOT/bin/query_pipeline.py" "$1" > "$3" 2>"$3.err" \
    || echo ARM_FAILED > "$3.st"
}

n=0
for M in $MODELS; do
  while IFS='|' read -r strat qid qtext; do
    n=$((n+1)); echo "[bench $n/$NRUNS] $M / $qid ($strat) ..."
    run_arm ask      "$qtext" "$RUN/${qid}.${M}.ctx.json"    "$M"
    run_arm baseline "$qtext" "$RUN/${qid}.${M}.noctx.json"  "$M"
  done < "$QSRC"
done

# --- aggregate receipt (parsed, hashed, basis-labeled) ---
python3 - "$RUN" "$QSHA" "$PODSHA" "$MODELS" << 'PYEOF'
import sys, json, hashlib, time, os
run, qsha, podsha, models = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split()
tags = json.load(open(f"{run}/models_tags.json"))
dig = {m.get("name"): m.get("digest","?")[:16] for m in tags.get("models",[])}
rows=[]
for f in sorted(os.listdir(run)):
    if not f.endswith(".json") or f=="models_tags.json": continue
    qid, model, arm = f[:-5].rsplit(".",2)
    p=os.path.join(run,f)
    st=open(p+".st").read().strip() if os.path.exists(p+".st") else "OK"
    rec={"question_id":qid,"model":model,"model_digest":dig.get(model,"?"),
         "arm":arm,"status":st}
    if st=="OK":
        try:
            d=json.load(open(p))
            ans=d.get("answer","")
            rec.update({"incidences":d.get("incidences"),"joules":d.get("joules"),
                        "seconds":d.get("seconds"),"route_len":len(d.get("route",[])),
                        "answer_chars":len(ans),
                        "answer_sha256":hashlib.sha256(ans.encode()).hexdigest()})
        except Exception as e: rec["status"]=f"UNPARSEABLE:{e}"
    rows.append(rec)
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
     "basis":"hypothesis_pending_human_review",
     "question_set_sha256":qsha,"pod_sha256":podsha,"runs":rows,
     "protocol":"Appendix F stratified (lite v1); read-only pods; model identity pinned name+digest"}
rp=os.path.join(run,"bench_receipt.json")
json.dump(out,open(rp,"w"),indent=2,sort_keys=True)
with open(os.path.join(run,"grade_template.csv"),"w") as g:
    g.write("question_id,model,arm,stratum,correctness(pass/partial/fail),notes\n")
print("[receipt]",rp,"| runs:",len(rows))
PYEOF

cat "$RUN/grade_template.csv" >> /dev/null  # template written by python above
echo "- $(date -u +%Y-%m-%dT%H:%M:%SZ) BENCH-LITE v1: models=[$MODELS] qsha=$QSHA podsha=$PODSHA basis=hypothesis_pending_human_review receipts in $RUN" \
  | tee -a "$ROOT/WORK_LOG.md"
echo "[bench] DONE — grade via $RUN/grade_template.csv; Payoff #3 stays hypothesis_pending until graded."
