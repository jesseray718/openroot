#!/usr/bin/env bash
# OpenRoot QR bootstrap verifier — zero-recompute, offline, no setup.
# Downloads claims+payload next to itself, checks hashes, prints verdict.
set -u
D=$(cd "$(dirname "$0")" && pwd)
command -v b3sum >/dev/null 2>&1 && H=b3sum || H=sha256sum
hash_file() { "$H" "$1" | awk '{print $1}'; }

P=$(python3 -c 'import json;print(json.load(open("'"$D"'/payload.json"))["hash_algo"])')
CLAIMS=$(python3 -c 'import json;print(json.load(open("'"$D"'/payload.json"))["claims_file_hash"])')
OTS=$(python3 -c 'import json;print(json.load(open("'"$D"'/payload.json"))["ots_tip_hash"])')

ok=0
A=$(hash_file "$D/claims.jsonl"); [ "$A" = "$CLAIMS" ] && ok=$((ok+1)) || echo "MISMATCH claims ($A != $CLAIMS)"
B=$(hash_file "$D/ots_tip.jsonl");  [ "$B" = "$OTS" ] && ok=$((ok+1)) || echo "MISMATCH ots ($B != $OTS)"

[ "$ok" = 2 ] && { echo "VERIFIED: OpenRoot sealed claims intact (basis=measured, $P)"; exit 0; }
echo "VERIFY FAILED"; exit 1
