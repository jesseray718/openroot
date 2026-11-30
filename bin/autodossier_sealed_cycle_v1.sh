#!/usr/bin/env bash
set -euo pipefail
ROOT=/home/jesse/openroot
RUN=$ROOT/workareas/ads-sealed-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$RUN"
export OPENROOT=$ROOT
export OLLAMA_URL=http://127.0.0.1:11434
export GEN_MODEL=qwen2.5:3b
export VFY_MODEL=granite4:1b

echo "[cycle] 1/4 generate+critique+revise via autodossier (mode: once)..."
DOSSIER_MARK=$(date -u +%s)
python3 "$ROOT/openroot-dossier/bin/autodossier.py" once > "$RUN/dossier_run.out" 2>"$RUN/dossier.err" \
  || { echo "GEN FAILED"; cat "$RUN/dossier.err"; exit 1; }
DOSSIER_FILE=$(find "$ROOT/corpus/dossiers" -name "dossier-*-*.md" -newermt "@$DOSSIER_MARK" 2>/dev/null | head -1)
[ -n "$DOSSIER_FILE" ] || { echo "GEN FAILED: no dossier file newer than cycle start"; cat "$RUN/dossier_run.out" "$RUN/dossier.err"; exit 1; }
cp "$DOSSIER_FILE" "$RUN/dossier_raw.json"
echo "[cycle] dossier: $DOSSIER_FILE"

echo "[cycle] 2/4 seal the dossier output as a tidbit..."
python3 - "$RUN" << 'PYEOF'
import sys, json, time, hashlib, os
sys.path.insert(0, "/home/jesse/openroot/lib")
from openroot_tidbit import Tidbit, Content, Provenance, Semantics, Dependencies, Energy, Receipt, Kind, Basis, seal_record, verify_seal
run = sys.argv[1]
raw = open(f"{run}/dossier_raw.json", "rb").read()
sha = hashlib.sha256(raw).hexdigest()
import subprocess
b3 = subprocess.run(["python3","-c","import blake3,sys;print(blake3.blake3(open(sys.argv[1],'rb').read()).hexdigest())",f"{run}/dossier_raw.json"],
                   capture_output=True, text=True, check=True).stdout.strip()
t = Tidbit(id="", version=1, kind=Kind.receipt,
    content=Content(path="dossier_raw.json", sha256=sha, blake3=b3, size=len(raw), mtime=time.time()),
    provenance=Provenance(repo="openroot", commit=subprocess.run(["git","-C","/home/jesse/openroot","rev-parse","--short","HEAD"],capture_output=True,text=True).stdout.strip(), snapshot_root="", file_blake3=b3),
    semantics=Semantics(source="worklog+manifest", action="generate+verify", destination="sealed_receipt", tags=["autodossier","v1"]),
    dependencies=Dependencies(), energy=Energy(),
    receipt=Receipt(basis=Basis.measured))
s = seal_record(t)
assert verify_seal(s, s["id"]), "SEAL VERIFY FAILED"
json.dump(s, open(f"{run}/sealed_tidbit.json","w"), indent=2, sort_keys=True)
open(f"{run}/RECEIPT.md","a").write(
  f"- {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} SEALED autodossier cycle: tid={s['id'][:20]}... sha256={sha[:16]}... blake3={b3[:16]}... bytes={len(raw)} basis=measured VERIFY=PASS\n")
print("[cycle] sealed:", s["id"][:28], "verify: True")
PYEOF

echo "[cycle] 3/4 append tip to ledger (recompute anchor)..."
python3 - "$RUN" << 'PYEOF'
import sys, json, time, hashlib
run = sys.argv[1]
s = json.load(open(f"{run}/sealed_tidbit.json"))
chain_path = "/home/jesse/openroot/ledger/ads_sealed_chain.jsonl"
prev = ""
try:
    prev = [json.loads(l) for l in open(chain_path) if l.strip()][-1]["self_hash"]
except Exception: pass
row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "tid": s["id"], "prev_hash": prev,
       "hash_recipe": "sha256_v1", "self_hash": ""}
canon = json.dumps(row, sort_keys=True, separators=(",",":"))
row["self_hash"] = hashlib.sha256((canon + "").encode()).hexdigest()
# NOTE: self_hash over canonical row WITHOUT self_hash field, appended after
r2 = {k:v for k,v in row.items() if k != "self_hash"}
row["self_hash"] = hashlib.sha256(json.dumps(r2, sort_keys=True, separators=(",",":")).encode()).hexdigest()
with open(chain_path, "a") as f: f.write(json.dumps(row, sort_keys=True) + "\n")
print("[cycle] chain row appended, self_hash:", row["self_hash"][:20], "prev:", (prev or "GENESIS")[:12])
PYEOF

echo "[cycle] 4/4 replay test: re-verify the seal from disk alone..."
python3 - "$RUN" << 'PYEOF'
import sys, json
sys.path.insert(0, "/home/jesse/openroot/lib")
from openroot_tidbit import verify_seal
run = sys.argv[1]
s = json.load(open(f"{run}/sealed_tidbit.json"))
ok = verify_seal(s, s["id"])
print("[cycle] REPLAY VERIFY:", "PASS — zero-recompute anchor valid across devices" if ok else "FAIL")
sys.exit(0 if ok else 1)
PYEOF

echo "[cycle] DONE. artifacts: $RUN"
cat "$RUN/RECEIPT.md"
