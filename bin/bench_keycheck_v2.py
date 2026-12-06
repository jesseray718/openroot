import sqlite3, sys, os
pod = os.environ.get("POD", os.path.expanduser("~/pods/cheatsheets-20261128-045116.pod.sqlite3"))
rows = [l.rstrip("\n").split("\t") for l in open(os.path.expanduser("~/openroot/bench/questions/bench10.tsv")) if l.strip()]
con = sqlite3.connect(pod)
tabs = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("tables:", tabs)
# find a table+column holding 12+ hex-ish ids
tid_col = None
for t in tabs:
    cols = [c[1] for c in con.execute(f"PRAGMA table_info({t})")]
    for c in cols:
        n = con.execute(f'SELECT COUNT(*) FROM "{t}" WHERE length("{c}")>=12 AND "{c}" NOT GLOB "*[^0-9a-f]*" LIMIT 1').fetchone()[0]
        if n:
            tid_col = (t, c); break
    if tid_col: break
if not tid_col:
    print("NO-TID-COLUMN-FOUND — paste table census back to Lumo"); sys.exit(1)
t, c = tid_col
print(f"tid column: {t}.{c}")
miss = 0
for qid, cat, q, key in rows:
    if key.startswith("ABSENT_BY_READ"):
        print(qid, "MARKED-ABSENT"); continue
    hit = con.execute(f'SELECT COUNT(*) FROM "{t}" WHERE "{c}" LIKE ?', (key[:12] + "%",)).fetchone()[0]
    print(qid, "KEY-OK" if hit else f"KEY-MISSING ({key[:12]})")
    miss += 0 if hit else 1
print("GATE-GREEN: MODE=live authorized" if miss == 0 else f"GATE-RED: {miss} missing keys")
