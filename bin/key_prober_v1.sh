#!/usr/bin/env bash
set -eu
POD="$HOME/pods/cheatsheets-20261128-045116.pod.sqlite3"
python3 - "$POD" <<'PY'
import sqlite3, sys
db = sqlite3.connect(sys.argv[1]); c = db.cursor()
probes = {
 "q01": "11434 ollama port",
 "q02": "vulnerability disclosure first step",
 "q03": "tailscale ssh keepalive",
 "q04": "heredoc bash -n gate",
 "q05": "sha256 hashlib read loop",
 "q06": "esp32 mesh tcp",
 "q07": "lubuntu harden",
 "q08": "prompt local model context only",
 "q09": "zirconia AR glass GFRC",
 "q10": "blake3 throughput optiplex",
}
for qid, terms in probes.items():
    hits = []
    for w in terms.split():
        try:
            r = c.execute("SELECT tid FROM cell_fts WHERE cell_fts MATCH ? LIMIT 3", (w,)).fetchall()
            hits += [h[0][:12] for h in r]
        except Exception as e:
            hits.append("ERR:"+str(e)[:20])
    print(qid, "->", ", ".join(sorted(set(hits))[:4]) or "NO MATCH (adversarial OK)")
PY
