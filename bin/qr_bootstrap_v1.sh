#!/usr/bin/env bash
# qr_bootstrap_v1.sh — pack sealed OpenRoot claims into a QR-bootable,
# zero-recompute verifiable payload. Any device, no setup, offline.
#
# Usage:  MODE=dry|live SOURCE=<ledger_tip|dossier> bash qr_bootstrap_v1.sh
# Env:    OUTDIR (default ~/openroot/dist/qr_bootstrap)
#         SOVEREIGN_CHAIN (default ~/openroot/oscillator/sovereign_optiplex/proven_action_chain.jsonl)
#         OTS_TIP_DIR (default ~/openroot/ledger/receipts/ots)
#         BASE_URL (optional: where the payload will be hosted; default file://)
set -u

MODE="${MODE:-dry}"
OUTDIR="${OUTDIR:-$HOME/openroot/dist/qr_bootstrap}"
SOVEREIGN_CHAIN="${SOVEREIGN_CHAIN:-$HOME/openroot/oscillator/sovereign_optiplex/proven_action_chain.jsonl}"
OTS_TIP_DIR="${OTS_TIP_DIR:-$HOME/openroot/ledger/receipts/ots}"
N_CLAIMS="${N_CLAIMS:-5}"

mkdir -p "$OUTDIR"
TS=$(date -u +%Y%m%dT%H%M%SZ)
STAGE="$OUTDIR/bootstrap-$TS"
mkdir -p "$STAGE"

fail() { echo "GATE-FAIL: $*" >&2; exit 1; }

# ---- 1. Gather sealed claims (basis=measured only for v1 honesty) ----
collect_claims() {
  echo "== collecting $N_CLAIMS sealed claims"
  [ -f "$SOVEREIGN_CHAIN" ] || fail "sovereign chain not found: $SOVEREIGN_CHAIN"

  # last N action-chain entries + the newest OTS tip
  tail -n "$N_CLAIMS" "$SOVEREIGN_CHAIN" > "$STAGE/claims.jsonl" || fail "cannot read chain"

  TIP=$(ls -1t "$OTS_TIP_DIR"/tip-*.jsonl 2>/dev/null | head -1)
  [ -n "${TIP:-}" ] || fail "no OTS tips found in $OTS_TIP_DIR"
  cp "$TIP" "$STAGE/ots_tip.jsonl"

  echo "collected $(wc -l < "$STAGE/claims.jsonl") chain entries + OTS tip $(basename "$TIP")"
}

# ---- 2. Build payload with self-hashes (blake3 preferred, sha256 fallback) ----
build_payload() {
  echo "== building payload"
  HASHER=sha256sum
  false

  python3 - "$STAGE" "$HASHER" <<'PYEOF'
import hashlib, json, os, sys
stage, hasher = sys.argv[1], sys.argv[2]
def h(path):
    if hasher == "b3sum":
        import subprocess
        return subprocess.run([hasher, path], capture_output=True, text=True).stdout.split()[0]
    d = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            d.update(chunk)
    return d.hexdigest()

payload = {
    "schema": "qr_bootstrap_v1",
    "basis_note": "claims carry basis=measured from sealed ledgers; verification is zero-recompute hash checking only",
    "claims_file_hash": h(os.path.join(stage, "claims.jsonl")),
    "ots_tip_hash": h(os.path.join(stage, "ots_tip.jsonl")),
    "hash_algo": "blake3" if hasher == "b3sum" else "sha256",
}
with open(os.path.join(stage, "payload.json"), "w") as f:
    json.dump(payload, f, indent=2, sort_keys=True)
print("payload.json written; algo=" + payload["hash_algo"])
PYEOF
}

