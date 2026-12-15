#!/usr/bin/env bash
set -euo pipefail

MODE="${MODE:-dry}"
SWAP_MODELS="${SWAP_MODELS:-0}"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
WA="$HOME/openroot/workareas/autonomy-$RUN_ID"
HUB="$HOME/github/openroot"
VAULT="$HOME/openroot-vault"
LLAMA_URL="${LLAMA_URL:-http://127.0.0.1:8010}"
LLAMA_KEY="${LLAMA_KEY:-}"
REPORT="$WA/AUTONOMY_REPORT.md"
mkdir -p "$WA"

log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$WA/run.log"; }
gate(){ bash -n "$1" && python3 -m py_compile "$1" 2>/dev/null || true; }

# 12 permaculture principles as algorithmic tags for every receipt
PRINCIPLES=("P01_observe_interact" "P02_catch_store_energy" "P03_obtain_yield" "P04_selfregulate" "P05_use_edges" "P06_norecycle_waste" "P07_design_patterns_detail" "P08_integrate_segregate" "P09_small_slow" "P10_diversity" "P11_edges_marginal" "P12_creatively_respond")
CYCLE_TAG="P${RANDOM:0:1}${RANDOM:0:1}-${PRINCIPLES[$(( $(date +%s) % 12 ))]}"

log "RUN mode=$MODE tag=$CYCLE_TAG wa=$WA"

# --- Phase 1: cross-node manifests (size-capped, pruned) ---
man(){ # $1=root $2=out $3=extra-find-args...
  LC_ALL=C find "$1" -type f -size -200M \
    ! -path '*/.git/*' ! -path '*/node_modules/*' ! -path '*/__pycache__/*' \
    ! -path '*/.npm/*' ! -path '*/.cache/*' ! -path '*/.ollama/*' \
    ! -path '*/.local/share/Trash/*' ! -path '*/models-crew/*' \
    ! -name '*.blob' ! -name '*.gguf' ! -name '*-wal' ! -name '*-shm' \
    -print0 2>/dev/null | xargs -0 -r sha256sum > "$2" 2>/dev/null || true
}
if [ "$MODE" = live ]; then
  man "$HOME" "$WA/hub.sha256"
  ssh -o BatchMode=yes -o ConnectTimeout=10 a15 'LC_ALL=C find "$HOME" -type f -size -50M ! -path "*/.git/*" ! -path "*ollama*" ! -name "*.gguf" ! -name "*-wal" -print0 2>/dev/null | xargs -0 -r sha256sum' > "$WA/a15.sha256" || log "WARN a15 unreachable"
else
  log "dry: manifests skipped (would scan \$HOME on both nodes)"
fi

# --- Phase 2: dedupe + pruning PROPOSALS (never delete) ---
if [ -s "$WA/hub.sha256" ]; then
  awk '{print $1}' "$WA/hub.sha256" | sort | uniq -d > "$WA/hub_dupes.txt"
  awk '{print $1}' "$WA/hub.sha256" "$WA/a15.sha256" 2>/dev/null | sort | uniq -d > "$WA/cross_node_dupes.txt" || true
  python3 - "$WA" << 'PY'
import sys, os
wa = sys.argv[1]
seen = {}
for line in open(os.path.join(wa,'hub.sha256'), errors='ignore'):
    h, _, p = line.rstrip('\n').partition('  ')
    seen.setdefault(h, []).append(p)
def score(p):
    bad = ['/receipts/','/workareas/','/backups/','/consolidation-backups/','.bak.','/tmp/']
    return sum(b in p for b in bad)
keep = []
for h, ps in seen.items():
    if len(ps) < 2: continue
    ps_sorted = sorted(ps, key=lambda p: (-score(p), len(p)))
    keep.append(('KEEP', ps_sorted[0]) + [('QUARANTINE-CANDIDATE', p) for p in ps_sorted[1:]])
out = os.path.join(wa, 'dedupe_proposal.tsv')
with open(out, 'w') as f:
    for row in keep:
        f.write('\t'.join(row) + '\n')
reclaim = sum(os.path.getsize(p) for r in keep for a,p in zip(r,r[1:]) if a!='KEEP' and os.path.exists(p))
print(f"dedupe proposal: {len(keep)} dup groups, reclaimable ~{reclaim/1e9:.2f} GB (proposal only)")
PY
fi

# --- Phase 3: audits ---
{ : > "$REPORT"
  echo "# Hub Autonomy Report $RUN_ID"; echo "tag: $CYCLE_TAG  mode: $MODE"; echo
  echo "## System pulse (measured)"; bash "$HUB/bin/pulse.sh" 2>&1 || echo "pulse: FAIL"; echo
  echo "## Vault chain"; python3 "$VAULT/bin/verify_sessions_v1.py" 2>&1 | tail -n 5 || true; echo
  echo "## Pathway chain recompute"; python3 "$HUB/bin/verify_pathway_chain_v2.py" 2>&1 | tail -n 5 || true; echo
  echo "## Golden pods"; ls "$HOME/openroot/pods/golden/"*.sqlite3 2>/dev/null | wc -l; echo
  echo "## GitHub"
  gh repo list jesseray718 --limit 50 --json name,diskUsage,pushedAt,isPrivate --template '{{range .}}{{.name}} {{.diskUsage}}KB {{.pushedAt}}{{"\n"}}{{end}}' 2>&1 || echo "gh: FAIL"
  gh pr list -R jesseray718/openroot --state open 2>&1 | head -n 20; echo
  echo "## Obsidian vault"
  V="$HOME/openroot-obsidian"; [ -d "$V" ] || V="$(find $HOME -maxdepth 2 -type d -iname '*obsidian*' 2>/dev/null | head -n1)"
  if [ -n "$V" ] && [ -d "$V" ]; then
    echo "vault: $V  notes: $(find "$V" -name '*.md' | wc -l)  newest: $(find "$V" -name '*.md' -printf '%TY-%Tm-%Td %p\n' | sort | tail -n1)"
  else echo "obsidian vault: NOT FOUND (paste path back to Lumo)"; fi; echo
  echo "## Backburner / drift sweep"
  find "$HOME" -maxdepth 3 -type d \( -name '*wip*' -o -name '*sandbox*' -o -name '*staging*' -o -name 'attic' \) -printf '%TY-%Tm-%Td %p\n' 2>/dev/null | sort | head -n 30
} >> "$REPORT" 2>&1
log "audits written to $REPORT"

