#!/usr/bin/env bash
set -euo pipefail

OPTIPLEX_HOST="${OPTIPLEX_HOST:-${SYNC_HOST:-jesse@example-host}}"
REMOTE_LEDGER="${REMOTE_LEDGER:-$HOME/openroot/ledger/query_pathways.jsonl}"
LOCAL_LEDGER="${LOCAL_LEDGER:-$HOME/openroot/ledger/query_pathways.jsonl}"
BACKUP_DIR="${BACKUP_DIR:-$HOME/openroot/ledger/backups}"

mkdir -p "$(dirname "$LOCAL_LEDGER")" "$BACKUP_DIR"
touch "$LOCAL_LEDGER"

ts="$(date -u +%Y%m%dT%H%M%SZ)"
cp -f "$LOCAL_LEDGER" "$BACKUP_DIR/query_pathways.${ts}.bak"

# Pull remote ledger to a staging file without mutating local until merged
tmp_remote="$(mktemp)"
trap 'rm -f "$tmp_remote"' EXIT

ssh -o BatchMode=yes -o ConnectTimeout=8 "$OPTIPLEX_HOST" "cat '$REMOTE_LEDGER' 2>/dev/null || true" > "$tmp_remote"

# Merge unique pathway lines by ph while preserving chain order
python3 - "$LOCAL_LEDGER" "$tmp_remote" "$LOCAL_LEDGER.merged" <<'PY'
import json, sys
from pathlib import Path

local_p, remote_p, out_p = [Path(x) for x in sys.argv[1:4]]

def load_records(p: Path):
    recs = []
    if not p.exists():
        return recs
    for ln in p.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if not s:
            continue
        try:
            recs.append(json.loads(s))
        except json.JSONDecodeError:
            continue
    return recs

seen_ph = set()
merged = []
for r in load_records(local_p) + load_records(remote_p):
    ph = r.get("ph")
    if ph and ph in seen_ph:
        continue
    if ph:
        seen_ph.add(ph)
    merged.append(r)

out_p.write_text("\n".join(json.dumps(r, sort_keys=True) for r in merged) + ("\n" if merged else ""), encoding="utf-8")
print(f"MERGED_COUNT={len(merged)}")
PY

mv -f "$LOCAL_LEDGER.merged" "$LOCAL_LEDGER"

# Push merged ledger back to optiplex3060 atomically
cat "$LOCAL_LEDGER" | ssh -o BatchMode=yes -o ConnectTimeout=8 "$OPTIPLEX_HOST" \
  "mkdir -p '$(dirname "$REMOTE_LEDGER")' && cat > '${REMOTE_LEDGER}.tmp.$$' && mv -f '${REMOTE_LEDGER}.tmp.$$' '$REMOTE_LEDGER'"

echo "SYNC_COMPLETE ledger=$LOCAL_LEDGER remote=$OPTIPLEX_HOST:$REMOTE_LEDGER"
