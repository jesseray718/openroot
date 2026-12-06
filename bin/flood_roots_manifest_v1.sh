#!/usr/bin/env bash
# flood_roots_manifest_v1.sh — measure every flood root individually, then
# classify: KANON (identity-rich, fast, high-signal) vs INVENTORY (bulk,
# system-wide self-knowledge) vs BOTH-FLAGS. Output = flood_roots.manifest
# with per-root receipts. Nothing is rejected; the manifest records what each
# root IS so retrieval picks deliberately. MODE=dry default.
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
QUERY="${QUERY:-sealed bundle reticulum lxmf merkle sha256 payload chain head}"

ROOT_LINES=(
  "kanon|$HOME/openroot/pods"
  "home-pods|$HOME/pods"
  "fulltext|$HOME/.local/state/openroot-fulltext-v2"
  "bench|$HOME/openroot/bench/state"
  "analysis|$HOME/openroot/analysis"
  "workspace|$HOME/openroot/workspace/pods"
  "data|$HOME/openroot/data"
)
export MODE OPENROOT QUERY

if [ "$MODE" = "dry" ]; then
  echo "MODE=dry QUERY='$QUERY'"
  printf '%s\n' "${ROOT_LINES[@]}" | tr '|' ' '
  echo "OUTPUT: $OPENROOT/pods/flood_roots.manifest + per-root workarea receipts"
  echo "DRY-RUN OK — rerun with MODE=live"
  exit 0
fi

MANIFEST="$OPENROOT/pods/flood_roots.manifest"
RUN="$OPENROOT/workareas/root-sweep-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$RUN"
: > "$MANIFEST"
echo "# flood_roots.manifest — generated $(date -u +%FT%TZ)" >> "$MANIFEST"
echo "# format: key|path|classification|pods|unique_cells|elapsed_ms|meta_pct" >> "$MANIFEST"

for LINE in "${ROOT_LINES[@]}"; do
  KEY="${LINE%%|*}"; ROOT="${LINE#*|}"
  [ -d "$ROOT" ] || { echo "SKIP(nodir) $KEY $ROOT"; continue; }
  echo "== SWEEP $KEY : $ROOT =="
  SUBOUT="$RUN/$KEY"
  mkdir -p "$SUBOUT"
  MODE=live ROOTS="$ROOT" QUERY="$QUERY" \
    bash "$OPENROOT/bin/flood_harvest_v1.sh" \
    > "$SUBOUT/console.log" 2>&1 || true
  # harvest directly (reuse the harvester python via env-scoped run)
  STATS_JSON=$(ls -t "$OPENROOT"/workareas/flood-*/stats.json 2>/dev/null | head -1)
  [ -n "$STATS_JSON" ] || { echo "NO_STATS for $KEY"; continue; }
  # read the freshest stats produced by this sweep
  python3 - "$MANIFEST" "$KEY" "$ROOT" "$SUBOUT/console.log" <<'PY'
import sys, json, subprocess, os
man, key, root, log = sys.argv[1:5]
txt = open(log).read()
import re
m = re.search(r"PODS=(\d+) RAW=(\d+) UNIQUE_CELLS=(\d+) ELAPSED_MS=([\d.]+)", txt)
mc = re.search(r"META_COVERAGE: (\{.*\})", txt)
if not m:
    print("  no harvest line for %s — check console.log" % key)
    sys.exit(0)
pods, raw, uniq, ms = int(m.group(1)), int(m.group(2)), int(m.group(3)), float(m.group(4))
meta_pct = 0
if mc:
    cov = json.loads(mc.group(1))
    if uniq:
        meta_pct = round(100.0 * max(cov.values()) / uniq, 2)
# classification rules (measured, not guessed):
#  KANON      = small/slow-enough AND meta-rich (>25% identity coverage)
#  INVENTORY  = large bulk, meta-poor (self-knowledge: deliberate sweeps)
#  HYBRID     = large but meta-rich or fast — selectable either way
if meta_pct >= 25 and ms < 60000:
    cls = "KANON"
elif meta_pct < 25 and uniq > 5000:
    cls = "INVENTORY"
else:
    cls = "HYBRID"
with open(man, "a") as f:
    f.write("%s|%s|%s|%d|%d|%.0f|%.2f\n" % (key, root, cls, pods, uniq, ms, meta_pct))
print("  %s pods=%d uniq=%d %.0fms meta=%.2f%% -> %s" % (key, pods, uniq, ms, meta_pct, cls))
PY
done

echo "MANIFEST=$MANIFEST"
echo "SWEEP_RECEIPTS=$RUN"
cat "$MANIFEST"
echo "ROOTS_MANIFEST_COMPLETE"
