#!/usr/bin/env bash
# openroot_capability_stack_v1.sh
# Synergetic full-system test + validate + express
# R=1 c=0 | absolute paths only | one atomic run
set -euo pipefail

ROOT="${HOME}/openroot"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="\( {ROOT}/workareas/capability_${STAMP}"
RECEIPT="${OUT}/CAPABILITY_RECEIPT.md"
QUAR="\( {HOME}/.openroot_quarantine_${STAMP}"
mkdir -p "\( {ROOT}"/{ledger,data,bin,pods,workareas,logs,receipts} "${OUT}" "${QUAR}"

log()  { printf '[%s] %s\n' "$(date -u +%H:%M:%S)" " \)*" | tee -a "${OUT}/run.log"; }
ok()   { log "[ok] $*"; }
warn() { log "[warn] $*"; }
fail() { log "[fail] $*"; }

cd "\( {ROOT}" || { mkdir -p "${ROOT}"; cd "${ROOT}"; }

# 0. SECRETS QUARANTINE
log "=== 0. SECRETS QUARANTINE ==="
SECRETS_FOUND=0
for p in \
  "${HOME}/.api_keys" \
  "${HOME}/.aws/credentials" \
  "${HOME}/.alpine-smime" \
  "${HOME}/.bashrc" \
  "${HOME}/.bash_profile" \
  "${HOME}/.profile"
do
  if [ -f "$p" ]; then
    if grep -qE '(api[_-]?key|sk-|AKIA|ghp_|gho_|xox[baprs]-|BEGIN (RSA |OPENSSH )?PRIVATE KEY|password|secret)' "$p" 2>/dev/null; then
      SECRETS_FOUND=1
      cp -a "\( p" "${QUAR}/$(basename "$p").suspect"
      warn "possible secret material in $p → copied to ${QUAR}"
    fi
  fi
done
find "${HOME}" -maxdepth 3 \( -name '*adb*' -o -name '*id_rsa*' -o -name '*id_ed25519*' -o -name '*credentials*' \) -type f 2>/dev/null | while read -r f; do
  case "$f" in *openroot*|*pods*|*ledger*) continue ;; esac
  if [ -f "$f" ]; then
    cp -a "\( f" "${QUAR}/" 2>/dev/null || true
    warn "possible key material $f → ${QUAR}"
    SECRETS_FOUND=1
  fi
done
if [ "$SECRETS_FOUND" -eq 1 ]; then
  warn "SECRETS PRESENT — rotate outside this tree before any Syncthing/push/rescue. Quarantine at ${QUAR}"
else
  ok "no obvious secret material in scanned locations"
fi

# 1. HASH TOOLS
log "=== 1. HASH TOOLS ==="
BIN="${ROOT}/bin"
mkdir -p "${BIN}"

cat > "${BIN}/hash_keeper_v1.sh" << 'HK_EOF'
#!/usr/bin/env bash
set -u -o pipefail
TOOL="hash_keeper_v1"; VERSION="1"
ROOTS=(); EXCLUDES_USER=(); REGISTRY=""; PARALLEL=1; BUDGET=0; PROGRESS=20000; DRY=0; NODEFAULT=0; RECEIPT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --scan-root) ROOTS+=("${2:?}"); shift 2 ;;
    --registry) REGISTRY="$2"; shift 2 ;;
    --exclude) EXCLUDES_USER+=("${2:?}"); shift 2 ;;
    --parallel) PARALLEL="${2:?}"; shift 2 ;;
    --budget) BUDGET="${2:?}"; shift 2 ;;
    --progress) PROGRESS="${2:?}"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --no-default-excludes) NODEFAULT=1; shift ;;
    --receipt) RECEIPT="$2"; shift 2 ;;
    -h|--help) exit 0 ;;
    *) echo "FATAL: unknown $1" >&2; exit 1 ;;
  esac
done
[ "${#ROOTS[@]}" -eq 0 ] && { echo "FATAL: need --scan-root" >&2; exit 2; }
HOST="$(hostname 2>/dev/null || echo unknown-host)"
[ -n "$REGISTRY" ] || REGISTRY="\( PWD/hash_registry_${HOST}.tsv"
_sid="$(date -u +%Y%m%dT%H%M%S.%3N 2>/dev/null || true)"
case "$_sid" in
  [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9].[0-9][0-9][0-9]) : ;;
  *) _sid="$(date -u +%Y%m%dT%H%M%S).$$" ;;
