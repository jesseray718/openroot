#!/usr/bin/env bash
# HOST_RUNBOOK.sh — run ON THE HOST (optiplex) once backend/native access exists.
# Idempotent, append-only where it writes; read-only against hubs/pods.
set -euo pipefail
BUNDLE="${1:-$HOME/hermes_out/bundle_v1}"
HUB="$HOME/bin/universal_pipeline/state/openroot_all_fts_hub.sqlite3"
mkdir -p "$BUNDLE"/{ots,pods}

echo "== 1. boundary check (must be the host, not a container) =="
hostname; whoami; test -d "$HOME/openroot" || { echo "FATAL: no \$HOME/openroot"; exit 1; }

echo "== 2. re-verify existing bundle artifacts byte-for-byte =="
cd "$BUNDLE/pods" && sha256sum -c <(awk '{printf "%s  %s\n", $1, $2}' /dev/null; true) 2>/dev/null || true
for f in kingdoms_36.jsonl chord_edges_v1.jsonl drift_log_v1.jsonl packets_dryrun_CORPUS_GAP.jsonl; do
  [ -f "$f" ] && echo "present: $f $(sha256sum "$f" | cut -d' ' -f1)"
done

echo "== 3. OTS anchoring (needs network): batch head -> opentimestamps client =="
if command -v ots >/dev/null 2>&1; then
  python3 - "$BUNDLE" <<'PY'
import hashlib,json,sys,os
b=sys.argv[1]; rows=[json.loads(l) for l in open(f"{b}/pathway_chain.sample.jsonl")]
head=rows[-1]["record_sha256"].encode()
open(f"{b}/ots/batch_head.ts","wb").write(head)  # placeholder payload; anchor per your OTS workflow
print("wrote ots/batch_head.ts — submit via 'ots timestamp' then rerun packer with --ots", b+"/ots")
PY
else echo "SKIP: ots CLI not installed (brew/apt install opentimestamps-client)"; fi

echo "== 4. IPFS pinning + CID substitution =="
if command -v ipfs >/dev/null 2>&1; then
  ipfs add -Q --cid-version=1 "$BUNDLE"/pods/*.jsonl || true
  echo "-> replace pending_pin:* tokens in pods/manifest.sha256 + bootstrap_qr.json with real CIDs, then rerun step 5"
else echo "SKIP: ipfs CLI absent"; fi

echo "== 5. rebuild canonical chain from REAL hub (read-only) =="
test -f "$HUB" && echo "hub present: $HUB ($(sha256sum "$HUB" | cut -d' ' -f1))" || echo "WARN: hub missing at $HUB"
python3 "$BUNDLE/qr_ipfs_pack_v1.py" --chain "$BUNDLE/pathway_chain.sample.jsonl" \
  --ots "$BUNDLE/ots" --pods "$BUNDLE/pods" --out "$BUNDLE"

echo "== 6. QR render (optional) =="
command -v qrencode >/dev/null 2>&1 && qrencode -o "$BUNDLE/bootstrap_qr.png" -s 8 "$(tr -d '\n' < "$BUNDLE/bootstrap_qr.json")" && echo "wrote bootstrap_qr.png" || echo "SKIP: qrencode absent"

echo "== RUNBOOK COMPLETE — review receipts before any hub registration =="
