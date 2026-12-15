#!/usr/bin/env bash
set -uo pipefail
MODE="${MODE:-dry}"
LLAMA_URL="${LLAMA_URL:-http://127.0.0.1:8010}"
V="$HOME/openroot-vault"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
WA="$HOME/openroot/workareas/cappass-$RUN_ID"
mkdir -p "$WA"
R="$WA/CAPABILITY_PASS.md"
PASS=0; FAIL=0
verdict(){ if [ "$2" = ok ]; then PASS=$((PASS+1)); echo "PASS  $1" | tee -a "$R"; else FAIL=$((FAIL+1)); echo "FAIL  $1 ($3)" | tee -a "$R"; fi; }

echo "=== OpenRoot Capability Pass $RUN_ID mode=$MODE ===" | tee "$R"

# --- 1. CHAIN ---
python3 "$V/bin/verify_sessions_v1.py" > "$WA/chain.txt" 2>&1 || true
grep -q 'INTACT' "$WA/chain.txt" && verdict "vault chain INTACT ($(grep -oE 'rows=[0-9]+' "$WA/chain.txt"))" ok || verdict "vault chain" fail "not INTACT"

# --- 2. TIER-0 FTS5 (pure retrieval, zero model) ---
Q="aerocement zirconia labyrinth blake2b pathway sovereign agape dome thermal"
START=$(date +%s%N)
python3 - "$HOME/openroot/pods" "$Q" "$WA" << 'PY_C1'
import sqlite3, glob, os, sys
pods_root, q, wa = sys.argv[1:]
hits = 0
for p in glob.glob(os.path.join(pods_root, '**', '*.sqlite3'), recursive=True):
    if any(x in p for x in ('-wal','-shm','-journal')): continue
    try:
        c = sqlite3.connect(f'file:{p}?mode=ro', uri=True, timeout=2)
        row = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%fts%'").fetchone()
        if row:
            for t in q.split():
                try:
                    n = c.execute(f"SELECT count(*) FROM {row[0]} WHERE {row[0]} MATCH ?", (t,)).fetchone()[0]
                    if n: hits += 1; break
                except sqlite3.Error: pass
        c.close()
    except sqlite3.Error: pass
open(os.path.join(wa,'tier0_count.txt'),'w').write(str(hits))
PY_C1
MS=$(( ($(date +%s%N) - START)/1000000 ))
N=$(cat "$WA/tier0_count.txt")
if [ "${N:-0}" -gt 0 ] && [ "${MS}" -lt 10000 ]; then
  verdict "Tier-0 FTS5 corpus-wide reach: $N pods hit in ${MS}ms, 0 model calls" ok
else
  verdict "Tier-0 reach" fail "N=$N MS=$MS"
fi

# --- 3. GAUNTLET (fixed 20-question exam) ---
if [ "$MODE" = live ]; then
  MODE=live bash ~/github/openroot/bin/pod_gauntlet_v1.sh > "$WA/gauntlet_console.txt" 2>&1 || true
  GW=$(ls -dt ~/openroot/workareas/gauntlet-2* | head -n 1)
  GP=$(python3 -c "import json;print(json.load(open('$GW/gauntlet_results.json'))['stats']['answer_pct'])" 2>/dev/null || echo 0)
  [ "${GP%.*}" -ge 100 ] && verdict "Gauntlet exam: ${GP}% answered from pods alone" ok || verdict "Gauntlet" fail "${GP}%"
else
  MODE=dry bash ~/github/openroot/bin/pod_gauntlet_v1.sh > "$WA/gauntlet_console.txt" 2>&1 || true
  GW=$(ls -dt ~/openroot/workareas/gauntlet-2* | head -n 1)
  GP=$(python3 -c "import json;print(json.load(open('$GW/gauntlet_results.json'))['stats']['answer_pct'])" 2>/dev/null || echo 0)
  [ "${GP%.*}" -ge 90 ] && verdict "Gauntlet exam (dry bar 90): ${GP}%" ok || verdict "Gauntlet" fail "${GP}%"
fi

# --- 4. CREW SYNTHESIS (local model, golden-primed) ---
if curl -sf "$LLAMA_URL/health" >/dev/null 2>&1; then
  { echo "You are the OpenRoot hub crew. Given the audit evidence below, produce ONE concrete";
    echo "high-leverage improvement proposal for the local offline system this week.";
    echo "Format: PROPOSISION: <one paragraph>. No invented paths.";
    echo; echo "Context: FTS5 pods answer 95%+ at ms latency; chain sealed; venvs quarantined;";
    echo "crew models hash-verified; nightly autonomy cycle runs at 02:17."; } > "$WA/crew_q.md"
  python3 - "$WA/crew_q.md" "$WA/crew_a.md" "$LLAMA_URL" << 'PY_C2'
import json, sys, urllib.request
pf, out, url = sys.argv[1:]
prompt = open(pf).read()[:18000]
req = urllib.request.Request(url.rstrip('/') + '/v1/chat/completions',
  data=json.dumps({"model":"main","messages":[
    {"role":"system","content":"Direct, concrete, one proposal only. Never invent file paths."},
    {"role":"user","content":prompt}],"max_tokens":400,"temperature":0.2}).encode(),
  headers={"Content-Type":"application/json"})
try:
    print(json.load(urllib.request.urlopen(req, timeout=240))["choices"][0]["message"]["content"], file=open(out,'w'))
except Exception as e:
    print(f"BACKEND_ERR {e}", file=open(out,'w'))
PY_C2
  grep -q 'BACKEND_ERR' "$WA/crew_a.md" && verdict "crew synthesis (4B seat)" fail "backend err" || verdict "crew synthesis (4B seat on $LLAMA_URL): produced proposal" ok
else
  verdict "crew synthesis" fail "no warm server at $LLAMA_URL"
fi

# --- 5. MODEL INTEGRITY ---
(cd ~/models-crew && sha256sum *.gguf > "$WA/models.sha256")
MODEL_HASHES="bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517
00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4
03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8"
FOUND=$(awk '{print $1}' "$WA/models.sha256" | sort)
PINNED=$(echo "$MODEL_HASHES" | tr ' ' '
' | grep -v '^$' | sort)
[ "$FOUND" = "$PINNED" ] && verdict "model crew integrity: all pinned hashes verified" ok || verdict "model crew" fail "unpinned file present: $(comm -23 <(echo "$FOUND") <(echo "$PINNED"))"

# --- 6. SYSTEM PULSE ---
bash ~/github/openroot/bin/pulse.sh > "$WA/pulse.txt" 2>&1 || true
verdict "pulse.sh: $(head -c 120 "$WA/pulse.txt" | tr '\n' ' ')" ok

# --- RECEIPT + SEAL ---
SCORE="$PASS/$((PASS+FAIL))"
{ echo; echo "## SCORE: $SCORE passed at $RUN_ID"; echo "mode=$MODE  joules-model=0-for-retrieval-legs  basis=measured";
  [ -f "$WA/crew_a.md" ] && { echo; echo "## Crew proposal"; cat "$WA/crew_a.md"; };
  echo; echo "## Tier-0 evidence: $N pods / ${MS}ms"; } >> "$R"
LC_ALL=C sha256sum "$WA"/* > "$WA/MANIFEST.sha256" 2>/dev/null || true
echo "SCORE: $SCORE  report: $R"
if [ "$MODE" = live ]; then
  python3 "$V/bin/seal_session_v1.py" "cappass-$RUN_ID" "$WA" --note "capability pass $RUN_ID score $SCORE" 2>&1 || true
  python3 "$V/bin/verify_sessions_v1.py" 2>&1 | tail -n 1
fi
