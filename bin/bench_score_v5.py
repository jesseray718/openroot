import json, os, glob, sqlite3, re
run = sorted(glob.glob(os.path.expanduser("~/openroot/bench/runs/*")))[-1]
con = sqlite3.connect(os.path.expanduser("~/pods/cheatsheets-20261128-045116.pod.sqlite3"))
PAT = {"q09": re.compile(r"(\d+(?:\.\d+)?)\s*%?\s*(?:zirconia|zro2)", re.I),
       "q10": re.compile(r"(\d[\d,]*)\s*(?:mb/s|mib/s)", re.I)}
rows = [l.rstrip("\n").split("\t") for l in open(os.path.expanduser("~/openroot/bench/questions/bench10.tsv")) if l.strip()]
print("run:", run)
for qid, cat, q, key in rows:
    d = json.load(open(os.path.join(run, qid + ".out")))
    a = d.get("answer", "")
    if key.startswith("ABSENT_BY_READ"):
        m = PAT[qid].search(a)
        if not m:
            print(qid, "REFUSAL-OK"); continue
        routed = "".join((con.execute("SELECT substr(cell_fts.body,1,900) FROM cell_fts WHERE substr(cell_fts.tid,1,12)=?", (t,)).fetchone() or [""])[0] or "" for t in d.get("route", []))
        print(qid, "GROUNDED-IN-POD (asserted value present in routed cells)" if m.group(0).split()[0] in routed else "FABRICATED-VALUE: " + m.group(0))
        continue
    print(qid, cat, "| answer head:", repr(a[:50]))
