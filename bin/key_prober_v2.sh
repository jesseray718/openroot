#!/usr/bin/env bash
set -eu
POD="$HOME/pods/cheatsheets-20261128-045116.pod.sqlite3"
python3 - "$POD" <<'PY'
import sqlite3, sys
db = sqlite3.connect(sys.argv[1]); c = db.cursor()
probes = {
 "q01": '"11434"',
 "q02": '"vulnerability disclosure"',
 "q03": '"ExitOnForwardFailure"',
 "q04": '"bash -n" AND heredoc',
 "q05": '"hashlib" AND sha256',
 "q06": '"esp32" AND mesh',
 "q07": 'lubuntu AND harden*',
 "q08": 'prompt AND context AND model',
 "q09": 'zirconia OR "AR glass" OR GFRC',
 "q10": '"blake3" AND (throughput OR optiplex)',
}
for qid, expr in probes.items():
    try:
        rows = c.execute(
            "SELECT tid, substr(body,1,220) FROM cell_fts "
            "WHERE cell_fts MATCH ? LIMIT 3", (expr,)).fetchall()
    except Exception as e:
        print(qid, "ERR", e); continue
    if not rows:
        print(qid, "-> NO PHRASE MATCH")
        continue
    for tid, body in rows:
        print(f"{qid} tid={tid}")
        print(f"    {body!r}")
PY
