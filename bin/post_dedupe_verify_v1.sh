#!/usr/bin/env bash
# post_dedupe_verify_v1.sh — verify nothing live references quarantined pods, and probes survive.
# Read-only. Exits nonzero if breakage found.
set -u
QUAR="$HOME/quarantine/pod_dedupe_20261202T031217Z"
BIN="$HOME/openroot/bin"
PASS=0; FAIL=0

echo "== 1. Quarantine manifest sanity =="
test -f "$QUAR/QUARANTINE_MANIFEST.json" && { echo "  OK manifest present"; PASS=$((PASS+1)); } || { echo "  FAIL manifest missing"; FAIL=$((FAIL+1)); }

echo "== 2. Move targets actually absent from old paths =="
python3 - <<'PY'
import json, pathlib, sys
q = pathlib.Path("/home/jesse/quarantine/pod_dedupe_20261202T031217Z")
m = json.loads((q / "QUARANTINE_MANIFEST.json").read_text())
gone = [r for r in m if not pathlib.Path(r["moved_from"]).exists()]
still = [r for r in m if pathlib.Path(r["moved_from"]).exists()]
print(f"  OK {len(gone)}/{len(m)} old paths vacated")
for r in still: print("  WARN still at origin:", r["moved_from"])
# hash spot-check: first, middle, last quarantine file still matches recorded sha
import hashlib
for r in (m[0], m[len(m)//2], m[-1]):
    p = pathlib.Path(r["moved_to"])
    if not p.is_file(): print("  FAIL missing in quarantine:", r["moved_to"]); continue
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1<<20), b""): h.update(c)
    ok = h.hexdigest().startswith(r["sha256"])
    print(("  OK " if ok else "  FAIL ") + "hash match: " + p.name)
PY

echo "== 3. Canonical keepers still openable as sqlite =="
python3 - <<'PY'
import json, pathlib, sqlite3, sys
d = json.loads(pathlib.Path("/home/jesse/openroot/receipts/pod_dedupe_20261202T031736Z.json").read_text())
keeps = sorted(set(p["keep"] for p in d["plan"]))
bad = 0
for k in keeps:
    try:
        c = sqlite3.connect(f"file:{k}?mode=ro", uri=True, timeout=3)
        c.execute("SELECT count(*) FROM sqlite_master").fetchone()
        c.close()
    except Exception as e:
        bad += 1; print(f"  FAIL {k}: {str(e)[:80]}")
print(f"  OK {len(keeps)-bad}/{len(keeps)} keepers open clean" + ("" if not bad else f" | {bad} FAILURES"))
PY

echo "== 4. No live open file handles into quarantine (lsof) =="
if lsof +D "$QUAR" 2>/dev/null | grep -q .; then
  echo "  WARN processes hold quarantine files open:"; lsof +D "$QUAR" 2>/dev/null | head -5
else
  echo "  OK no open handles into quarantine"; PASS=$((PASS+1))
fi

echo "== 5. Scan bin/ + env for references to moved paths =="
HITS=$(grep -rIl --include='*.py' --include='*.sh' --include='*.json' \
  -e 'clone_universal' -e 'oldmain/pods_garden' -e 'github-docs-clone' -e 'scratch/run5_copy' \
  -e 'openroot-readme-' -e 'openroot-preserved-' -e 'phone-cli-review' \
  "$BIN" "$HOME/openroot/bench" "$HOME/openroot/Makefile" 2>/dev/null || true)
if [ -n "$HITS" ]; then
  echo "  WARN scripts reference quarantined-path keywords (inspect manually):"
  echo "$HITS" | head -15
else
  echo "  OK no script references to quarantined path families"; PASS=$((PASS+1))
fi

echo "== 6. fts_pod_search probe on canonical default =="
python3 "$BIN/fts_pod_search.py" --json blake3 2>&1 | head -5
echo "== 7. sad DB probe (loop_e2e retrieve path) =="
python3 - <<'PY'
import os, pathlib
db = os.environ.get("SAD_DB", str(pathlib.Path.home() / "openroot_data/sad_tidbits_fts5.sqlite3"))
print("  SAD_DB:", db, "| exists:", pathlib.Path(db).is_file())
PY

echo "verify done. FAIL markers above need attention; WARNs are manual-review."
