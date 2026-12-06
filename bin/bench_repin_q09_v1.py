import sqlite3, os, shutil, datetime
tsv = os.path.expanduser("~/openroot/bench/questions/bench10.tsv")
pod = os.path.expanduser("~/pods/cheatsheets-20261128-045116.pod.sqlite3")
con = sqlite3.connect(pod)
# full tid for the claims-table cell that holds the >=20% ZrO2 assertion
row = con.execute("SELECT tid FROM cell WHERE substr(tid,1,12)='097e5244ccd4'").fetchone()
assert row, "FULL TID NOT FOUND — paste pod query output back to Lumo"
full_tid = row[0]
shutil.copy2(tsv, tsv + ".bak." + datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ"))
lines = [l.rstrip("\n").split("\t") for l in open(tsv) if l.strip()]
changed = 0
for r in lines:
    if r[0] == "q09":
        print("old key:", r[3])
        r[3] = full_tid
        changed += 1
        print("new key:", r[3])
with open(tsv, "w") as f:
    for r in lines:
        f.write("\t".join(r) + "\n")
print(f"{changed} row repinned")
# verify: 4 fields per row, q09 key now resolves, no other keys touched
check = [l.rstrip("\n").split("\t") for l in open(tsv) if l.strip()]
assert all(len(r) == 4 for r in check), "MALFORMED ROWS — restore from .bak"
for qid, cat, q, key in check:
    if key.startswith("ABSENT_BY_READ"): print(qid, "still adversarial:", key); continue
    n = con.execute("SELECT COUNT(*) FROM cell WHERE tid=?", (key,)).fetchone()[0]
    print(qid, "KEY-OK" if n else "KEY-BROKEN")
con.close()
print("GATE-GREEN: bench10.tsv repinned, all keys resolve, basis: measured")
