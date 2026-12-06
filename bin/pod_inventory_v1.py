#!/usr/bin/env python3
import hashlib, json, os, pathlib, sqlite3, sys
HOME = pathlib.Path.home()
ROOTS = [pathlib.Path(x) for x in (sys.argv[1:] or [str(HOME)])]
SKIP = {".cache", "node_modules", ".git", "__pycache__"}
BAD = ("backup", "clone", "copy", "scratch", "rebuild", "test", "fixture", "checkpoint", "readme-", "hardening-", "need-outcome", "exp_", "run_", "/run")
SHADOW = ("_data", "_idx", "_content", "_docsize", "_config")

def fp(p, size):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read(65536))
        if size > 131072: f.seek(size - 65536); h.update(f.read(65536))
    return h.hexdigest()[:12] + ":" + str(size)

def schema(p):
    try:
        c = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=2); c.execute("PRAGMA query_only=ON")
        rows = c.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall(); c.close()
    except sqlite3.Error as e:
        return None, [], str(e)[:60]
    fts = []
    for n, s in rows:
        if s and "VIRTUAL TABLE" in s.upper() and "FTS" in s.upper():
            fts.append(n + "(" + s.split("(", 1)[-1].rsplit(")", 1)[0].replace("\n", " ")[:90] + ")")
    return [n for n, _ in rows if not n.endswith(SHADOW)], fts, None

out = []
for root in ROOTS:
    base = len(root.parts)
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP and len(pathlib.Path(dp, d).parts) - base <= 7]
        for n in fn:
            low = n.lower()
            if "pod" in low and low.endswith((".db", ".sqlite", ".sqlite3")):
                p = pathlib.Path(dp) / n
                try: size = p.stat().st_size; f = fp(p, size)
                except OSError: continue
                tabs, fts, err = schema(p)
                out.append({"path": str(p), "size": size, "fp": f, "tables": tabs, "fts": fts, "err": err})
groups = {}
for r in out: groups.setdefault(r["fp"], []).append(r)
def bad(r): return sum(k in r["path"].lower() for k in BAD)
for g in groups.values():
    g.sort(key=lambda r: (bad(r), len(r["path"])))
    for i, r in enumerate(g): r["canonical"] = (i == 0); r["dups"] = len(g)
out.sort(key=lambda r: (not r["canonical"], -r["size"]))
fam = {}
for r in out:
    if r["canonical"] and r["fts"]: fam.setdefault(" | ".join(sorted(r["fts"])), []).append(r["path"])
d = HOME / "openroot/workareas"; d.mkdir(parents=True, exist_ok=True)
(d / "pod_inventory.json").write_text(json.dumps(out, indent=1))
print(f"{len(out)} pod DB files | {len(groups)} distinct by fingerprint | {sum(r['canonical'] for r in out)} canonical | {sum(r['size'] for r in out if r['canonical'])/1e9:.2f} GB canonical")
for r in out:
    tag = "CANON" if r["canonical"] else "dup  "
    print(f"{tag} {r['size']/1e6:9.1f}MB fts={len(r['fts'])} x{r['dups']} {r['err'] or ''} {r['path']}")
print("\nSCHEMA FAMILIES (canonical, FTS5 only):")
for k, v in fam.items(): print(f"- {len(v)} DB(s): {k}\n    e.g. {v[0]}")
print("\nsaved:", d / "pod_inventory.json")
