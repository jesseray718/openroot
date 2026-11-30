#!/usr/bin/env bash
set -euo pipefail

ROOT=/home/jesse/openroot
LOCK=/tmp/openroot_autodossier.lock
exec 9>"$LOCK"
if ! flock -n 9; then
  echo "[cycle] another autodossier run holds $LOCK; exiting cleanly"
  exit 0
fi

RUN=$ROOT/workareas/ads-sealed-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$RUN"
export OPENROOT=$ROOT OLLAMA_URL=http://127.0.0.1:11434

GENM=${ADS_GEN:-qwen2.5:1.5b}
VFYM=${ADS_VFY:-granite4:1b}
[ -s "$ROOT/bin/ads_pathway_v2.py" ] || { echo "missing bin/ads_pathway_v2.py"; exit 1; }

echo "[cycle] 1/4 pathway lookup..."
rc=0
OUT=$(env -u GEN_MODEL -u VFY_MODEL ADS_GEN="$GENM" ADS_VFY="$VFYM" python3 "$ROOT/bin/ads_pathway_v2.py" 2>"$RUN/pathway.err") || rc=$?
echo "$OUT"
[ -s "$RUN/pathway.err" ] && cat "$RUN/pathway.err"
[ "$rc" -eq 3 ] && { echo "[cycle] REJECTED by degeneration gate - nothing sealed, nothing cached"; exit 3; }
[ "$rc" -ne 0 ] && { echo "[cycle] pathway step failed rc=$rc"; exit "$rc"; }

HIT=$(echo "$OUT" | sed -n 's/.*hit=\([01]\).*/\1/p' | tail -1)
DOSSIER=$(echo "$OUT" | sed -n 's/.*dossier=\(.*\)$/\1/p' | tail -1)
PW=$(echo "$OUT" | sed -n 's/.*pathway=\([0-9a-f]*\).*/\1/p' | tail -1)

if [ "$HIT" = "1" ]; then
  echo "[cycle] pathway HIT: verified cache replay, 0 model calls, no new chain row"
  exit 0
fi

[ -n "$DOSSIER" ] && [ -s "$DOSSIER" ] || { echo "[cycle] missing or empty dossier output: $DOSSIER"; exit 1; }
cp "$DOSSIER" "$RUN/dossier_raw.json"
export GEN_MODEL="$GENM" VFY_MODEL="$VFYM" PATHWAY="$PW"

echo "[cycle] 2/4 seal the dossier output as a tidbit..."
python3 - "$RUN" << 'PYEOF'
import sys, json, time, hashlib, os, subprocess
sys.path.insert(0, "/home/jesse/openroot/lib")
from openroot_tidbit import Tidbit, Content, Provenance, Semantics, Dependencies, Energy, Receipt, Kind, Basis, seal_record, verify_seal
run = sys.argv[1]
raw = open(f"{run}/dossier_raw.json", "rb").read()
assert len(raw) > 0, "empty dossier_raw.json"
sha = hashlib.sha256(raw).hexdigest()
import blake3
b3 = blake3.blake3(raw).hexdigest()
commit = subprocess.run(["git", "-C", "/home/jesse/openroot", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
tags = ["autodossier", "v5", "pathway=" + os.environ["PATHWAY"][:16], "gen=" + os.environ["GEN_MODEL"], "vfy=" + os.environ["VFY_MODEL"], "llm_output_unverified"]
t = Tidbit(id="", version=1, kind=Kind.receipt,
    content=Content(path="dossier_raw.json", sha256=sha, blake3=b3, size=len(raw), mtime=time.time()),
    provenance=Provenance(repo="openroot", commit=commit, snapshot_root="", file_blake3=b3),
    semantics=Semantics(source="worklog+manifest", action="generate+verify", destination="sealed_receipt", tags=tags),
    dependencies=Dependencies(), energy=Energy(),
    receipt=Receipt(basis=Basis.measured))
s = seal_record(t)
assert verify_seal(s, s["id"]), "SEAL VERIFY FAILED"
json.dump(s, open(f"{run}/sealed_tidbit.json", "w"), indent=2, sort_keys=True)
open(f"{run}/RECEIPT.md", "a").write(
  f"- {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} SEALED autodossier cycle v5: tid={s['id'][:20]}... pathway={os.environ['PATHWAY'][:16]} sha256={sha[:16]}... bytes={len(raw)} basis=measured (hashes and timings only; dossier content unverified) VERIFY=PASS\n")
print("[cycle] sealed:", s["id"][:28], "verify: True")
PYEOF

echo "[cycle] 3/4 append tip to ledger..."
python3 - "$RUN" << 'PYEOF'
import sys, json, time, hashlib
run = sys.argv[1]
s = json.load(open(f"{run}/sealed_tidbit.json"))
chain_path = "/home/jesse/openroot/ledger/ads_sealed_chain.jsonl"
prev = ""
try:
    prev = [json.loads(l) for l in open(chain_path) if l.strip()][-1]["self_hash"]
except Exception:
    pass
row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "tid": s["id"], "prev_hash": prev, "hash_recipe": "sha256_v1"}
row["self_hash"] = hashlib.sha256(json.dumps(row, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
with open(chain_path, "a") as f:
    f.write(json.dumps(row, sort_keys=True) + "\n")
print("[cycle] chain row appended, self_hash:", row["self_hash"][:20], "prev:", (prev or "GENESIS")[:12])
PYEOF

echo "[cycle] 4/4 local replay: re-verify the seal from disk alone..."
python3 - "$RUN" << 'PYEOF'
import sys, json
sys.path.insert(0, "/home/jesse/openroot/lib")
from openroot_tidbit import verify_seal
s = json.load(open(f"{sys.argv[1]}/sealed_tidbit.json"))
ok = verify_seal(s, s["id"])
print("[cycle] LOCAL REPLAY VERIFY:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
PYEOF

echo "[cycle] DONE. artifacts: $RUN"
cat "$RUN/RECEIPT.md"
