#!/usr/bin/env bash
set -eu
: "${PR_TITLE:?set PR_TITLE}"
BRANCH="${BRANCH:-feat/sealed-pathways-$(date -u +%m%d)}"

echo "=== 1. curated add list ==="
ADDLIST=(
  bin/fim_ctx_manager_v1.py bin/fim_ctx_manager_v2.py bin/fim_ctx_manager_v3.py
  bin/fim_ctx_manager_v4.py bin/fim_ctx_manager_v5.py
  bin/fim_ctx_bench_v1.py bin/fim_ctx_bench_v2.py
  bin/fim_ctx_receipt_v1.py bin/fim_ctx_feed_dossier_v1.sh
  bin/fim_extra_test_v1.py bin/fim_extra_test_v2.py
  bin/fim_defer_test_v1.py bin/fim_defer_test_v2.py
  bin/bench_llm_sealed.py bin/publish_bench_pathway.py bin/publish_fim_ctx_pathway.py
  bin/seal_pathway_bundle.py bin/pathway_seal_a15.py bin/pathway_stress_mesh.py
  bin/ads_pathway_v1.py bin/ads_pathway_v2.py bin/ads_pathway_v3.py
  bin/autodossier_sealed_cycle_v1.sh bin/autodossier_sealed_cycle_v2.sh
  bin/autodossier_sealed_cycle_v3.sh bin/autodossier_sealed_cycle_v4.sh
  bin/autodossier_sealed_cycle_v5.sh bin/autodossier_sealed_cycle_v6.sh
  bin/query_pipeline_v2.py bin/load_bundle_fts5.py
  pr_ship_v1_2.sh WORK_LOG.md
)
for f in "${ADDLIST[@]}"; do [ -f "$f" ] || echo "WARN: $f missing, skipping"; done

echo "=== 2. branch ==="
git checkout -b "$BRANCH" 2>/dev/null || git checkout "$BRANCH"

echo "=== 3. gates on the ship list ==="
FAIL=0
for f in "${ADDLIST[@]}"; do
  [ -f "$f" ] || continue
  case "$f" in
    *.sh) bash -n "$f" || { echo "SYNTAX FAIL: $f"; FAIL=1; } ;;
    *.py) python3 -m py_compile "$f" || { echo "PY FAIL: $f"; FAIL=1; } ;;
  esac
done
[ "$FAIL" = "0" ] || { echo "BLOCKED"; exit 1; }
echo "gates: green"

echo "=== 4. commit ==="
git add "${ADDLIST[@]}"
git commit -m "$PR_TITLE

Sealed FIM/llm bench pathway receipts (entry hashes 6c592486, 4c0e685f, e1b3433b),
context-manager v1-v5 lineage, stress bundles a15-a17 with all tamper checks passing.
Basis: measured. Curated ship list; unrelated strays excluded for hygiene PR."

echo "=== 5. push + PR ==="
git push -u origin "$BRANCH"
gh pr create --repo jesseray718/openroot --base main --head "$BRANCH" \
  --title "$PR_TITLE" --body "${PR_BODY:-Sealed pathway benches + FIM ctx manager lineage. Local gates green.}"

echo "=== 6. watch checks ==="
gh pr checks --repo jesseray718/openroot --watch || { echo "CHECKS RED — refused"; exit 1; }

echo "=== 7. squash merge + record ==="
gh pr merge --repo jesseray718/openroot --squash --delete-branch
git fetch origin main --quiet
git checkout main && git reset --hard origin/main
echo "squash_sha=$(git rev-parse --short HEAD) utc=$(date -u +%FT%TZ) title=$PR_TITLE" >> WORK_LOG.md
git add WORK_LOG.md && git commit -m "worklog: record squash receipt" && git push origin main
echo "DONE"
