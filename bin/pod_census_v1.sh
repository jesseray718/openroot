#!/usr/bin/env bash
# pod_census_v1.sh — full pod census + purpose classification plan. READ-ONLY.
set -euo pipefail
OPENROOT="${OPENROOT:-$HOME/openroot}"
OUTDIR="$OPENROOT/workareas/pod-census-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUTDIR"
export OUTDIR OPENROOT
python3 <<'PYEOF'
import sqlite3, os, glob, json, re
from pathlib import Path
from collections import Counter

OPENROOT = os.environ["OPENROOT"]
OUTDIR = Path(os.environ["OUTDIR"])

SEARCH_DIRS = [
    f"{OPENROOT}/pods",
    os.path.expanduser("~/pods"),
    os.path.expanduser("~/.local/state/openroot-fulltext-v2"),
    f"{OPENROOT}/bench/state",
    f"{OPENROOT}/analysis",
    f"{OPENROOT}/workspace/pods",
    f"{OPENROOT}/data",
]
POD_HINTS = re.compile(r"(pod|cells|knowledge|cheatsheet|corpus|index|fulltext|refine|proof|search|run)", re.I)

def fts_tables(con):
    rows = con.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall()
    return [n for n, s in rows if s and "USING fts5" in s.upper()]

def classify(path, fts, tables, nrows):
    p = path.lower()
    tags = []
    if re.search(r"cheat|cod(e|er)|linux|esp32|prompt|bot|tips", p): tags.append("reference-cheatsheets")
    if re.search(r"bench|question|score", p): tags.append("benchmark-state")
    if re.search(r"dossier|corpus|answer|capsule", p): tags.append("dossier-corpus")
    if re.search(r"knowledge|universal|cells", p): tags.append("knowledge-universal")
    if re.search(r"search|run|hunt|probe|cache", p): tags.append("search-run-artifacts")
    if re.search(r"refine|proof|ledger|popw|thermal|friction", p): tags.append("ledger-thermal-work")
    if not tags:
        tags.append("uncategorized")
    return tags

census = []
for d in SEARCH_DIRS:
    for pat in ("*.sqlite3", "*.db", "*.sqlite"):
        for p in glob.glob(os.path.join(d, "**", pat), recursive=True):
            if "-wal" in p or "-shm" in p: continue
            try:
                con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
                fts = fts_tables(con)
                tabs = [r[0] for r in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
                nrows = {}
                for t in tabs[:10]:
                    try: nrows[t] = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                    except Exception: pass
                total = sum(nrows.values())
                if total == 0 and not fts and not POD_HINTS.search(p):  # skip random app dbs
                    con.close(); continue
                census.append({
                    "path": p, "size_bytes": os.path.getsize(p),
                    "fts_tables": fts, "tables": tabs, "row_counts": nrows,
                    "total_rows": total,
                    "classification": classify(p, fts, tabs, total),
                })
                con.close()
            except Exception as e:
                census.append({"path": p, "error": str(e)})

plan = {}
for c in census:
    for t in c.get("classification", ["error"]):
        plan.setdefault(t, []).append(c["path"])

receipt = {"kind": "pod_census", "pod_count": len(census),
           "note": "read-only census; no files moved; classification is proposal-only",
           "pods": sorted(census, key=lambda x: -x.get("size_bytes", 0)),
           "plan": {k: v for k, v in sorted(plan.items())}}
(OUTDIR / "pod_census_receipt.json").write_text(json.dumps(receipt, indent=2))

print("PODS_FOUND=%d" % len(census))
for grp, paths in sorted(plan.items()):
    sizes = [os.path.getsize(p) for p in paths if os.path.exists(p)]
    print("GROUP %-24s pods=%-3d total=%.1fMB" % (grp, len(paths), sum(sizes)/1e6))
    for p in paths:
        print("   %s" % p.replace(OPENROOT, "~openroot"))
print("RECEIPT=%s/pod_census_receipt.json" % OUTDIR)
print("CENSUS_COMPLETE")
PYEOF
