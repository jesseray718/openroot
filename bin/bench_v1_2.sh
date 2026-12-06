#!/usr/bin/env bash
set -eu
# bench_v1_2.sh — runner against verified interface: ask | baseline | replay | export
# QPIPE_QUESTION + QPIPE_MODEL env vars; pipeline at bin/query_pipeline.py
POD="${CELL_DB:-$HOME/pods/cheatsheets-20261128-045116.pod.sqlite3}"
QUESTIONS="$HOME/openroot/bench/questions/bench10.tsv"
OUTDIR="$HOME/openroot/bench/runs/$(date -u +%Y%m%dT%H%M%SZ)"
MODE="${MODE:-dry}"

mkdir -p "$OUTDIR"
[ -f "$POD" ] || { echo "FAIL: pod missing"; exit 1; }
ACT=$(sha256sum "$POD" | cut -c1-16)
[ "$ACT" = "b998114370bb90c8" ] || { echo "FAIL: pod sha mismatch: $ACT"; exit 1; }
{
  echo "pod=$POD"; echo "pod_sha_prefix=$ACT"; echo "mode=$MODE"
  echo "utc=$(date -u +%FT%TZ)"; echo "resolver=bin/query_pipeline.py"
} | tee "$OUTDIR/receipt_header.txt"

if [ "$MODE" = "dry" ]; then SEL="q01"; else SEL=""; fi

while IFS=$'\t' read -r qid cat question keytids; do
  [ -z "${qid:-}" ] && continue
  [ -n "$SEL" ] && [ "$qid" != "$SEL" ] && continue
  echo "=== $qid ($cat) ==="
  echo "key_tids=$keytids" > "$OUTDIR/$qid.meta"
  QPIPE_QUESTION="$question" QPIPE_MODEL="${QPIPE_MODEL:-qwen2.5:3b}" CELL_DB="$POD" \
    python3 bin/query_pipeline.py ask > "$OUTDIR/$qid.out" 2> "$OUTDIR/$qid.err" \
    || echo "WARN: pipeline nonzero exit for $qid (see $qid.err)"
  echo "--- answer head ---"
  head -c 600 "$OUTDIR/$qid.out"; echo
done < "$QUESTIONS"
echo "=== artifacts in $OUTDIR ==="
ls -la "$OUTDIR"
