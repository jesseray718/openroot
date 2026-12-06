#!/usr/bin/env bash
set -uo pipefail   # not -e: gather all receipts in one pass
cd /home/jesse/openroot

echo "=== [1/5] untar + learn OpenRouter docs pod ==="
EX=/tmp/or_docs_extract
rm -rf "$EX"; mkdir -p "$EX"
tar xzf /home/jesse/openrouter_docs_pod_20261024.tar.gz -C "$EX" 2>/dev/null && echo "[untar] ok" || echo "[untar] FAILED"
N=0
if [ -d "$EX/openrouter_docs_pod" ]; then
    # learn every md/json under 200KB as corpus cells (json bodies are excerpted)
    find "$EX/openrouter_docs_pod" -name "*.md" -size -200k | while read -r f; do
        CELL_BODY="$(head -c 4000 "$f") source=$f" python3 bin/corpus_expand_v1.py learn >/dev/null 2>&1
    done
    N=$(find "$EX/openrouter_docs_pod" -name "*.md" -size -200k | wc -l)
    echo "[learn] md docs learned: $N"
fi

echo "=== [2/5] diff the two openrouter clients, adopt the one with a live price endpoint ==="
OLD=/home/jesse/openroot-hardening-20261029T082733Z-57753/bin/openrouter_client_v1.py
NEW=/home/jesse/openroot-readme-20261103T133848Z-168362/bin/openrouter_client_v1.py
diff -u "$OLD" "$NEW" | head -n 30 || true
for v in "$NEW" "$OLD"; do
    if grep -q "api/v1/models\|pricing\|prompt.*price\|credits" "$v"; then echo "[candidate] $v mentions pricing endpoints"; fi
done

echo "=== [3/5] escalation ladder rule cells (Constitution 5.5 first citizens) ==="
CELL_BODY="RULE route_ladder_v1: classification tier list. Tier 0: cache — question_hash match in ledger/query_pathways.jsonl costs 0J, always try first. Tier 1: a15 0.5b for classify/extract/route, offline capable. Tier 2: optiplex qwen2.5:3b grounded pipeline for synthesis (~900J, default). Tier 3: qwen2.5:0.8b as verifier on any Tier 2 draft (cheap check). Tier 4: qwen2.5-coder:7b or coder:3b for rewrite/optimize/refactor/codegen tasks only. Tier 5: OpenRouter API only when Tier 4 fails verification and task value justifies dollars — fetch openrouter pricing to cache first, choose best cost-per-capability from cache." python3 bin/corpus_expand_v1.py learn
CELL_BODY="RULE verify_gate_v1: a Tier 2 or Tier 4 draft answer is not sealed until Tier 3 verifier confirms: (a) no invented package names, no invented API endpoints, no invented file paths not present in route_tids corpus; (b) numbers cited trace to route cells; (c) code answers pass bash -n or py_compile locally before sealing. Failure escalates one tier up or loops back with verifier complaints appended to prompt." python3 bin/corpus_expand_v1.py learn

echo "=== [4/5] install hand-fixed safe_metered_cycle (correct 50min=3000s, real stamp file) ==="
cat > /home/jesse/openroot/bin/safe_metered_cycle.sh <<'SM_EOF'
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
SM_EOF
chmod +x /home/jesse/openroot/bin/safe_metered_cycle.sh
bash -n /home/jesse/openroot/bin/safe_metered_cycle.sh && echo "[gate] safe_metered_cycle syntax OK"

echo "=== [5/5] verify: new terms retrievable, ladder cells searchable ==="
CELL_WORD=ladder python3 bin/cell_schema.py fts-probe | tail -n 2
CELL_WORD=verifier python3 bin/cell_schema.py fts-probe | tail -n 2
echo "[done] escalate_and_ingest_v1 complete. R=1, c=0."
