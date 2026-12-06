#!/usr/bin/env bash
# sovereign_receipt_v1.sh - daily verify of sovereign oscillator proof chain, WORK_LOG receipt
# MODE=dry (default) | live    LIMIT=None    AUTHORIZED: jesse@optiplex3060 cron
set -euo pipefail

MODE="${MODE:-dry}"
STATE_DIR="$HOME/openroot/oscillator/sovereign_optiplex"
LEDGER="$STATE_DIR/proven_proof_chain.jsonl"
WORKLOG="$HOME/openroot/WORK_LOG.md"
TS="$(date -u +%Y%m%dT%H%M%SZ)"

echo "[SRV1] MODE=$MODE TS=$TS"
[ -f "$LEDGER" ] || { echo "[SRV1] FAIL: ledger missing: $LEDGER"; exit 1; }

# verify chain via the oscillator's own verifier (reuse, don't rebuild)
OUT="$(python3 - "$LEDGER" <<'PYV_EOF'
import json, sys, hashlib
def sha_json(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
path, head, count, errs = sys.argv[1], "0"*64, 0, []
try:
    for i, ln in enumerate(l for l in open(path, encoding="utf-8") if l.strip()):
        rec = json.loads(ln)
        if rec.get("prev_proof_hash", "") != head:
            errs.append(f"line {i+1}: prev_proof_hash mismatch"); break
        core = {k: v for k, v in rec.items() if k != "proof_hash"}
        if sha_json(core) != rec.get("proof_hash", ""):
            errs.append(f"line {i+1}: proof_hash mismatch"); break
        head = rec["proof_hash"]; count += 1
except Exception as e:
    errs.append(str(e))
print(f"{count}\t{head[:12]}\t{'INTACT' if not errs else 'BROKEN'}\t{errs[:1]}")
PYV_EOF
)"
PROVEN="$(echo "$OUT" | cut -f1)"
HEAD_PH="$(echo "$OUT" | cut -f2)"
STATUS="$(echo "$OUT" | cut -f3)"
echo "[SRV1] proven=$PROVEN head=$HEAD_PH status=$STATUS"

RECEIPT="### $TS — sovereign oscillator chain receipt (basis=measured)
- chain=$STATUS proven=$PROVEN head_ph=$HEAD_PH source=bin/sovereign_receipt_v1.sh"

if [ "$MODE" = "live" ]; then
    printf '%s\n' "$RECEIPT" >> "$WORKLOG"
    echo "[SRV1] LIVE: receipt appended to WORK_LOG.md"
else
    echo "[SRV1] DRY: receipt would be:"
    printf '%s\n' "$RECEIPT"
fi