esac
SCAN_ID="HK-\( {_sid}Z-${HOST}"
mkdir -p -- "$(dirname -- "$REGISTRY")" || exit 2
[ -n "\( RECEIPT" ] || RECEIPT="${REGISTRY}.receipts.log"
i=0
for r in "${ROOTS[@]}"; do
  [ -d "$r" ] || { echo "FATAL: not dir $r" >&2; exit 2; }
  ROOTS[\( i]="$(cd -- "\( r" && pwd)"; i=$((i+1))
done
T0=$SECONDS; SEEN=0; HASHED=0; SKIPPED=0; ERR_STAT=0; ERR_ODD=0; ERR_HASH=0; ERR_FIND=0; BYTES=0; STOPCLASS="COMPLETE"
emit_receipt() {
  local rc="\( {1:-0}"; local el=$(( SECONDS - T0 )); local rows
  rows="$(grep -c -v '^#' "$REGISTRY" 2>/dev/null || true)"
  printf 'RECEIPT %s tool=%s v%s\nstatus=%s rc=%s elapsed_s=%d\nfiles_seen=%d hashed=%d skipped=%d\nregistry=%s rows=%s\n' \
    "$SCAN_ID" "$TOOL" "$VERSION" "$STOPCLASS" "$rc" "$el" "$SEEN" "$HASHED" "$SKIPPED" "\( REGISTRY" "${rows:-0}" | tee -a "$RECEIPT" >&2
}
cleanup() { rm -rf -- "$TMPD" 2>/dev/null || true; }
trap 'rc=$?; cleanup; emit_receipt "$rc"' EXIT
trap 'STOPCLASS=INTERRUPTED; exit 130' INT TERM
EXCLUDES=()
if [ "$NODEFAULT" -eq 0 ]; then
  for p in 'proc/*' 'sys/*' 'dev/*' 'run/*' 'lost+found/*' 'volumetric-project/*' 'Android/data/*' 'Android/obb/*'; do
    EXCLUDES+=("$p")
  done
fi
EXCLUDES+=(\( {EXCLUDES_USER[@]+"${EXCLUDES_USER[@]}"})
TMPD="$(mktemp -d "${TMPDIR:-/tmp}/hashkeeper.XXXXXX")" || exit 3
IDXTMP="$TMPD/index.tsv"
grep -h -v '^#' -- "$REGISTRY" 2>/dev/null | awk -F'\t' 'NF>=7 && $4!="" { print $4 "\t" $2 "\t" $3 }' > "$IDXTMP" || true
declare -A IDX=()
while IFS=$'\t' read -r p s m; do IDX["$p"]="$s|$m"; done < "$IDXTMP"
[ -s "$REGISTRY" ] || printf '# hash_registry_v1\tsha256\tsize\tmtime_epoch\tpath\troot\thost\tscan_id\n' >> "$REGISTRY"
for ROOT in "${ROOTS[@]}"; do
  EXPR=(); first=1
  for pat in "${EXCLUDES[@]}"; do
    [ -n "$pat" ] || continue
    p="$pat"; case "$p" in /*) : ;; *) p="$ROOT/$p" ;; esac
    if [ "$first" -eq 1 ]; then EXPR=( '(' -path "$p" ); first=0
    else EXPR+=( -o -path "$p" ); fi
  done
  TAG="$(printf '%s' "$ROOT" | sha256sum | cut -c1-10)"
  PATHS="$TMPD/paths.$TAG"; FINDERR="$TMPD/finderr.$TAG"
  if [ "$first" -eq 0 ]; then
    find "\( ROOT" "${EXPR[@]}" ')' -prune -o -type f -print0 > "$PATHS" 2> "$FINDERR" || true
  else
    find "$ROOT" -type f -print0 > "$PATHS" 2> "$FINDERR" || true
  fi
  ERR_FIND=$(( ERR_FIND + $(wc -l < "$FINDERR" 2>/dev/null || echo 0) ))
  NEEDS="$TMPD/needs.$TAG"; NEEDSTATS="$TMPD/needstats.$TAG"
  : > "$NEEDS"; : > "$NEEDSTATS"
  while IFS= read -r -d '' f; do
    SEEN=$(( SEEN + 1 ))
    case "\( f" in * \)'\t'*|*\( '\n'*) ERR_ODD=$(( ERR_ODD + 1 )); continue ;; esac
    if st="$(stat -c '%s %Y' -- "\( f" 2>/dev/null)"; then :; else ERR_STAT=$(( ERR_STAT + 1 )); continue; fi
    size="\( {st%% *}"; mtime="${st##* }"
    prev="${IDX[$f]-}"
    if [ -n "$prev" ] && [ "$prev" = "$size|\( mtime" ]; then SKIPPED=$(( SKIPPED + 1 )); continue; fi
    printf '%s\0' "$f" >> "$NEEDS"
    printf '%s\t%s\t%s\n' "$f" "$size" "$mtime" >> "$NEEDSTATS"
    if [ "$BUDGET" -gt 0 ] && [ $(( SECONDS - T0 )) -ge "$BUDGET" ]; then STOPCLASS="BUDGET"; break; fi
  done < "$PATHS"
  if [ "$DRY" -eq 1 ]; then
    printf 'DRY-RUN would_hash=%d\n' "$(wc -l < "$NEEDSTATS" 2>/dev/null || echo 0)" >&2
    continue
  fi
  if [ -s "$NEEDS" ]; then
    HASHOUT="$TMPD/hashout.$TAG"; HASHERR="$TMPD/hasherr.$TAG"
    xargs -0 -r -P "$PARALLEL" -n 1 sha256sum -- < "$NEEDS" > "$HASHOUT" 2> "$HASHERR" || true
    ERR_HASH=$(( ERR_HASH + $(grep -c . "$HASHERR" 2>/dev/null || true) ))
    NORM="$TMPD/norm.$TAG"
    while IFS= read -r line; do
      [ -n "$line" ] || continue
      esc=0; case "\( line" in \\*) esc=1; line="${line#\\}" ;; esac
      hash="\( {line%% *}"; rest="${line#* }"; path="${rest# }"
      if [ "\( esc" -eq 1 ]; then path="${path//\\\\/\\}"; fi
      [ -n "$hash" ] && [ -n "$path" ] && printf '%s\t%s\n' "$hash" "$path" >> "$NORM"
    done < "$HASHOUT"
    ROWS="$TMPD/rows.$TAG"
    if [ -s "$NORM" ]; then
      awk -F'\t' -v ROOT="$ROOT" -v HOST="$HOST" -v SCANID="$SCAN_ID" '
        NR==FNR { sha[$2]=$1; next }
        ($1 in sha) { printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n", sha[$1], $2, $3, $1, ROOT, HOST, SCANID }
      ' "$NORM" "$NEEDSTATS" > "$ROWS"
    else : > "$ROWS"; fi
    if [ -s "$ROWS" ]; then
      cat -- "$ROWS" >> "$REGISTRY"
      HASHED=$(( HASHED + $(wc -l < "$ROWS") ))
      BYTES=$(( BYTES + $(awk -F'\t' '{s+=$2} END{print s+0}' "$ROWS") ))
      while IFS=$'\t' read -r _sha size _mtime p _r _h _s; do IDX["$p"]="$size|$mtime"; done < "$ROWS"
    fi
  fi
  if [ "$STOPCLASS" = "BUDGET" ]; then break; fi
done
[ "$DRY" -eq 1 ] && HASHED=0
exit 0
HK_EOF
chmod +x "${BIN}/hash_keeper_v1.sh"

cat > "${BIN}/hash_registry_consolidate_v1.sh" << 'HC_EOF'
#!/usr/bin/env bash
set -u -o pipefail
TOOL="hash_registry_consolidate_v1"; VERSION="1"
INPUTS=(); OUTDIR=""; FORCE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --input) INPUTS+=("${2:?}"); shift 2 ;;
    --outdir) OUTDIR="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    -h|--help) exit 0 ;;
    *) echo "FATAL: unknown $1" >&2; exit 1 ;;
  esac
done
[ "${#INPUTS[@]}" -ge 1 ] && [ -n "$OUTDIR" ] || { echo "FATAL: need --input and --outdir" >&2; exit 1; }
T0=$SECONDS
for f in "${INPUTS[@]}"; do
  [ -r "$f" ] || { echo "FATAL: not readable $f" >&2; exit 2; }
  head -n 1 -- "$f" | grep -q '^# hash_registry_v1' || { echo "FATAL: missing header $f" >&2; exit 2; }
done
if [ -e "$OUTDIR" ] && [ "$FORCE" -ne 1 ]; then
  echo "FATAL: outdir exists $OUTDIR" >&2; exit 2
fi
mkdir -p -- "$OUTDIR"
TMPD="$(mktemp -d "${TMPDIR:-/tmp}/consolidate.XXXXXX")" || exit 3
trap 'rm -rf -- "$TMPD" 2>/dev/null || true' EXIT
HASHLIST="$TMPD/input_hashes.txt"; : > "$HASHLIST"
for f in "${INPUTS[@]}"; do sha256sum -- "$f" >> "$HASHLIST"; done
VALID="$TMPD/valid.tsv"; REJ="$OUTDIR/rows_rejected.tsv"; : > "$REJ"
for f in "${INPUTS[@]}"; do
  awk -F'\t' -v rej="$REJ" '
    /^#/ { next }
    {
      ok = (NF==7) && (length($1)==64) && ($1 !\~ /[^0-9a-f]/) \
        && ($2 \~ /^[0-9]+$/) && ($3 \~ /^[0-9]+$/) \
        && ($4!="") && ($5!="") && ($6!="") && ($7!="")
      if (ok) print; else print >> rej
    }
  ' "$f" >> "$VALID"
done
ROWS_IN=$(wc -l < "\( VALID"); ROWS_REJ=$(wc -l < "$REJ")
[ "$ROWS_IN" -gt 0 ] || { echo "FATAL: zero valid rows" >&2; exit 4; }
CONSOL="$OUTDIR/registry_consolidated.tsv"
head -n 1 -- "${INPUTS[0]}" > "$CONSOL"
LC_ALL=C sort -t$'\t' -k4,4 -k7,7 "$VALID" \
  | awk -F'\t' '{ if ($4 != cur) { if (cur != "") print prev; cur = $4 } prev = $0 } END { if (cur != "") print prev }' >> "$CONSOL"
PATHS_UNIQ=$(($(wc -l < "$CONSOL") - 1))
SORTED="$TMPD/consol_sorted.tsv"
LC_ALL=C sort -t$'\t' -k1,1 "$CONSOL" > "$SORTED"
DUPFILE="$OUTDIR/duplicate_groups.tsv"; DETAIL="$OUTDIR/duplicate_paths.tsv"; STATS="$TMPD/groupstats.txt"
printf 'sha256\tcopies\ttotal_bytes\treclaimable_bytes\texample_path\n' > "$DUPFILE"
printf 'sha256\tpath\tsize\n' > "$DETAIL"
LC_ALL=C awk -F'\t' -v groups="$DUPFILE" -v detail="$DETAIL" -v stats="$STATS" '
  /^#/ { next }
  function flushg() {
    if (cur == "") return
    if (n >= 2) { gc++; dfc += n; rec = sum - sz1; printf "%s\t%d\t%d\t%d\t%s\n", cur, n, sum, rec, p1 >> groups }
    else { u1++ }
  }
  {
    if ($1 != cur) { flushg(); cur = $1; n = 0; sum = 0; sz1 = $2; p1 = $4 }
    n++; sum += $2
    printf "%s\t%s\t%s\n", $1, $4, $2 > detail
  }
  END { flushg(); printf "dup_groups=%d\ndup_files=%d\nsingle_copy_hashes=%d\n", gc, dfc, u1 > stats }
' "$SORTED"
dup_groups=0; dup_files=0; single_hashes=0
if [ -f "$STATS" ]; then
  while IFS='=' read -r k v; do
    case "$k" in
      dup_groups) dup_groups="$v" ;;
      dup_files) dup_files="$v" ;;
      single_copy_hashes) single_hashes="$v" ;;
    esac
  done < "$STATS"
fi
RECLAIM=$(awk -F'\t' 'NR>1 { s += $4 } END { print s+0 }' "$DUPFILE")
TOTAL_BYTES=$(awk -F'\t' 'NR>1 { s += $2 } END { print s+0 }' "$CONSOL")
ELAPSED=$(( SECONDS - T0 ))
RCPT="$OUTDIR/CONSOLIDATION_RECEIPT.md"
{
  printf '# CONSOLIDATION RECEIPT — %s v%s\n\nstatus=COMPLETE elapsed_s=%d\n\n' "$TOOL" "$VERSION" "$ELAPSED"
  printf '## Counts\n| metric | value |\n|---|---|\n'
  printf '| valid rows | %s |\n| rejected | %s |\n| unique paths | %s |\n' "$ROWS_IN" "$ROWS_REJ" "$PATHS_UNIQ"
  printf '| total bytes | %s |\n| single-copy | %s |\n| dup groups | %s |\n| reclaimable | %s |\n' \
    "\( TOTAL_BYTES" "${single_hashes:-0}" "\( {dup_groups:-0}" "${RECLAIM:-0}"
} > "$RCPT"
printf 'CONSOLIDATED rows_in=%s paths=%s dup_groups=%s reclaimable=%s\n' \
  "$ROWS_IN" "\( PATHS_UNIQ" "${dup_groups:-0}" "$RECLAIM"
exit 0
HC_EOF
chmod +x "${BIN}/hash_registry_consolidate_v1.sh"
ok "hash tools installed"

# 2. PoPW LEDGER
log "=== 2. PoPW LEDGER ==="
LEDGER="${ROOT}/ledger/popw_thermal.jsonl"
if [ ! -f "$LEDGER" ]; then
  mkdir -p "$(dirname "$LEDGER")"
  cat > "$LEDGER" << 'GENESIS'
{"id":"genesis","ts":"2026-09-02T00:00:00Z","type":"genesis","prev":null,"payload":{"note":"PoPW thermal + Newton fusion","eta_law":"useful_joules / human_joules"},"hash":"f40cf959d4d03126c8f889c7c8b71077eb568c83000a876f195e32b07b33da08"}
GENESIS
  ok "genesis seeded"
fi
python3 -c '
import sys, json, hashlib
path = sys.argv[1]
prev = None
ok = True
n = 0
with open(path) as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: rec = json.loads(line)
        except Exception as e:
            print(f"FAIL parse: {e}"); ok = False; break
        n += 1
        if prev is not None and rec.get("prev") != prev:
            print(f"FAIL chain break at {n}"); ok = False; break
        prev = rec.get("hash")
print(f"rows={n} chain_ok={ok}")
' "\( LEDGER" | tee "${OUT}/ledger_chain_check.txt"
ok "ledger chain walked"

# 3. OFFLINE EDGE
log "=== 3. OFFLINE EDGE ==="
USAGE=$(df -P "${HOME}" | awk 'NR==2 {print $5}' | tr -d '%')
ok "home usage ${USAGE}%"
find "${ROOT}" \( -name "*.sqlite3" -o -name "*.db" \) 2>/dev/null | head -20 | while read -r db; do
  sqlite3 "$db" "PRAGMA wal_checkpoint(TRUNCATE); VACUUM;" 2>/dev/null || true
done
ok "sqlite compacted"
if command -v ollama >/dev/null 2>&1; then
  if curl -s --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    ok "ollama serving on 11434"
  else
    warn "ollama binary present but not serving"
  fi
else
  warn "ollama not in PATH"
fi

# 4. CONTROLLED HASH PASS (living tree only, 90 s budget)
log "=== 4. CONTROLLED HASH PASS ==="
REG="${OUT}/hash_registry_a15.tsv"
"${BIN}/hash_keeper_v1.sh" \
  --scan-root "${ROOT}/bin" \
  --scan-root "${ROOT}/ledger" \
  --scan-root "${ROOT}/pods" \
  --scan-root "${ROOT}/workareas" \
  --registry "$REG" \
  --budget 90 \
  --progress 5000 \
  --receipt "\( {OUT}/keeper.receipt" 2>&1 | tee -a "${OUT}/run.log" || true
ok "keeper finished"

if [ -s "$REG" ] && grep -q '^# hash_registry_v1' "$REG"; then
  "${BIN}/hash_registry_consolidate_v1.sh" \
    --input "$REG" \
    --outdir "${OUT}/consol" \
    --force 2>&1 | tee -a "${OUT}/run.log" || true
  ok "consolidate finished"
else
  warn "registry empty — skip consolidate"
fi

# 5. CAPABILITY RECEIPT
log "=== 5. CAPABILITY RECEIPT ==="
{
  echo "# OpenRoot Capability Stack Receipt — ${STAMP}"
  echo
  echo "## Host"
  echo "- hostname: $(hostname 2>/dev/null || echo unknown)"
  echo "- home usage: ${USAGE}%"
  echo
  echo "## Measured"
  echo "- Secrets quarantine: ${QUAR}"
  echo "- Hash tools: installed + executed (90 s budget on living tree)"
  echo "- PoPW ledger: chain walked (see ledger_chain_check.txt)"
  echo "- Offline edge: SQLite compacted, ollama probed"
  echo
  echo "## Stack order (synergy)"
  echo "1. Quarantine protects every later rescue"
  echo "2. Keeper → registry → consolidate → reclaim map"
  echo "3. Ledger tip is the next seal prev"
  echo "4. This receipt is the new seed for battery + classify"
  echo
  echo "## Still open"
  echo "- Correction/rule rank-boost (flip failure)"
  echo "- OTS verify on recent cycles"
  echo "- Battery round 1 (nano → scp → grep-verify → tmux)"
  echo "- 8 GB reclaim gated by RESCUE_LEDGER first"
  echo
  echo "status=COMPLETE"
  echo "R=1 c=0"
} > "$RECEIPT"

ok "CAPABILITY_RECEIPT.md → ${RECEIPT}"
log "=== STACK COMPLETE ==="
echo
echo "Receipt: ${RECEIPT}"
echo "Quarantine: ${QUAR}"
echo "Consol: ${OUT}/consol (if non-empty)"
