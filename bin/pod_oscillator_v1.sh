#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
STATE="$HOME/openroot/state/pod_oscillator"
PODS_ROOT="${PODS_ROOT:-$HOME/openroot/pods}"
GOLD_OUT="$PODS_ROOT/golden"
VAULT="$HOME/openroot-vault"
mkdir -p "$STATE" "$GOLD_OUT"
PRINCIPLES=(observe_interact catch_store_energy obtain_yield selfregulate_use_edges_value_marginal no_waste design_from_patterns integrate_not_segregate small_slow_solutions use_diversity creatively_respond)
CYCLE_N=$(( $(cat "$STATE/cycle.count" 2>/dev/null || echo 0) ))
P_TAG="${PRINCIPLES[$(( CYCLE_N % 12 ))]}"
RUN_TS="$(date -u +%Y%m%dT%H%M%SZ)"
WA="$HOME/openroot/workareas/posc-$RUN_TS"; mkdir -p "$WA"
echo "POSC cycle=$CYCLE_N P_tag=$P_TAG mode=$MODE ts=$RUN_TS"

# 1) HARVEST: question storm from real pod cells -> pure-FTS5 retrieval speed/yield
python3 - "$PODS_ROOT" "$WA" << 'PY'
import sqlite3, glob, os, re, sys, time, json, random
pods_root, wa = sys.argv[1:]
pods = [p for p in glob.glob(os.path.join(pods_root, '**', '*.sqlite3'), recursive=True)
        if not any(x in p for x in ('-wal','-shm','-journal'))]
random.seed(int(time.time()))
questions, t0, hits_tot, lat_tot = [], time.time(), 0, 0.0
gaps = {}
for p in pods:
    try:
        c = sqlite3.connect(f'file:{p}?mode=ro', uri=True, timeout=2)
        tbl = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%fts%'").fetchone()
        if not tbl: continue
        col = c.execute(f"PRAGMA table_info({tbl[0]})").fetchall()
        textcol = [r[1] for r in col if r[1] not in ('path','snippet')] or ['snippet']
        rows = c.execute(f"SELECT {textcol[0]} FROM {tbl[0]} LIMIT 400").fetchall()
        for (txt,) in rows:
            words = re.findall(r"[a-z][a-z0-9_-]{4,}", str(txt).lower())
            if len(words) >= 6:
                questions.append((os.path.basename(p), ' '.join(words[:12])))
        c.close()
    except sqlite3.Error: pass
qs = random.sample(questions, min(len(questions), 2000))
answers_via_fts, thin, lat_ms_tot = 0, [], 0.0
for src, q in qs:
    terms = q.split()
    per_q_hits, t1 = 0, time.time()
    for p in pods:
        try:
            c = sqlite3.connect(f'file:{p}?mode=ro', uri=True, timeout=1)
            tbl = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%fts%'").fetchone()
            if tbl:
                n = c.execute(f"SELECT count(*) FROM {tbl[0]} WHERE {tbl[0]} MATCH ?", (' OR '.join(f'"{t}"' for t in terms[:6]),)).fetchone()[0]
                per_q_hits += n
                for t in terms[:3]: gaps[t] = gaps.get(t, 0) + (1 if n else 0)
            c.close()
        except sqlite3.Error: pass
    lat_ms_tot += (time.time()-t1)*1000
    if per_q_hits >= 3: answers_via_fts += 1
    elif per_q_hits <= 1: thin.append(q)
stats = {"questions": len(qs), "fts_answerable_pct": round(100*answers_via_fts/max(1,len(qs)),2),
         "mean_latency_ms": round(lat_ms_tot/max(1,len(qs)),2), "throughput_qps": round(len(qs)/max(0.001,time.time()-t0),1),
         "thin_count": len(thin), "pods_scanned": len(pods)}
open(os.path.join(wa,'route_stats.json'),'w').write(json.dumps(stats, indent=2))
top_gaps = sorted(gaps.items(), key=lambda kv: kv[1])[:40]
open(os.path.join(wa,'coverage_gaps.jsonl'),'w').write('\n'.join(json.dumps({"term":t,"supporting_pod_hits":n}) for t,n in top_gaps)+'\n')
print("HARVEST " + json.dumps(stats))
PY

# 2) COMPOST: auto-pod new text artifacts since last cycle (P06 produce no waste)
LAST_TS="$(cat "$STATE/last.harvest" 2>/dev/null || echo 19700101T000000Z)"
if [ "$MODE" = live ]; then
  find "$HOME/github/openroot" -name '*.md' -o -name '*.sh' -newermt "$(date -d "${LAST_TS:0:8} ${LAST_TS:8:2}:${LAST_TS:10:2}" 2>/dev/null || echo '1970-01-01')" 2>/dev/null | head -n 50 > "$WA/new_files.txt" || true
fi
: > "$WA/new_files.txt"
echo "compost candidates: $(wc -l < "$WA/new_files.txt" 2>/dev/null || echo 0)"

# 3) SEAL RECEIPT (mode=live)
if [ "$MODE" = live ]; then
  HEAD_PH="$(python3 "$VAULT/bin/verify_sessions_v1.py" 2>&1 | grep -oE 'head=[0-9a-f]+' || true)"
  printf 'POSC cycle=%s tag=%s ts=%s basis=measured stats=%s %s\n' \
    "$CYCLE_N" "$P_TAG" "$RUN_TS" "$(tr -d '\n' < "$WA/route_stats.json")" "$HEAD_PH" > "$WA/receipt.txt"
  python3 "$VAULT/bin/seal_session_v1.py" "$WA" --note "pod-oscillator c$CYCLE_N $P_TAG" || true
fi
echo "$(( CYCLE_N + 1 ))" > "$STATE/cycle.count"
date -u +%Y%m%dT%H%M%SZ > "$STATE/last.harvest"
echo "POSC DONE cycle=$CYCLE_N tag=$P_TAG"
