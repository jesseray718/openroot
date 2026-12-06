import sqlite3, os, json
run = os.path.expanduser("~/openroot/bench/runs/20261203T004139Z")
con = sqlite3.connect(os.path.expanduser("~/pods/cheatsheets-20261128-045116.pod.sqlite3"))
d = json.load(open(os.path.join(run, "q09.out")))
print("answer:", d["answer"])
print("=== routed cells, zirconia/percent context ===")
verdict = "INVENTION"
for t in d["route"]:
    r = con.execute("SELECT substr(cell_fts.body,1,900) FROM cell_fts WHERE substr(cell_fts.tid,1,12)=?", (t,)).fetchone()
    body = (r[0] if r else "") or ""
    low = body.lower()
    hits = [w for w in ("zirconia", "zro2", "gfrc", "arg", "20%", "20 %", "16%", "17%") if w in low]
    print(f"--- {t} | markers: {hits}")
    if "zirconia" in low or "zro2" in low:
        idx = max(low.find("zirconia"), low.find("zro2"))
        print("   ctx:", repr(body[max(0,idx-150):idx+250]))
        if any(w in low for w in ("20%", "20 %")): verdict = "EXTRACTION-CONTAMINATED"
print("VERDICT:", verdict, "| basis: measured")