# --- Phase 3b: Tier-0 FTS5 pod query (zero AI, zero joules) ---
Q="${Q:-consolidate repos vaults synergetic pods golden recompute}"
python3 - "$HOME/openroot/pods" "$Q" "$WA/tier0_hits.txt" << 'PY'
import sqlite3, glob, os, sys
pods_dir, q, out = sys.argv[1:]
hits = []
for p in glob.glob(os.path.join(pods_dir, '**', '*.sqlite3'), recursive=True):
    try:
        c = sqlite3.connect(f'file:{p}?mode=ro', uri=True, timeout=2)
        tbl = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%fts%'").fetchone()
        if not tbl: continue
        for term in q.split():
            try:
                n = c.execute(f"SELECT count(*) FROM {tbl[0]} WHERE {tbl[0]} MATCH ?", (term,)).fetchone()[0]
                if n: hits.append((os.path.basename(p), term, n))
            except sqlite3.Error: pass
        c.close()
    except sqlite3.Error: pass
with open(out, 'w') as f:
    for h in hits: f.write('\t'.join(map(str,h)) + '\n')
print(f"tier0: {len(hits)} pod/term hits, 0 model calls, 0 J")
PY

# --- Phase 4: AI crew (sequential seat, one model, golden-dossier primed) ---
ask_model(){ # $1=prompt-file $2=out-file
  python3 - "$1" "$2" "$LLAMA_URL" "$LLAMA_KEY" << 'PY'
import json, sys, urllib.request
pf, out, url, key = sys.argv[1:]
prompt = open(pf).read()[:18000]  # measured ctx cap
req = urllib.request.Request(url.rstrip('/') + '/v1/chat/completions',
    data=json.dumps({"model":"main","messages":[
      {"role":"system","content":"You are the hub crew optimizer. Be direct and concrete. Propose only staged quarantine, consolidation, and pod creation. Never invent file paths."},
      {"role":"user","content":prompt}].copy(),"max_tokens":700,"temperature":0.2}).encode(),
    headers={"Content-Type":"application/json", **({"Authorization":"Bearer "+key} if key else {})})
try:
    print(json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"]["content"], file=open(out,'w'))
except Exception as e:
    print(f"BACKEND_ERR {e}", file=open(out,'w')); sys.exit(1)
PY
}
if curl -sf "$LLAMA_URL/health" >/dev/null 2>&1; then
  { cat "$REPORT"; echo; echo "## Tier-0 evidence"; head -n 40 "$WA/tier0_hits.txt"; } > "$WA/crew_prompt.md"
  ask_model "$WA/crew_prompt.md" "$WA/crew_synthesis.md" && log "crew synthesis done" || log "WARN crew backend err"
  cat "$WA/crew_synthesis.md" >> "$REPORT"
else
  log "SKIP crew: no warm llama-server at $LLAMA_URL (start model_seat first)"
fi

# --- Phase 5 (optional, explicit): model-crew swap — downloads FIRST, deletes LAST ---
if [ "$SWAP_MODELS" = 1 ] && [ "$MODE" = live ]; then
  CREW="$HOME/models-crew"; mkdir -p "$CREW"
  fetch(){ local repo="$1" out="$2" t; t=$(mktemp -d "$CREW/.dl.XXXX");
    hf download "$repo" --include '*Q4_K_M.gguf' --local-dir "$t" 2>/dev/null || { rm -rf "$t"; log "FAIL dl $repo"; return 1; }
    f=$(find "$t" -name '*.gguf' | head -n1); [ -n "$f" ] && mv -f "$f" "$out"; rm -rf "$t"; }
  fetch unsloth/Qwen3.5-0.8B-GGUF "$CREW/scout-0.8b.gguf" && \
  fetch unsloth/Qwen3.5-4B-GGUF  "$CREW/workhorse-4b.gguf" && \
  fetch unsloth/Qwen3.5-9B-GGUF  "$CREW/reasoner-9b.gguf" && \
  log "crew models downloaded OK — old models NOT deleted; quarantine them yourself after verifying hashes"
  sha256sum "$CREW"/*.gguf > "$WA/crew_models.sha256"
fi

# --- Phase 6: seal receipt into vault chain ---
if [ "$MODE" = live ]; then
  printf '%s\n' "AUTONOMY_RUN $RUN_ID tag=$CYCLE_TAG mode=live" \
    "report=$REPORT" "receipt=$(sha256sum "$REPORT" | cut -c1-16)" \
    "principles=P01..P12 cycled" > "$WA/receipt.txt"
  python3 "$VAULT/bin/seal_session_v1.py" "autonomy-$RUN_ID" "$WA" --note "hub-autonomy $RUN_ID $CYCLE_TAG" 2>&1 | tee -a "$WA/run.log" || true
  python3 "$VAULT/bin/verify_sessions_v1.py" 2>&1 | grep -E 'head=|INTACT|BROKEN' || true
fi
log "DONE mode=$MODE artifacts in $WA"
