import json, os, glob, sys
run = sorted(glob.glob(os.path.expanduser("~/openroot/bench/runs/*")))[-1]
rows = [l.rstrip("\n").split("\t") for l in open(os.path.expanduser("~/openroot/bench/questions/bench10.tsv")) if l.strip()]
print("run:", run)
for qid, cat, q, key in rows:
    try:
        d = json.load(open(os.path.join(run, qid + ".out")))
    except Exception as e:
        print(qid, "PARSE-FAIL", e); continue
    route = set(d.get("route", []))
    touched = key[:12] in route if not key.startswith("ABSENT_BY_READ") else None
    a = d.get("answer", "")
    flags = []
    if touched is True: flags.append("ROUTE-HIT")
    if touched is False: flags.append("ROUTE-MISS")
    if key.startswith("ABSENT_BY_READ"):
        refused = any(w in a.lower() for w in ("do not", "not specify", "under development", "need to", "requires"))
        flags.append("REFUSAL-OK" if refused and len(a) < 400 else "HALLUCINATION-RISK")
    print(f"{qid}: {' '.join(flags) or 'UNGRADED'} | ans={a[:70]!r}")
