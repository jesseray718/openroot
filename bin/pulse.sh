#!/usr/bin/env bash
# OpenRoot daily pulse: git / chain / retrieval / pathway chain, one command.
set -uo pipefail
POD="${POD:-$HOME/.local/state/openroot-fulltext-v2/knowledge.pod.sqlite3}"

echo "── git ──"
cd "$HOME/github/openroot" && git fetch origin -q && git log --oneline -1
[ -z "$(git status --porcelain | grep -v "^??")" ] && echo "tree: clean" || echo "tree: DIRTY ($(git status --porcelain | grep -vc "^??") modified)"

echo "── vault chain ──"
cd "$HOME/openroot-vault" && python3 bin/verify_sessions_v1.py 2>&1 | tail -1

echo "── retrieval ──"
POD="$POD" python3 - <<PY
import os, sqlite3, time
p = os.environ["POD"]
try:
    t = time.time()
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    c.execute("PRAGMA query_only=ON")
    n = c.execute("SELECT count(*) FROM words WHERE words MATCH ?",
                  ("aerocement OR blake2b",)).fetchone()[0]
    print(f"fts: {n} hits, {int((time.time()-t)*1000)}ms ({os.path.basename(p)})")
    if n == 0: print("WARN: zero hits — index empty?")
except sqlite3.OperationalError as e:
    print(f"FTS FAIL: {e} — check POD={p}")
PY

echo "── pathway chain ──"
cd "$HOME/github/openroot" && python3 bin/verify_pathway_chain_v2.py 2>&1 | tail -1
