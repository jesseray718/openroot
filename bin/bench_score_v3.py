import json, os, glob, sqlite3
run = sorted(glob.glob(os.path.expanduser("~/openroot/bench/runs/*")))[-1]
con = sqlite3.connect(os.path.expanduser("~/pods/cheatsheets-20261128-045116.pod.sqlite3"))

# DIAGNOSE: how do we actually read a body by tid?
cols = [r[1] for r in con.execute("PRAGMA table_info(cell)")]
print("cell cols:", cols)
fts_sql = [r[0] for r in con.execute("SELECT sql FROM sqlite_master WHERE name IN ('cell_fts','cell')")]
for s in fts_sql: print(s[:200])

def digest(tid12):
    r = con.execute("SELECT blake3 FROM cell WHERE substr(tid,1,12)=? ORDER BY level LIMIT 1", (tid12,)).fetchone()
    return r[0] if r else None

def fts_body(tid12):
    r = con.execute("SELECT body FROM cell_fts WHERE cell_fts MATCH 'tid_field_probe' LIMIT 1").fetchone()
    return None

rows = [l.rstrip("\n").split("\t") for l in open(os.path.expanduser("~/openroot/bench/questions/bench10.tsv")) if l.strip()]
print("run:", run)
for qid, cat, q, key in rows:
    d = json.load(open(os.path.join(run, qid + ".out")))
    a = d.get("answer", "")
    if key.startswith("ABSENT_BY_READ"):
        print(qid, "REFUSAL-OK" if not any(c.isdigit() for c in a) else "FABRICATED-NUMBER", "|", repr(a[:50])); continue
    kd = digest(key[:12])
    if kd is None:
        print(qid, "KEY-DIGEST-NOT-FOUND-IN-CELL"); continue
    rd = [digest(t) for t in d.get("route", [])]
    equiv = any(x == kd for x in rd if x)
    dupes = con.execute("SELECT COUNT(*) FROM cell WHERE blake3=?", (kd,)).fetchone()[0]
    print(qid, ("ROUTE-HIT" if equiv else "ROUTE-MISS"),
          f"(key blake3 has {dupes} cell copies)",
          "|", repr(a[:50]))
