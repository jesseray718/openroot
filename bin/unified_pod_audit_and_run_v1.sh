#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/openroot"

if [ -f "$HOME/.config/openroot/keys.env" ]; then
  set -a
  # shellcheck disable=SC1091
  source "$HOME/.config/openroot/keys.env"
  set +a
fi

echo "=== 1. ENDPOINT & DOSSIER PROVIDER AUDIT ==="
python3 - <<'PY'
import json, os, urllib.request
from pathlib import Path

endpoints = {}
for url in [
    "http://127.0.0.1:8080/health",
    "http://127.0.0.1:8012/health",
    "http://127.0.0.1:11434/api/tags",
]:
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            endpoints[url] = f"UP:{r.status}"
    except Exception as e:
        endpoints[url] = f"DOWN:{type(e).__name__}"

dpath = Path.home() / "openroot/state/competency_pod/dossier_out.jsonl"
recent = []
if dpath.exists():
    for ln in dpath.read_text(encoding="utf-8").splitlines()[-12:]:
        if ln.strip():
            r = json.loads(ln)
            recent.append({
                "qid": r.get("qid"),
                "hits": r.get("fts_hits"),
                "provider": r.get("provider"),
                "ms": r.get("elapsed_ms"),
                "cell": r.get("crystallized_cell_id"),
            })

or_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
print(json.dumps({
    "endpoints": endpoints,
    "openrouter_key_present": bool(or_key and or_key != "sk-or-v1-your-real-key"),
    "openrouter_chain": os.environ.get("OPENROUTER_MODEL_CHAIN", ""),
    "recent_dossier_runs": recent,
}, indent=2))
PY

echo "=== 2. WIRE COMPETENCY POD INTO FTS5_BM25_DOSSIER.PY ==="
python3 - <<'PY'
from pathlib import Path

p = Path.home() / "openroot/bin/fts5_bm25_dossier.py"
if p.exists():
    src = p.read_text(encoding="utf-8")
    needle = 'Path.home() / ".local/state/openroot-fulltext-v2"'
    if "openroot/state/competency_pod" not in src and needle in src:
        src = src.replace(needle, needle + ',\n        Path.home() / "openroot/state/competency_pod"', 1)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(src, encoding="utf-8")
        tmp.chmod(0o755)
        tmp.replace(p)
        print("PATCHED_FTS5_BM25_DOSSIER_ROOTS")
    else:
        print("FTS5_BM25_DOSSIER_ROOTS_READY")
else:
    print("MISSING_FTS5_BM25_DOSSIER")
PY

echo "=== 3. RUN COMPETENCY POD LOOP (LOCAL :8080 FIRST + CLOUD FALLBACK + CRYSTALLIZE) ==="
if [ -f "$HOME/openroot/bin/competency_pod_loop_v1.py" ] && [ -f "$HOME/openroot/state/competency_pod/questions.jsonl" ]; then
  python3 "$HOME/openroot/bin/competency_pod_loop_v1.py" \
    --seed-defaults \
    --cloud-fallback \
    --crystallize
else
  echo "SKIP_POD_LOOP: missing competency_pod_loop_v1.py or questions.jsonl"
fi

echo "=== 4. VERIFY POD CELLS & BLAKE2B-256 MAX-LEVERAGE CHAIN ==="
python3 - <<'PY'
import hashlib, json, sqlite3
from pathlib import Path

db = Path.home() / "openroot/state/competency_pod/aerocement_commons_v1.sqlite"
cell_counts = []
if db.exists():
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    cell_counts = [
        {"wave": w, "basis": b, "count": c}
        for w, b, c in con.execute(
            "SELECT wave, basis, COUNT(*) FROM cells GROUP BY wave, basis ORDER BY wave, basis"
        ).fetchall()
    ]
    con.close()

def h256(obj: dict) -> str:
    clean = {k: v for k, v in obj.items() if k != "ph"}
    return hashlib.blake2b(json.dumps(clean, sort_keys=True).encode("utf-8"), digest_size=32).hexdigest()

lp = Path.home() / "openroot/state/max_leverage/max_leverage_ledger.jsonl"
entries, bad, prev = 0, 0, None
if lp.exists():
    lines = [ln for ln in lp.read_text(encoding="utf-8").splitlines() if ln.strip()]
    entries = len(lines)
    for ln in lines:
        rec = json.loads(ln)
        if rec.get("ph") != h256(rec) or rec.get("prev") != prev:
            bad += 1
        prev = rec.get("ph")

print(json.dumps({
    "pod_cells": cell_counts,
    "max_leverage_ledger": {
        "entries": entries,
        "chain_mismatches": bad,
        "head_hash": prev,
    },
}, indent=2))
PY

echo "=== 5. INSPECT SHIP_GREEN_SQUASH_V4 & ACTIVE BROAD-STAGING SCRIPTS (READ-ONLY) ==="
if [ -f "$HOME/openroot/bin/ship_green_squash_v4.sh" ]; then
  echo "--- ship_green_squash_v4.sh (head 35 lines) ---"
  head -n 35 "$HOME/openroot/bin/ship_green_squash_v4.sh"
fi

python3 - <<'PY'
import re, subprocess
from pathlib import Path

home = Path.home()
candidates = []
for base in [home / "bin", home / "openroot", home / "github/openroot"]:
    if not base.exists():
        continue
    for p in base.rglob("*"):
        if not p.is_file() or p.suffix not in {".sh", ".py"}:
            continue
        if any(part in {".git", "attic", "workareas", "__pycache__"} for part in p.parts):
            continue
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if re.search(r"git\s+(add\s+(-A|--all|\.)|commit\s+-[a-zA-Z]*a)", txt):
            candidates.append(p)

cron = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
ps = subprocess.run(["ps", "aux"], capture_output=True, text=True).stdout
timers = subprocess.run(["systemctl", "list-timers", "--all", "--no-pager"], capture_output=True, text=True).stdout

active_hits = []
for p in sorted(set(candidates)):
    name = p.name
    where = []
    if name in cron:
        where.append("crontab")
    if name in ps:
        where.append("ps")
    if name in timers:
        where.append("systemd_timer")
    if where:
        active_hits.append({"script": str(p), "referenced_in": where})

print(f"Total broad-staging scripts scanned: {len(set(candidates))}")
print("Active in cron/ps/timers:", active_hits if active_hits else "NONE")
PY

echo "UNIFIED_POD_AUDIT_AND_RUN_DONE"
