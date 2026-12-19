#!/usr/bin/env bash
# WRITEBACK HOOK v1 (D15): called by crew_dispatch_v1.sh DONE branch.
# Usage: WRITEBACK_TASK_ID=<tid> writeback_hook_v1.sh [<question>] [<answer-file>]
# Promotes one task into graded_answers_v3 with the same gates as promoter v3.
set -u
TID="${WRITEBACK_TASK_ID:-${TASK_ID:-}}"
if [ -z "$TID" ]; then echo "WB-ERR missing WRITEBACK_TASK_ID (args=$*)" >&2; exit 2; fi
QTEXT="${1:-}"
AFILE="${2:-}"
POD="$HOME/openroot/pods/writeback/graded_answers_v3.pod.sqlite3"  # CANONICAL: do not relocate (promoter v3 lives here)
mkdir -p "$(dirname "$POD")"
python3 - "$TID" "$QTEXT" "$AFILE" "$POD" <<'PY'
import sys, os, sqlite3, hashlib, re, datetime
tid, qtext, afile, pod = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
if afile and os.path.isfile(afile):
    ans = open(afile, encoding="utf-8", errors="replace").read()
    src = afile
else:
    ans, src = None, None
    # workarea hunt: sanitized id
    fn = tid.replace(":", "_")
    import glob
    homes = [os.path.expanduser("~/openroot"), os.path.expanduser("~/github/openroot")]
    for h in homes:
        wa = os.path.join(h, "state/crew/workareas")
        for f in glob.glob(os.path.join(wa, "**", fn + "*"), recursive=True):
            if os.path.isfile(f):
                ans, src = open(f, encoding="utf-8", errors="replace").read(), f
                break
        if ans: break
if not ans or len(ans.strip()) < 120:
    print(f"WB-SKIP {tid[:16]} no_answer_or_too_short"); sys.exit(0)
low = ans.lower()
for p in (r"i'?m ready to assist", r"as an ai", r"how can i help", r"sure[,!]"):
    if re.search(p, low):
        print(f"WB-QUARANTINE {tid[:16]} boilerplate"); sys.exit(0)
note = os.environ.get("WB_NOTE", "")
m = re.search(r"(?:SCORE|score)[=:][ \t]*(\d{1,2})(?:/10)?\b", note or ans)
sc = int(m.group(1)) if m and int(m.group(1)) <= 10 else None
if sc is None or sc < 6:
    print(f"WB-QUARANTINE {tid[:16]} low_score({sc})"); sys.exit(0)
h = hashlib.sha256((tid + ans).encode()).hexdigest()
ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
con = sqlite3.connect(pod)
con.execute("PRAGMA journal_mode=WAL")
con.executescript("""CREATE TABLE IF NOT EXISTS cells(
  task_id TEXT UNIQUE, question TEXT, answer TEXT, accept TEXT, score INTEGER,
  source_file TEXT, sha256 TEXT, label TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS promotions(task_id TEXT PRIMARY KEY, cell_hash TEXT, created_at TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS cells_fts USING fts5(question, answer, score);""")
row = con.execute("SELECT task_id FROM promotions WHERE task_id=?", (tid,)).fetchone()
if row:
    print(f"WB-IDEMPOTENT {tid[:16]} already promoted"); sys.exit(0)
con.execute("INSERT OR IGNORE INTO cells VALUES(?,?,?,?,?,?,?,?,?)",
    (tid, qtext, ans, note, sc, src, h, "graded_task_answer_NOT_verified_fact", ts))
con.execute("INSERT OR REPLACE INTO promotions VALUES(?,?,?)", (tid, h, ts))
last = con.execute("SELECT max(rowid) FROM cells").fetchone()[0]
con.execute("INSERT INTO cells_fts(rowid, question, answer, score) SELECT ?, ?, ?, ? WHERE NOT EXISTS(SELECT 1 FROM cells_fts WHERE rowid=?)", (last, qtext, ans, sc, last))
con.commit()
print(f"WB-PROMOTED {tid[:16]} score={sc} sha={h[:12]} pod_cells={con.execute('SELECT count(*) FROM cells').fetchone()[0]}")
con.close()
PY
