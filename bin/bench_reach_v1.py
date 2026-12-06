import sqlite3, os
con = sqlite3.connect(os.path.expanduser("~/pods/cheatsheets-20261128-045116.pod.sqlite3"))
STOP = set("the a an of to in on and or is are what how why for with does do per by in".split())
rows = [l.rstrip("\n").split("\t") for l in open(os.path.expanduser("~/openroot/bench/questions/bench10.tsv")) if l.strip()]
for qid, cat, q, key in rows:
    if key.startswith("ABSENT_BY_READ"): print(qid, "ADVERSARIAL"); continue
    r = con.execute("SELECT substr(cell_fts.body,1,2000), cell.payload_ref FROM cell_fts JOIN cell ON cell.tid=cell_fts.tid WHERE substr(cell.tid,1,12)=?", (key[:12],)).fetchone()
    if not r: print(qid, "KEY-UNREACHABLE-QUERY?"); continue
    body, pref = r
    words = [w for w in q.lower().replace("?","").replace(","," ").split() if w not in STOP]
    b_hits = [w for w in words if w in body.lower()]
    p_hits = [w for w in words if pref and w in pref.lower()]
    verdict = "REACHABLE-BODY" if b_hits else ("REACHABLE-PATH-ONLY" if p_hits else "UNREACHABLE-BY-DESIGN")
    print(qid, verdict, "| body-words:", b_hits, "| path-words:", p_hits)
