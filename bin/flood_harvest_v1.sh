#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
QUERY="${QUERY:-${TASK:-}}"
OUT="$OPENROOT/workareas/flood-$(date -u +%Y%m%dT%H%M%SZ)"

ROOTS=(
  "$HOME/openroot/pods" "$HOME/pods"
  "$HOME/.local/state/openroot-fulltext-v2"
  "$HOME/openroot/bench/state" "$HOME/openroot/analysis"
  "$HOME/openroot/workspace/pods" "$HOME/openroot/data"
)

if [ "$MODE" = "dry" ]; then
  echo "MODE=dry QUERY='$QUERY'"
  echo "ROOTS: ${ROOTS[*]}"
  echo "OUTPUT: $OUT/{flood.jsonl, stats.json, dossier.json}"
  echo "DRY-RUN OK — rerun with MODE=live QUERY='your question'"
  exit 0
fi
[ -n "$QUERY" ] || { echo "QUERY_EMPTY — set QUERY or TASK"; exit 1; }
mkdir -p "$OUT"

python3 - "$QUERY" "$OUT" "${ROOTS[@]}" <<'PY'
import hashlib, json, re, sqlite3, sys, time
from collections import Counter
from pathlib import Path

q = sys.argv[1]
out = Path(sys.argv[2])
roots = [Path(r) for r in sys.argv[3:]]

STOP = set("a an and are as at be by does do for from how in is it of on or the to what which with where why".split())
terms = []
for t in re.findall(r"[a-z0-9]+", q.lower()):
    if t not in STOP and len(t) > 2 and t not in terms:
        terms.append(t)
terms = terms[:12]
print("TERMS:", " ".join(terms))

pods = []
seen = set()
for root in roots:
    if not root.exists():
        continue
    for p in sorted(root.rglob("*.sqlite3")) + sorted(root.rglob("*.db")):
        rp = str(p.resolve())
        if rp in seen or "-wal" in rp or "-shm" in rp:
            continue
        seen.add(rp)
        try:
            con = sqlite3.connect(f"file:{rp}?mode=ro", uri=True, timeout=2)
            fts = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%USING fts5%'")]
            con.close()
            if fts:
                pods.append((Path(rp), fts))
        except sqlite3.Error:
            continue
print("PODS=%d" % len(pods))

META_COLS = ("mtime", "bytes", "blake3", "sha256", "payload_ref", "path", "filepath", "kind", "basis")
t0 = time.time()
flood = []
term_hits = Counter()
for pod, fts_tabs in pods:
    for tname in fts_tabs:
        try:
            con = sqlite3.connect(f"file:{pod}?mode=ro", uri=True, timeout=3)
        except sqlite3.Error:
            continue
        cols = [r[1] for r in con.execute(f"PRAGMA table_info('{tname}')").fetchall()]
        body_col = next((c for c in cols if c not in
                         ("rowid", "tid", "doc_id", "mtime", "bytes", "blake3", "sha256",
                          "payload_ref", "path", "filepath", "kind")), None)
        if not body_col:
            con.close(); continue
        id_col = "tid" if "tid" in cols else "CAST(rowid AS TEXT)"
        for term in terms:
            try:
                rows = con.execute(
                    f"SELECT {id_col}, substr({body_col},1,900), bm25({tname}) FROM {tname} "
                    f"WHERE {tname} MATCH ? ORDER BY bm25({tname})",
                    (f'"{term}"',)).fetchall()
            except sqlite3.Error:
                continue
            for rid, body, bm in rows:
                meta = {k: None for k in META_COLS}
                if "cell" in [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]:
                    try:
                        m_cols = [c for c in ("mtime", "bytes", "blake3", "sha256", "payload_ref")
                                  if c in [r[1] for r in con.execute("PRAGMA table_info('cell')")]]
                        if m_cols:
                            m = con.execute(f"SELECT {','.join(m_cols)} FROM cell WHERE tid=?", (rid,)).fetchone()
                            if m:
                                for k, v in zip(m_cols, m):
                                    meta[k] = v
                    except sqlite3.Error:
                        pass
                for c in META_COLS:
                    if c in cols and meta[c] is None:
                        try:
                            meta[c] = con.execute(f"SELECT {c} FROM {tname} WHERE rowid=?", (rid,)).fetchone()[0]
                        except sqlite3.Error:
                            pass
                snip = (body or "")[:900]
                flood.append({
                    "term": term, "pod": str(pod), "table": tname, "tid": str(rid),
                    "bm25": float(bm or 0.0), "snippet": snip,
                    "snippet_hash_b2": hashlib.blake2b(snip.encode(), digest_size=32).hexdigest(),
                    "bytes": meta.get("bytes"), "mtime": meta.get("mtime"),
                    "blake3": meta.get("blake3"), "sha256": meta.get("sha256"),
                    "payload_ref": meta.get("payload_ref"),
                })
                term_hits[term] += 1
        con.close()

elapsed = round((time.time() - t0) * 1000, 1)
uniq = {}
for r in flood:
    k = f"{r['pod']}::{r['tid']}"
    if k not in uniq or abs(r["bm25"]) > abs(uniq[k]["bm25"]):
        if k in uniq:
            uniq[k]["terms"].append(r["term"])
        else:
            r = dict(r); r["terms"] = [r["term"]]; uniq[k] = r

with (out / "flood.jsonl").open("w") as f:
    for r in uniq.values():
        f.write(json.dumps(r, sort_keys=True) + "\n")

stats = {
    "question": q, "terms": terms, "pods": len(pods),
    "raw_hits": len(flood), "unique_cells": len(uniq),
    "per_term_hits": dict(term_hits),
    "elapsed_ms": elapsed,
    "metadata_coverage": {k: sum(1 for r in uniq.values() if r.get(k))
                          for k in ("mtime", "bytes", "blake3", "sha256", "payload_ref")},
    "note": "full flood retained; dossier = separate priced extraction",
}
(out / "stats.json").write_text(json.dumps(stats, indent=2))
top = sorted(uniq.values(), key=lambda r: abs(r["bm25"]), reverse=True)[:8]
dossier = {"question": q, "evidence": top}
(out / "dossier.json").write_text(json.dumps(dossier.update({"dossier_hash_b2": __import__("hashlib").blake2b(json.dumps(dossier, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(), digest_size=32).hexdigest()}) or dossier, indent=2))

print("PODS=%d RAW=%d UNIQUE_CELLS=%d ELAPSED_MS=%s" % (len(pods), len(flood), len(uniq), elapsed))
print("PER_TERM:", json.dumps(dict(term_hits)))
print("META_COVERAGE:", json.dumps(stats["metadata_coverage"]))
print("FLOOD=%s/flood.jsonl" % out)
print("DOSSIER=%s/dossier.json" % out)
print("FLOOD_HARVEST_COMPLETE")
PY
