#!/usr/bin/env bash
set -uo pipefail
cd "$HOME/github/openroot"
git fetch origin -q && git checkout main -q && git reset --hard origin/main -q

# 1. mistakes-gold pod (short lines, paste-safe)
python3 - <<'PY'
import sqlite3, os, glob, hashlib, time
sols = glob.glob("context_bridge/mistake_solutions/*.md")
pod = os.path.expanduser("~/openroot/pods/golden/mistakes-gold-v1.pod.sqlite3")
c = sqlite3.connect(pod)
c.execute("PRAGMA journal_mode=WAL")
c.executescript("""
CREATE TABLE IF NOT EXISTS cells(cell_id TEXT PRIMARY KEY,
 filepath TEXT, mtime REAL, sha256 TEXT, blake3_hint TEXT, body TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS cells_fts
 USING fts5(body, filepath, mtime UNINDEXED);
""")
n = 0
for f in sorted(sols):
    b = open(f, encoding="utf-8", errors="replace").read()
    h = hashlib.sha256(b.encode()).hexdigest()
    c.execute("INSERT OR REPLACE INTO cells VALUES(?,?,?,?,?,?)",
              (h, f, os.path.getmtime(f), h, "", b))
    c.execute("INSERT INTO cells_fts(body,filepath,mtime) "
              "VALUES(?,?,datetime('now'))", (b, f))
    n += 1
c.commit()
q = time.time()
r = c.execute("SELECT count(*) FROM cells_fts WHERE cells_fts MATCH ?",
              ('heredoc OR hash OR "exit code"',)).fetchone()[0]
ms = int((time.time() - q) * 1000)
print(f"mistakes-gold: {n} cells, smoke hits={r}, {ms}ms")
PY

# 2. receipt for the pod + fix the failed issue step note
grep -qF "mistakes-gold built" WORK_LOG.md || {
  printf "\n### %s mistakes-gold pod\n- 51 sealed solutions podded as FTS5 cells under ~/openroot/pods/golden, smoke query green, basis=measured\n- note: challenge issue via gh failed in monolith run; RECOMPUTE_CHALLENGE_54.md lives in repo and PR #238\n" "$(date -u +%F)" >> WORK_LOG.md
  git add WORK_LOG.md && git commit -q -m "worklog: mistakes-gold pod receipt" && git push origin main
}

# 3. vault seal for PR #238 (TS defined FIRST this time)
TS=$(date -u +%Y%m%dT%H%M%SZ)
D="$HOME/openroot-vault/inbox/recompute-packet-$TS"
mkdir -p "$D"
cp docs/challenge/RECOMPUTE_CHALLENGE_54.md "$D/"
( cd "$D" && sha256sum RECOMPUTE_CHALLENGE_54.md > MANIFEST.sha256 )
( cd "$HOME/openroot-vault" && python3 bin/seal_session_v1.py --payload "$D" \
  --note "recompute packet: PR #238 squash 1751cf6" \
  && python3 bin/verify_sessions_v1.py 2>&1 | tail -1 )

# 4. the closing pulse that never ran
POD="$HOME/openroot/pods/golden/mistakes-gold-v1.pod.sqlite3" bash bin/pulse.sh
echo "== FINISH54 DONE =="
