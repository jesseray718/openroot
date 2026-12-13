#!/usr/bin/env bash
set -euo pipefail
[ -d /home/jesse/openroot ] || { echo "WRONG HOST - run on optiplex"; exit 1; }
MODE=${MODE:-live}
TS=$(date -u +%Y%m%dT%H%M%SZ)
OUT=$HOME/openroot/pods/git-history-$TS.pod.sqlite3
PODS=$HOME/openroot/pods

echo "== GIT HISTORY POD v2 (deduped repos) $TS MODE=$MODE =="

python3 - "$MODE" "$OUT" "$PODS" <<'PYEOF'
import hashlib, os, sqlite3, subprocess, sys
mode, out, pods = sys.argv[1:5]

repos = set()
gh = "/home/jesse/github"
if os.path.isdir(gh):
    for d in sorted(os.listdir(gh)):
        if os.path.isdir(os.path.join(gh, d, ".git")):
            repos.add(os.path.abspath(os.path.join(gh, d)))
repos.add("/home/jesse/openroot")

total = 0; rows = []; seen = set()
for repo in sorted(repos):
    name = os.path.basename(repo)
    try:
        log = subprocess.run(["git","-C",repo,"log","--pretty=format:%H%x01%cs%x01%an%x01%s"],
                             capture_output=True, text=True, timeout=60).stdout
    except Exception as e:
        print(f"SKIP {name}: {e}"); continue
    commits = [l.split(chr(1)) for l in log.splitlines() if chr(1) in l]
    new = 0
    for sha, date, author, subj in commits:
        if sha in seen: continue          # skip cross-listed/duplicated history
        seen.add(sha)
        text = f"{name} commit {sha[:12]} {date} {author}: {subj}"
        b2 = hashlib.blake2b(text.encode(), digest_size=32).hexdigest()
        s2 = hashlib.sha256(text.encode()).hexdigest()
        rows.append((name, f"commit:{sha}", text, date, b2, s2)); new += 1
    total += new
    print(f"{name}: {new} commits")

print(f"TOTAL UNIQUE COMMITS: {total}")
if mode == "dry": print("DRY - no pod written"); sys.exit(0)

db = sqlite3.connect(out)
db.executescript("""
CREATE TABLE IF NOT EXISTS cells (
  cell_id INTEGER PRIMARY KEY,
  pod_name TEXT, source_path TEXT, text TEXT,
  created_at TEXT, blake2b TEXT, sha256 TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS words USING fts5(
  source_path, text, tokenize='porter');
""")
db.executemany("INSERT INTO cells (pod_name, source_path, text, created_at, blake2b, sha256) VALUES (?,?,?,?,?,?)", rows)
db.executemany("INSERT INTO words (source_path, text) VALUES (?,?)", [(r[1], r[2]) for r in rows])
db.commit()
n = db.execute("SELECT count(*) FROM cells").fetchone()[0]
db.close()
print(f"POD WRITTEN: {out} cells={n}")

man = os.path.join(pods, "git_history.MANIFEST.sha256")
with open(out,"rb") as pf:
    h = hashlib.sha256(pf.read()).hexdigest()
with open(man,"a") as f:
    f.write(h + "  " + os.path.basename(out) + "\n")
print(f"MANIFEST APPENDED: {man} ({h[:12]}...)")
PYEOF

# smoke test: one real query
if [ "$MODE" = "live" ] && [ -f "$OUT" ]; then
  echo "== SMOKE TEST: search 'freeze spec' =="
  sqlite3 "$OUT" "SELECT source_path, text FROM words WHERE words MATCH 'freeze OR spec' LIMIT 5;"
fi
echo "GIT-HISTORY-POD-V2-DONE MODE=$MODE basis=measured TS=$TS"
