#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
LLAMA_URL="${LLAMA_URL:-http://127.0.0.1:8010}"
V="$HOME/openroot-vault"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
WA="$HOME/openroot/workareas/autonomy2-$RUN_ID"
STATE="$HOME/openroot/state/hub_autonomy"
PREV="$STATE/hub.sha256"
mkdir -p "$WA" "$STATE"
REPORT="$WA/AUTONOMY_REPORT.md"
log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$WA/run.log"; }
PRINCIPLES=(observe_interact catch_store_energy obtain_yield selfregulate use_edges no_waste design_patterns integrate small_slow diversity edges_marginal creatively_respond)
CYCLE_N=$(( $(cat "$STATE/cycle.count" 2>/dev/null || echo 0) ))
P_TAG="${PRINCIPLES[$(( CYCLE_N % 12 ))]}"
log "RUN v2 mode=$MODE cycle=$CYCLE_N P_tag=$P_TAG wa=$WA"

# --- Phase 1: INCREMENTAL manifest (venv/quarantine/cache-excluded) ---
EXCL=( -path '*/.git/*' -o -path '*/node_modules/*' -o -path '*/__pycache__/*' \
  -o -path '*/.venv/*' -o -path '*/venv/*' -o -path '*/site-packages/*' \
  -o -path '*/.npm/*' -o -path '*/.cache/*' -o -path '*/.ollama/*' \
  -o -path '*/.local/share/Trash/*' -o -path '*/models-crew/*' \
  -o -path "$HOME/quarantine/*" -o -path '*/openroot-vault/inbox/*' \
  -o -name '*.blob' -o -name '*.gguf' -o -name '*-wal' -o -name '*-shm' )
if [ "$MODE" = live ]; then
  LC_ALL=C find "$HOME" -type f -size -200M \( "${EXCL[@]}" \) -printf '%p\t%T@\t%s\n' 2>/dev/null \
    | LC_ALL=C sort -t$'\t' -k1,1 > "$WA/inv.tsv"
  INV_N=$(wc -l < "$WA/inv.tsv")
  if [ -s "$PREV" ]; then
    awk -F'  ' '{print $2 "\t" $1}' "$PREV" | LC_ALL=C sort -t$'\t' -k1,1 > "$WA/prev_join.tsv"
    LC_ALL=C join -t$'\t' -1 1 -2 1 -o 1.1,1.3,2.2 "$WA/inv.tsv" "$WA/prev_join.tsv" \
      | awk -F'\t' '$2 <= '"$(stat -c %Y "$PREV")"' {print $3 "\t" $1}' > "$WA/carried.tsv"
    LC_ALL=C comm -23 <(cut -f1 "$WA/inv.tsv") <(cut -f2 "$WA/carried.tsv" | LC_ALL=C sort) \
      > "$WA/tohash.paths"
  else
    cut -f1 "$WA/inv.tsv" > "$WA/tohash.paths"
    : > "$WA/carried.tsv"
  fi
  NH=$(wc -l < "$WA/tohash.paths"); NC=$(wc -l < "$WA/carried.tsv")
  tr '\n' '\0' < "$WA/tohash.paths" | xargs -0 -r sha256sum > "$WA/hashed.tsv" 2>/dev/null || true
  awk -F'\t' '{print $1 "  " $2}' "$WA/carried.tsv" > "$WA/carried.manifest"
  cat "$WA/hashed.tsv" "$WA/carried.manifest" | LC_ALL=C sort > "$WA/hub.sha256"
  rm -f "$WA/inv.tsv" "$WA/prev_join.tsv" "$WA/carried.tsv" "$WA/tohash.paths" "$WA/hashed.tsv" "$WA/carried.manifest"
  log "manifest: $INV_N files, rehashed=$NH carried=$NC (incremental)"
  cp "$WA/hub.sha256" "$PREV"
  { ssh -o BatchMode=yes -o ConnectTimeout=15 a15 'LC_ALL=C find "$HOME" -type f -size -50M ! -path "*/.git/*" ! -path "*ollama*" ! -name "*.gguf" ! -name "*-wal" -print0 2>/dev/null | xargs -0 -r sha256sum' \
    || ssh -o BatchMode=yes -o ConnectTimeout=15 jesse@100.122.169.43 'LC_ALL=C find "$HOME" -type f -size -50M ! -path "*/.git/*" ! -path "*ollama*" ! -name "*.gguf" ! -name "*-wal" -print0 2>/dev/null | xargs -0 -r sha256sum'; } \
    > "$WA/a15.sha256" 2>>"$WA/run.log" || log "WARN a15 unreachable (both alias and IP)"
  [ -s "$WA/a15.sha256" ] || log "WARN a15 manifest empty"
else
  log "dry: manifests skipped"
fi

