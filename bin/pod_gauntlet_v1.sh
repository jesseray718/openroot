#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
PODS_ROOT="${PODS_ROOT:-$HOME/openroot/pods}"
WA="$HOME/openroot/workareas/gauntlet-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$WA"

python3 -c "
import sys
wa = sys.argv[1]
rows = [
 ('spec','what zirconia fraction is required in alkali resistant glass fiber'),
 ('spec','aerocement target density in kg per cubic meter'),
 ('domain','name the open cell structure concept that fuels both panels and the buried labyrinth'),
 ('domain','what does the thermal labyrinth bury and what drives airflow with no powered parts'),
 ('crypto','which hash is used for the dossier hash canonicalization and what digest size'),
 ('crypto','what three hash algorithms layer the tidbit cell schema'),
 ('system','which script verifies the pathway chain and what verdict indicates success'),
 ('system','what does seal_session_v1 refuse when a payload is already sealed'),
 ('system','what principle does cycle N mod 12 index in the pod oscillator'),
 ('energy','what does popw measure with rapl and what unit is recorded'),
 ('energy','what anchor confirms an OpenTimestamps proof as verified'),
 ('history','which PR shipped the pod harvester oscillator and what was its squash sha'),
 ('history','what was the measured fts answerable percentage baseline'),
 ('mathstate','rows of the vault sessions chain at PR 241 merge time'),
 ('craft','what material fills the geodesic dome strut protrusion voids'),
 ('craft','what does the expansion stop line on the mixing container control'),
 ('mesh','what does a sealed bundle carry across a reticulum mesh for constrained verification'),
 ('tool','what env var points pulse.sh at a golden pod for retrieval checks'),
 ('doctrine','state the payload placement rule for git'),
 ('doctrine','what happens to worked cycles outputs under compost: produce no waste'),
]
with open(wa + '/questions.tsv', 'w') as f:
    for k, q in rows:
        f.write(k + chr(9) + q + chr(10))
" "$WA"

python3 - "$PODS_ROOT" "$WA" << 'PY'
import sqlite3, glob, os, sys, json, time, re
pods_root, wa = sys.argv[1:]
pods = [p for p in glob.glob(os.path.join(pods_root, '**', '*.sqlite3'), recursive=True)
        if not any(x in p for x in ('-wal','-shm','-journal'))]
STOP = set("what which who how does do the a an in of for and to is are with on at per by from state name rows value concept script var rule time mod ".split())

def best_snippet(conn, tbl, terms, limit=4000):
    hits = []
    q = f'SELECT snippet({tbl}, -1, "[", "]", " ... ", 8) AS snip, bm25({tbl}) AS rank FROM {tbl} WHERE {tbl} MATCH ? ORDER BY rank LIMIT 3'
    try:
        for row in conn.execute(q, (' OR '.join(f'"{t}"' for t in terms),)):
            hits.append(row[0])
    except sqlite3.Error:
        pass
    return "\n".join(hits)[:limit]

results, answered, t_all = [], 0, time.time()
for line in open(os.path.join(wa, 'questions.tsv')):
    kind, qtext = line.rstrip('\n').split(chr(9), 1)
    terms = [t for t in re.findall(r"[a-z0-9]+", qtext.lower()) if t not in STOP and len(t) > 2]
    if not terms: terms = qtext.lower().split()[:5]
    t0 = time.time()
    evidence, n_hits = [], 0
    for p in pods:
        try:
            c = sqlite3.connect(f'file:{p}?mode=ro', uri=True, timeout=2)
            row = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%fts%'").fetchone()
            if row:
                snip = best_snippet(c, row[0], terms)
                if snip:
                    n_hits += 1
                    evidence.append(f"[{os.path.basename(p)}] {snip}")
            c.close()
        except sqlite3.Error: pass
    dt = (time.time()-t0)*1000
    verdict = "ANSWERED-FROM-PODS" if n_hits >= 2 and any(len(e) > 120 for e in evidence) else ("PARTIAL" if n_hits else "MISS")
    if verdict == "ANSWERED-FROM-PODS": answered += 1
    results.append({"kind": kind, "q": qtext, "verdict": verdict, "pod_hits": n_hits, "ms": round(dt,1)})

tot = len(results)
by_kind = {}
for r in results: by_kind.setdefault(r['kind'], [0,0]); by_kind[r['kind']][0] += (r['verdict']=='ANSWERED-FROM-PODS'); by_kind[r['kind']][1]+=1
stats = {"questions": tot, "answered": answered, "answer_pct": round(100*answered/tot,2),
         "mean_ms": round(sum(r['ms'] for r in results)/tot,1),
         "model_calls": 0, "joules": 0, "pods": len(pods),
         "by_kind": {k: f"{v[0]}/{v[1]}" for k,v in by_kind.items()}}
open(os.path.join(wa,'gauntlet_results.json'),'w').write(json.dumps({"stats":stats,"results":results}, indent=2))
print("GAUNTLET " + json.dumps(stats))
print("--- misses/partials ---")
for r in results:
    if r['verdict'] != 'ANSWERED-FROM-PODS': print(f"{r['verdict']}\t{r['kind']}\t{r['q']} (hits={r['pod_hits']})")
PY

if [ "$MODE" = live ]; then
  printf 'GAUNTLET %s basis=measured ts=%s\n' "$(tr -d '\n' < "$WA/gauntlet_results.json" | head -c 300)" "$(date -u +%FT%TZ)" > "$WA/receipt.txt"
  python3 "$HOME/openroot-vault/bin/seal_session_v1.py" "gauntlet" "$WA" --note "pod-gauntlet v1 $(date -u +%Y%m%d)" || true
fi
echo "GAUNTLET DONE artifacts in $WA"