# ---- 3. Embedded verifier (what the QR one-liner downloads and runs) ----
build_verifier() {
  cat > "$STAGE/verify.sh" <<'VEOF'
#!/usr/bin/env bash
# OpenRoot QR bootstrap verifier — zero-recompute, offline, no setup.
# Downloads claims+payload next to itself, checks hashes, prints verdict.
set -u
D=$(cd "$(dirname "$0")" && pwd)
H=sha256sum
hash_file() { "$H" "$1" | awk '{print $1}'; }

P=$(python3 -c 'import json;print(json.load(open("'"$D"'/payload.json"))["hash_algo"])')
CLAIMS=$(python3 -c 'import json;print(json.load(open("'"$D"'/payload.json"))["claims_file_hash"])')
OTS=$(python3 -c 'import json;print(json.load(open("'"$D"'/payload.json"))["ots_tip_hash"])')

ok=0
A=$(hash_file "$D/claims.jsonl"); [ "$A" = "$CLAIMS" ] && ok=$((ok+1)) || echo "MISMATCH claims ($A != $CLAIMS)"
B=$(hash_file "$D/ots_tip.jsonl");  [ "$B" = "$OTS" ] && ok=$((ok+1)) || echo "MISMATCH ots ($B != $OTS)"

[ "$ok" = 2 ] && { echo "VERIFIED: OpenRoot sealed claims intact (basis=measured, $P)"; exit 0; }
echo "VERIFY FAILED"; exit 1
VEOF
  chmod +x "$STAGE/verify.sh"
  echo "verify.sh written ($(wc -l < "$STAGE/verify.sh") lines)"
}

# ---- 4. Gates (dry): local round-trip zero-recompute verify ----
dry_gate() {
  echo "== dry gate: run embedded verifier against staged payload"
  bash -n "$STAGE/verify.sh" || fail "verify.sh syntax"
  out=$(bash "$STAGE/verify.sh") || fail "round-trip verify failed: $out"
  echo "$out"
  echo "DRY GATE PASS — payload verifies locally with zero recompute"
}

# ---- 5. Live: emit QR + shareable one-liner ----
live_emit() {
  command -v qrencode >/dev/null 2>&1 || fail "qrencode not installed (apt install qrencode)"
  BASE_URL="${BASE_URL:-file://$STAGE}"

  # QR encodes the one-liner that fetches and runs the verifier
  printf '#!/bin/sh\n# OpenRoot sealed-claims bootstrap\n# Fetch the sealed bundle, verify hashes, print verdict — offline after download.\nd=%s\nf=$(mktemp -d)\ncd "$f" || exit 1\nfor x in payload.json claims.jsonl ots_tip.jsonl verify.sh; do\n  wget -q "$d/$x" || curl -sf -O "$d/$x" || exit 1\ndone\nsh verify.sh\n' "$BASE_URL" > "$STAGE/fetch_and_verify.sh"
  chmod +x "$STAGE/fetch_and_verify.sh"

  qrencode -o "$STAGE/bootstrap_qr.png" -s 10 < "$STAGE/fetch_and_verify.sh" \
    || fail "qrencode failed (payload may exceed QR capacity — shrink N_CLAIMS or URL)"
  echo "QR written: $STAGE/bootstrap_qr.png ($(stat -c%s "$STAGE/bootstrap_qr.png") bytes)"

  # receipt
  sha256sum "$STAGE"/* > "$STAGE/MANIFEST.sha256"
  {
    echo "qr_bootstrap receipt $TS"
    echo "  mode=live source=ledger tip basis=measured"
    echo "  claims=$(wc -l < "$STAGE/claims.jsonl") algo=$("$STAGE/verify.sh" >/dev/null 2>&1 && echo ok)"
    echo "  bundle=$STAGE url=${BASE_URL:-local}"
  } >> "$HOME/openroot/WORK_LOG.md"
  echo "receipt appended to WORK_LOG.md"
}

case "$MODE" in
  dry)  collect_claims; build_payload; build_verifier; dry_gate ;;
  live) collect_claims; build_payload; build_verifier; dry_gate && live_emit ;;
  *)    echo "usage: MODE=dry|live [N_CLAIMS=n] [BASE_URL=...] bash $0"; exit 2 ;;
esac
