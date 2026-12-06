#!/usr/bin/env bash
set -eu
echo "=== widen the pod search ==="
find "$HOME" -maxdepth 6 \( -name "*.pod.sqlite3" -o -name "*pod*.sqlite3" -o -name "*cheatsheets*" \) \
  ! -path "*/node_modules/*" ! -path "*/.ollama/*" 2>/dev/null | sort
echo "=== identify the mystery pod: what taxon/corpus is it? ==="
python3 - "$HOME/openroot/pods/cells.pod.sqlite3" <<'PY'
import sqlite3, sys
db = sqlite3.connect(sys.argv[1]); c = db.cursor()
cols = [r[1] for r in c.execute("PRAGMA table_info(cell)")]
print("cell columns:", cols)
try:
    for row in c.execute("SELECT * FROM taxon LIMIT 12"): print("taxon:", row)
except Exception as e: print("taxon probe:", e)
for row in c.execute("SELECT filepath FROM cell LIMIT 5" if "filepath" in cols
                     else "SELECT * FROM cell LIMIT 2"): print("sample:", row)
PY
echo "=== check the ledger for the real pod's path (it was sealed in receipts) ==="
grep -o '"pod[^,}]*"' analysis/*/capsule/ledger/query_pathways.jsonl 2>/dev/null | sort -u | head
grep -rho 'cheatsheets[^"]*' --include="*.jsonl" --include="*.md" . 2>/dev/null | sort -u | head
