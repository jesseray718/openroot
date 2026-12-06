#!/usr/bin/env bash
set -euo pipefail
ROOT=/home/jesse/openroot
RUN=$ROOT/workareas/quiz-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$RUN"
mkdir -p "$ROOT/corpus/briefings"
export OPENROOT=$ROOT OLLAMA_URL=http://127.0.0.1:11434
export GEN_MODEL=${GEN_MODEL:-qwen2.5:3b} VFY_MODEL=${VFY_MODEL:-granite4:1b}

# Briefing = the quiz's grounding context. Questions below test whether
# the engine holds THIS system, not a generic one.
BRIEF=$ROOT/corpus/briefings/quiz.md
cat > "$BRIEF" << 'BEOF'
# OpenRoot Briefing (quiz grounding)
- Mission: OpenRoot = infrastructure layer of AeroCement Commons — open fabrication
  platform + permanent registry of open designs. Shelter, heat, compute. Five survival
  pillars. AeroCement panel: opencell interconnected material, airflow inlet/outlet,
  passive solar absorption, stack-effect heat flow to thermal-mass storage, no moving
  powered parts. Geodesic geometry, thermal mass, ferrocement tanks, aquaponics. GFRC
  (alkali-resistant glass) as complementary thin-shell technique. Thixotropic surfactant
  gel mixed via stator motor: close-packing of spheres/voids; expansion stop-line on
  mixing container decides closed cells (buoyant/insulating) vs open cells (breathing).
- Machines: optiplex3060 = Ubuntu 24.04 OptiPlex, 15GiB RAM, Ollama on :11434, RAPL
  metered via /usr/local/bin/rapl_read.sh (NOPASSWD sudoer), cron 08:00 daily
  bin/autodossier_sealed_cycle_v1.sh. a15 = Android/Termux ARM64 phone, Tailscale
  100.122.169.43 alias jesse@. Two devices, one tailnet, Syncthing folders
  (termlogs48 one-way phone->optiplex, openroot, mp38w-wrryj, default ~/Sync) - paused
  for staged unpause.
