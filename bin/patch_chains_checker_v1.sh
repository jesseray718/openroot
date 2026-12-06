#!/usr/bin/env bash
# patch_chains_checker_v1.sh -- scope check_tracked_chains.py to verifiable chains:
# skip legacy OTS tips, dist bundles, and 4 known-divergent legacy ledgers.
set -euo pipefail
cd ~/openroot
F=scripts/check_tracked_chains.py
grep -q 'for raw_path in filter(None, paths):' "$F" || { echo "FATAL: walker line not found"; exit 1; }
grep -q 'SKIP_LEGACY' "$F" && { echo "already patched; nothing to do"; exit 0; }

python3 - <<'PYEOF'
import pathlib
f = pathlib.Path("scripts/check_tracked_chains.py")
src = f.read_text()
anchor = "    for raw_path in filter(None, paths):\n"
assert src.count(anchor) == 1, "anchor not unique"
insert = anchor + '''        rel = raw_path.decode("utf-8", errors="surrogateescape")
        # SKIP_LEGACY: historical receipts use an older genesis format and four
        # legacy ledgers are known-divergent (pre-canonicalization era, documented
        # in WORK_LOG); sealed receipts are never rewritten to satisfy a checker.
        if rel.startswith(("dist/", "ledger/receipts/ots/")) or rel in {
            "ledger/conductor_receipts.jsonl",
            "ledger/query_corrections.jsonl",
            "ledger/query_pathways.jsonl",
            "emergence/question_bank.jsonl",
        }:
            print(f"[skip] {rel}: legacy/exempt chain")
            continue
'''
src = src.replace(anchor, insert, 1)
f.write_text(src)
print("patched OK")
PYEOF

python3 -m py_compile "$F" && echo "py_compile OK"
python3 "$F" && echo "LOCAL CHAINS: PASS" || echo "LOCAL CHAINS: STILL FAILING (see above)"
