#!/usr/bin/env bash
# wave_a_seed_pass_v1.sh — Wave A seed pass: 4 aerocement-thermal questions
# through FTS5/BM25 retrieval over existing pods. READ-ONLY on pods.
# MODE=dry (default) prints plan only. MODE=live runs retrieval + writes receipt.
set -euo pipefail

MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
OUT_ROOT="$OPENROOT/workareas"
RECEIPT_DIR="$OUT_ROOT/wave-a-seed-$(date -u +%Y%m%dT%H%M%SZ)"

POD_DIRS=(
  "$OPENROOT/pods"
  "$HOME/pods"
  "$HOME/.local/state/openroot-fulltext-v2"
)

QUESTIONS=(
  "What are the target metrics, mix components, and curing porosity tradeoffs for open-cell aerated GFRC?"
  "Where is black locust used structurally, and what fastener decay and moisture movement constraints apply?"
  "How does the wet labyrinth thermal siphon move heat, including inlet outlet paths and failure modes?"
  "How does the Stirling component couple to the labyrinth or thermal mass, and which claims are measured?"
)

echo "MODE=$MODE"
echo "POD_DIRS: ${POD_DIRS[*]}"
echo "QUESTIONS: ${#QUESTIONS[@]}"

if [ "$MODE" = "dry" ]; then
  echo "DRY-RUN OK — rerun with MODE=live to execute retrieval."
  exit 0
fi

mkdir -p "$RECEIPT_DIR"
echo "RECEIPT_DIR=$RECEIPT_DIR"

python3 - <<'PYEOF' "$RECEIPT_DIR" "${POD_DIRS[@]}" "${QUESTIONS[@]}"
import json, sqlite3, sys, glob, os, re
from pathlib import Path

receipt_dir = Path(sys.argv[1])
pod_dirs = sys.argv[2:6]
questions = sys.argv[6:]

STOP = set("a an and are as at be by for from how does do is in it of on or the to what which with where why".split())

def words(q):
    return [w for w in re.findall(r"[a-z0-9]+", q.lower()) if w not in STOP and len(w) > 2][:12]

results = []
pods_found = []
for d in pod_dirs:
    for p in glob.glob(os.path.join(d, "*.sqlite3")) + glob.glob(os.path.join(d, "*.db")):
        try:
            con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
            tbls = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%USING fts5%'")]
            if not tbls:
                con.close(); continue
            pods_found.append(p)
            for q in questions:
                qs_words = words(q)
                hits_total = 0
                top_rows = []
                for w in qs_words:
                    try:
                        rows = con.execute(
                            f"SELECT rowid, bm25({tbls[0]}) FROM {tbls[0]} WHERE {tbls[0]} MATCH ? "
                            "ORDER BY bm25(" + tbls[0] + ") LIMIT 5", (w,)).fetchall()
                    except Exception:
                        continue
                    hits_total += len(rows)
                    for rid, score in rows:
                        if rid is not None:
                            top_rows.append({"word": w, "rowid": rid, "bm25": score})
                results.append({
                    "question": q,
                    "pod": p,
                    "words": qs_words,
                    "hits": hits_total,
                    "sample": top_rows[:12],
                })
            con.close()
        except Exception as e:
            print(f"WARN skip {p}: {e}")

out = {
    "kind": "wave_a_seed_pass",
    "basis_note": "retrieval-only; no model; no pod mutation; seeds for aerocement-thermal pod",
    "pods_found": pods_found,
    "results": results,
}
path = receipt_dir / "wave_a_seed_receipt.json"
path.write_text(json.dumps(out, indent=2))

# human-readable summary
misses = {}
for q in questions:
    per_q = [r for r in results if r["question"] == q]
    total = sum(r["hits"] for r in per_q)
    zero_words = [w for r in per_q for w in r["words"]
                  if not any(h["word"] == w for h in r["sample"])]
    misses[q] = {"total_hits": total, "thin_words": sorted(set(zero_words))}
(receipt_dir / "wave_a_summary.md").write_text(
    "# Wave A Seed Pass Summary\n\n" +
    "\n".join(f"- **{q}**\n  - hits: {m['total_hits']}\n  - thin/no-hit words: {', '.join(m['thin_words']) or 'none'}"
              for q, m in misses.items()))
print("PODS_SCANNED=%d" % len(pods_found))
for q, m in misses.items():
    print("HITS=%d Q=%s..." % (m["total_hits"], q[:60]))
    if m["thin_words"]:
        print("  THIN_WORDS: %s" % " ".join(m["thin_words"]))
print("RECEIPT=%s" % path)
print("SEED_PASS_COMPLETE")
PYEOF