# --- Phase 2: STREAMING dedupe (sort-based, constant memory) ---
if [ -s "$WA/hub.sha256" ]; then
  LC_ALL=C sort -k1,1 "$WA/hub.sha256" > "$WA/sorted.tmp"
  LC_ALL=C awk -F'  ' '
    function flushgrp(){ if(grp>1){ for(i=0;i<grp;i++) print "KEEP\t" firstp "\tQUARANTINE-CANDIDATE\t" mem[i]; } grp=0 }
    NR==1 { prev=$1; grp=1; firstp=$2; mem[0]=$2; next }
    { if($1==prev){ mem[grp]=$2; grp++ } else { flushgrp(); prev=$1; grp=1; firstp=$2; mem[0]=$2 } }
    END{ flushgrp() }' "$WA/sorted.tmp" > "$WA/dedupe_proposal.tsv"
  rm -f "$WA/sorted.tmp"
  DUPG=$(( ($(wc -l < "$WA/dedupe_proposal.tsv") + 1) / 2 ))
  log "dedupe proposal: $DUPG dup groups (streaming, no dict)"
fi

# --- Phase 3: audits + Tier-0 + crew ---
{ : > "$REPORT"
  echo "# Hub Autonomy v2 Report $RUN_ID"; echo "tag: $P_TAG cycle: $CYCLE_N mode: $MODE"; echo
  echo "## System pulse"; bash "$HOME/github/openroot/bin/pulse.sh" 2>&1 || echo "pulse: FAIL"; echo
  echo "## Vault chain"; python3 "$V/bin/verify_sessions_v1.py" 2>&1 | tail -n 3 || true; echo
  echo "## Pathway chain"; python3 "$HOME/github/openroot/bin/verify_pathway_chain_v2.py" 2>&1 | tail -n 3 || true; echo
  echo "## Golden pods: $(ls "$HOME/openroot/pods/golden/"*.sqlite3 2>/dev/null | wc -l)"; echo
  echo "## Dedupe groups: ${DUPG:-0} (details in dedupe_proposal.tsv)"; echo
} >> "$REPORT" 2>&1 || true
log "audits written"
Q="${Q:-consolidate pods golden recompute synergetic}"
python3 - "$HOME/openroot/pods" "$Q" "$WA/tier0_hits.txt" << 'PY_C1'
import sqlite3, glob, os, sys
pods_root, q, out = sys.argv[1:]
hits=[]
for p in glob.glob(os.path.join(pods_root,'**','*.sqlite3'),recursive=True):
    if any(x in p for x in ('-wal','-shm','-journal')): continue
    try:
        c=sqlite3.connect(f'file:{p}?mode=ro',uri=True,timeout=2)
        r=c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%fts%'").fetchone()
        if r:
            for t in q.split():
                try:
                    n=c.execute(f"SELECT count(*) FROM {r[0]} WHERE {r[0]} MATCH ?",(t,)).fetchone()[0]
                    if n: hits.append((os.path.basename(p),t,n)); break
                except sqlite3.Error: pass
        c.close()
    except sqlite3.Error: pass
open(out,'w').write('\n'.join('\t'.join(map(str,h)) for h in hits)+'\n')
print(f"tier0: {len(hits)} pod hits")
PY_C1
if curl -sf "$LLAMA_URL/health" >/dev/null 2>&1; then
  { cat "$REPORT"; echo; echo "## Tier-0 evidence"; head -n 30 "$WA/tier0_hits.txt"; } > "$WA/crew_prompt.md"
  python3 - "$WA/crew_prompt.md" "$WA/crew_synthesis.md" "$LLAMA_URL" << 'PY_C2'
import json,sys,urllib.request
pf,out,url=sys.argv[1:]
p=open(pf).read()[:18000]
req=urllib.request.Request(url.rstrip('/')+'/v1/chat/completions',
 data=json.dumps({"model":"main","messages":[
  {"role":"system","content":"OpenRoot hub crew. One concrete proposal. Never invent paths."},
  {"role":"user","content":p}],"max_tokens":400,"temperature":0.2}).encode(),
 headers={"Content-Type":"application/json"})
try: print(json.load(urllib.request.urlopen(req,timeout=420))["choices"][0]["message"]["content"],file=open(out,'w'))
except Exception as e: print(f"BACKEND_ERR {e}",file=open(out,'w'))
PY_C2
  grep -q BACKEND_ERR "$WA/crew_synthesis.md" && log "WARN crew backend err" || { log "crew synthesis done"; cat "$WA/crew_synthesis.md" >> "$REPORT"; }
else
  log "SKIP crew: no warm server at $LLAMA_URL"
fi

# --- Phase 4: seal (2-arg convention) + state ---
if [ "$MODE" = live ]; then
  (cd "$WA" && LC_ALL=C sha256sum * > MANIFEST.sha256 2>/dev/null || true)
  python3 "$V/bin/seal_session_v1.py" "autonomy2-$RUN_ID" "$WA" --note "hub-autonomy-v2 cycle $CYCLE_N $P_TAG" 2>&1 | tee -a "$WA/run.log" || true
fi
echo "$(( CYCLE_N + 1 ))" > "$STATE/cycle.count"
log "DONE v2 mode=$MODE artifacts in $WA"