- Key paths (optiplex): /home/jesse/openroot (hub), lib/openroot_tidbit/ (sealing
  substrate: schema, seal, merkle, stage0), bin/cell_schema.py (pods; BLAKE2b-256
  mislabeled 'blake3'), pods/cells.pod.sqlite3 (canonical), receipts/stage0/,
  ledger/ads_sealed_chain.jsonl (tip 538ae73a... OTS-stamped),
  ledger/receipts/ots/, corpus/dossiers/, openroot-dossier/ (cloned repo, PRs #2-#6),
  workareas/<UTC-stamped>/, WORK_LOG.md (append-only receipts).
- Doctrine: gate first, receipts after; never destroy (park/supersede); payload never
  in git (tips+receipts in git); no pushed-history rewrites; no /home/jesse absolute
  paths in public files; every claim names basis (measured/estimate/hypothesis);
  Landauer quoted with bits AND temperature (298.15K, 4,648-bit per-op floor);
  digest-flow rule (pod cells BLAKE2b-256, tidbits BLAKE3, composed sets SHA-256);
  error bodies beat theories; one stage exits with artifact+receipt before next.
- GitHub: jesseray718/openroot (main, PR #169 AeroCement core concept, #172 tidbit
  substrate squash e0e6c0a3), jesseray718/openroot-dossier (PRs #2-#6).
- Cross-device receipt (2026-11-30T07:53:21Z): dossier sealed optiplex
  (tid t:de7a7c537d05aec0ec...), verified on a15 from 7KB artifacts alone,
  seal+sha256+blake3+bytes all True, basis measured.
- Merkle levels: repo@commit -> snapshot root -> per-file BLAKE3 -> tidbit cells ->
  dependency DAG (S/A/D: Source->Action->Destination; two tidbits connect when one's
  Destination feeds another's Source) -> composed-set root.
- Known open threads: remaining OPEN registry entries; whitepaper v1.4 landing
  (capture was v1.3); two-clones split (one tree, two remotes = trap);
  stage0 dedupe clusters unprocessed; a15 census 135k files needs tightened filters.
BEOF

# The 22 questions. Q22 is the synthesis challenge.
cat > "$RUN/questions.txt" << 'QEOF'
Q01: In one sentence, what is OpenRoot, and what is it the infrastructure layer of?
Q02: Name the five survival pillars and the panel's heat mechanism (inlet to storage, no moving parts).
Q03: How does the thixotropic surfactant mixing process decide between closed (insulating) and open (breathing) cells?
Q04: What are the two machines, their roles, and the address that connects them?
Q05: What are the five levels of the provenance Merkle, top to bottom, and what does each level's hash family verify?
Q06: State the digest-flow rule: which algorithm feeds which parent at pod, tidbit, and composed-set levels?
Q07: What does the pod 'blake3' column ACTUALLY contain, and why is that a known footgun?
Q08: Where does the canonical pod live (full path), and what sealed the registry entry 952a6b6cee7d to it?
Q09: What is the seal-material boundary rule for tidbit IDs, and why must id/blake3_mode be excluded from the digest?
Q10: Recite the receipt from the cross-device test of 2026-11-30: what was sealed, which models generated it, and what four checks passed on a15?
Q11: What are the doctrine rules for destroying things, for payloads vs git, and for Landauer figures?
Q12: What automation runs daily on optiplex, from which crontab line, writing to which log?
Q13: A script arrives from an AI assistant over chat. Name the THREE gates it must pass before execution, in order, and why each exists.
Q14: Which two GitHub repos exist, what merged in PR #169 and PR #172, and what is the squash SHA of #172?
Q15: Why is one working tree serving two remotes a trap? Describe the failure you would predict, from an incident you actually had.
Q16: A salvaged manifest maps files to 'optiplex:.env'. Why is that dangerous, what class of bug causes it, and what guard prevents it?
Q17: RAPL gives you joules. Walk through making that a receipt: what else must be measured, named, and anchored?
Q18: What is the S/A/D grammar, where did it come from, and what is the exact edge rule for the synergy graph?
Q19: What does 'trusted zero-recompute' mean precisely - what does it prove, and what does it explicitly NOT prove?
Q20: The chain ads_sealed_chain.jsonl has one row and one OTS proof. Explain what a Bitcoin-confirmed OTS upgrade adds, and what it still does not guarantee.
Q21: Name the open threads right now (registry, whitepaper, clones, dedupe) and the correct ORDER to attack them, with reasoning from the doctrine.
Q22: SYNTHESIS CHALLENGE: identify the single highest-leverage missing piece in the system as briefed, then WRITE ONE COMPLETE SCRIPT - in bash heredoc style, copy-pasteable, bash -n checkable, no triple backslashes - that upgrades, updates, optimizes, or integrates that piece. Follow the doctrine inside the script itself: gates first, receipts after, no destruction, env-var paths. Answer with the diagnosis first, then the full script in a single fenced block.
QEOF

echo "[quiz] briefing: $(wc -c < "$BRIEF") bytes; questions: $(grep -c '^Q[0-9]' "$RUN/questions.txt")"
n=0
while IFS= read -r q; do
  n=$((n+1))
  echo "[quiz] Q$(printf '%02d' $n) asking..."
  OUT="$RUN/cycle_$(printf '%02d' $n).out"
  python3 "$ROOT/openroot-dossier/bin/autodossier.py" "ask" "quiz" > "$OUT" 2>"$RUN/e_$(printf '%02d' $n).err" \
    || { echo "  FAILED: $(head -2 "$RUN/e_$(printf '%02d' $n).err")"; continue; }
  DP=$(grep -oE '/home/[^ ]+dossier-[^ ]+\.md' "$OUT" | tail -1)
  if [ -n "$DP" ] && [ -f "$DP" ]; then cp "$DP" "$RUN/a_$(printf '%02d' $n).md"; else cp "$OUT" "$RUN/a_$(printf '%02d' $n).md"; fi
  echo "  -> $(wc -c < "$RUN/a_$(printf '%02d' $n).md") bytes"
done < "$RUN/questions.txt"

cat > "$RUN/QUIZ_RECEIPT.md" << 'REOF'
# QUIZ RECEIPT
run: $RUN
date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)
generator: ${GEN_MODEL}  verifier: ${VFY_MODEL}
grounding: briefing.md (measured system state, not memory)
scores: NOT GRADED YET (grading pass is a separate receipt)
basis: hypothesis_pending_human_review
REOF
sed -i "s|\$RUN|$RUN|" "$RUN/QUIZ_RECEIPT.md"
echo "[quiz] DONE. answers in $RUN — paste the ones you want graded."
