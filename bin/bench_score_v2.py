import json, os, glob, sqlite3
run = sorted(glob.glob(os.path.expanduser("~/openroot/bench/runs/*")))[-1]
pod = os.path.expanduser("~/pods/cheatsheets-20261128-045116.pod.sqlite3")
con = sqlite3.connect(pod)
def body_for(tid12):
    r = con.execute("SELECT body FROM cell_fts WHERE substr(tid,1,12)=? LIMIT 1", (tid12,)).fetchone()
    return r[0] if r else None
rows = [l.rstrip("\n").split("\t") for l in open(os.path.expanduser("~/openroot/bench/questions/bench10.tsv")) if l.strip()]
print("run:", run)
for qid, cat, q, key in rows:
    d = json.load(open(os.path.join(run, qid + ".out")))
    a = d.get("answer", "")
    if key.startswith("ABSENT_BY_READ"):
        state = "REFUSAL-OK" if not any(ch.isdigit() for ch in a) else "FABRICATED-NUMBER"
        print(qid, state, "|", repr(a[:60])); continue
    kb = body_for(key[:12]) or ""
    routed = {t: body_for(t) for t in d.get("route", [])}
    equiv = any(rb == kb for rb in routed.values())
    ans_hit = a[:40].strip() and (kb[:60] in "".join(filter(None, routed.values())))
    flag = "ROUTE-HIT" if equiv else ("ANSWER-SUPPORTED" if ans_hit else "GENUINE-MISS")
    print(qid, flag, "|", repr(a[:60]))
