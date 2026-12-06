#!/usr/bin/env bash
# personal_inquiry_v1.sh — 10 personal escalating questions, learned after each.
set -euo pipefail
cd /home/jesse/openroot
export QPIPE_MODEL="${QPIPE_MODEL:-qwen2.5:3b}"
ask_learn() {
    local num="$1"; local q="$2"
    echo ""; echo "================= [$num/10] ================="; echo "Q: $q"
    export QPIPE_QUESTION="$q"
    OUT=$(python3 bin/query_pipeline.py ask); echo "$OUT"
    ANS=$(printf "%s" "$OUT" | python3 -c "import sys,json; print(json.load(sys.stdin)[\"answer\"])")
    INC=$(printf "%s" "$OUT" | python3 -c "import sys,json; print(json.load(sys.stdin)[\"incidences\"])")
    J=$(printf "%s" "$OUT" | python3 -c "import sys,json; print(json.load(sys.stdin)[\"joules\"])")
    CELL_BODY="Personal inquiry step $num. Question: $q Sealed answer: $ANS" \
        python3 bin/corpus_expand_v1.py learn >/dev/null
    printf "%s\n" "- $(date -u +%FT%TZ) PERSONAL-[$num] incidences=$INC joules=${J}J Q=$q" >> logs/personal_inquiry.log
}
ask_learn 1  "How do I set up Termux on the a15 phone to run OpenRoot scripts and reach the optiplex over Tailscale?"
ask_learn 2  "Given that Termux setup, how should bash scripts be gated and transported safely from a15 to the optiplex through SSH?"
ask_learn 3  "With safe transport in place, how should Python on the optiplex manage dependencies and SQLite pods given PEP 668 and payload limits?"
ask_learn 4  "Given those SQLite pods, how should git and GitHub as jesseray718 publish the receipts without ever committing payload?"
ask_learn 5  "With the repo clean, how should ollama models on the optiplex be selected per task, and how does a15 tunnel into them?"
ask_learn 6  "Given model selection, how does the query pipeline apply all prior answers to solve a real problem right now, end to end?"
ask_learn 7  "Given that applied capability, how should the popw RAPL ledger meter the energy cost of everything we just described?"
ask_learn 8  "With metering running, how do OpenTimestamps receipts prove the whole session to the outside world on Bitcoin?"
ask_learn 9  "Given Bitcoin-anchored proofs, how does the a15 replay sealed answers offline, and what does that prove about edge capability?"
ask_learn 10 "Integrating all of this: what is my personal complete workflow, from question on the phone to verified sealed answer, using every layer we discussed — and what one improvement tomorrow would compound the most?"
echo ""; echo "=== RECEIPT ==="; tail -n 10 logs/personal_inquiry.log
python3 - <<PY
import json
lines = [json.loads(l) for l in open("ledger/query_pathways.jsonl") if l.strip()]
ok = all(lines[i].get("prev") == (lines[i-1].get("ph") if i else None) for i in range(len(lines)))
print("pathways:", len(lines), "| chain intact:", ok, "| session joules:", sum(p.get("measured_joules",0) for p in lines[-10:]))
PY
echo "[done] personal inquiry complete. R=1, c=0."
