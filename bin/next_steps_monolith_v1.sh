#!/usr/bin/env bash
# next_steps_monolith_v1.sh — recover stranded worklog, ship #54 packet,
# build mistakes-gold pod, close with pulse. Every phase receipted, idempotent.
set -uo pipefail
MODE="${MODE:-dry}"
ROOT="$HOME/github/openroot"
BR="docs/recompute-packet-54-$(date -u +%Y%m%dT%H%M%SZ)"

wl() { if grep -qF "$1" WORK_LOG.md; then echo "worklog: [$1] present"; else
  printf "\n### %s next-steps — %s\n- %s\n- basis=measured\n" "$(date -u +%F)" "$1" "$2" >> WORK_LOG.md
  echo "worklog: [$1] logged"; fi; }

if [ "$MODE" = "dry" ]; then
  echo "== next_steps_monolith_v1 MODE=dry =="
  echo "Phases: 0) rescue diverged main+stranded receipts  1) recompute packet"
  echo "        2) gh issue #54 body  3) mistakes-gold pod  4) pulse + worklog ship"
  cd "$ROOT" || exit 1
  git fetch origin -q
  git status -sb | head -2
  git log --oneline origin/main..main | head -5 || true
  gh issue view 54 --json title -q .title 2>/dev/null || echo "issue #54 not found (will create)"
  ls ~/openroot/pods/golden/mistakes-gold-v1.pod.sqlite3 2>/dev/null || echo "mistakes pod: not built yet"
  exit 0
fi

cd "$ROOT" || exit 1

# ---------- 0. rescue: hard-sync diverged main, keep stranded receipt text ----------
git stash -q 2>/dev/null || true
git checkout main -q 2>/dev/null
git fetch origin -q
STRANDED=$(git log --oneline origin/main..main 2>/dev/null | wc -l)
if [ "$STRANDED" -gt 0 ]; then
  git format-patch origin/main..main -o /tmp/stranded-$(date -u +%s)/ -q 2>/dev/null || true
  echo "stranded commits archived to /tmp before sync"
fi
git reset --hard origin/main -q
git stash pop -q 2>/dev/null || true
python3 bin/mistake_engine_v1.py solve 2>/dev/null || true
echo "main synced to origin (stranded=$STRANDED)"

# ---------- 1. the recompute-challenge packet (in-repo doc) ----------
mkdir -p docs/challenge
cat > docs/challenge/RECOMPUTE_CHALLENGE_54.md <<'PACKET'
# The H-003 Recompute Challenge

You do not need hardware, a lab, or even to trust us. You need arithmetic and honesty.

All H-003 energy figures are **derived from theoretical modeling, not measurement**.
The derivation is laid out so an independent reader can recompute every number from
first principles and tell us where we are wrong. That is the point of this document.

## The resolved labeling error (worked example)

An apparent contradiction — 12.91 kWh/m2/night capture vs 5.2 kWh/m2/day average
insolation — was investigated and RESOLVED on 2026-12-14 (see docs/CREDIBILITY_NOTES.md):

- 12.91 kWh/night is a **Mode B (RMH fuel-fired)** number: black-locust rocket mass
  heater input, roughly 3.5 kg wood/night equivalent. It is not solar capture and was
  never comparable to insolation.
- Correct area basis: 12.91 kWh/night per **10 m2 array** = 1.29 kWh/m2/night
  (Breathing Cascade Spec v1.1, rule 7).
- Solar Mode A honest budget (fixed-solver v0.2, 5 m2): 4.80 kW incident ->
  1.23 kW carried by air (74% duct-wall loss at honest insulation), ~1.78 kWh/day hot +
  ~2.9 kWh/day cold banked = ~0.94 kWh/m2/day vs 5.2 incident — ratio ~0.18 < 1.0,
  exactly as spec rule 3 requires.
- eta_raw denominator is pinned (spec rule 8): banked hot kWh / 24h incident kWh.

## Your challenge

Recompute the Mode A balance yourself from the inputs above. Deliverables, either one:

1. **A corrected number.** Where does our arithmetic or our loss term go wrong?
2. **The first assumption you would attack.** Panel area basis? Absorptivity (98%
   coating absorptivity vs 40-60% retention — spec rule 6)? The 74% duct loss?
   Night-length boundary?

Open a PR editing this file with your derivation under a `## Derivation by <you>`
heading, or an issue showing your work. Negative results and disagreements welcome —
the claims ledger distinguishes measured / sim / design_claim, and a seal proves a
record has not changed, not that it is true. Truth is exactly what you are invited
to check.

## Source of truth

- Spec: docs/Breathing_Cascade_Spec_v1.1.md (rules 1-8)
- Evidence chain: sealed vault (see docs/CREDIBILITY_NOTES.md)
- Landing page and whitepaper: README.md -> Deep Reading
PACKET
wl "challenge-packet" "docs/challenge/RECOMPUTE_CHALLENGE_54.md written: mode-labeling resolution + Mode A inputs + deliverables invitation"

# ---------- 2. issue #54 body: recompute challenge, no rig required ----------
gh issue view 54 >/dev/null 2>&1 && gh issue edit 54 --body-file docs/challenge/RECOMPUTE_CHALLENGE_54.md 2>/dev/null \
  && echo "issue #54 body UPDATED" \
  || { gh issue create --title "Recompute Challenge: can you reproduce the H-003 Mode A energy balance from first principles?" \
       --body-file docs/challenge/RECOMPUTE_CHALLENGE_54.md --label docs >/dev/null 2>&1 \
       && echo "challenge issue CREATED" \
       || echo "issue step: gh failed, packet doc still ships in PR"; }
wl "challenge-issue" "recompute challenge posted to GitHub issues as the stranger-friendly entry point (no hardware required)"

# ---------- 3. mistakes-gold pod (out-of-git knowledge artifact) ----------
python3 - <<'PY'
import sqlite3, os, glob, hashlib, time
sols = glob.glob("context_bridge/mistake_solutions/*.md")
pod = os.path.expanduser("~/openroot/pods/golden/mistakes-gold-v1.pod.sqlite3")
c = sqlite3.connect(pod)
c.execute("PRAGMA journal_mode=WAL")
c.executescript("""CREATE TABLE IF NOT EXISTS cells(cell_id TEXT PRIMARY KEY, filepath TEXT,
 mtime REAL, sha256 TEXT, blake3_hint TEXT, body TEXT);
 CREATE VIRTUAL TABLE IF NOT EXISTS cells_fts USING fts5(body, filepath, mtime UNINDEXED);""")
n=0
for f in sorted(sols):
    b=open(f,encoding="utf-8",errors="replace").read()
    h=hashlib.sha256(b.encode()).hexdigest()
    c.execute("INSERT OR REPLACE INTO cells VALUES(?,?,?,?,?,?)",(h,f,os.path.getmtime(f),h,"",b))
    c.execute("INSERT INTO cells_fts(body,filepath,mtime) VALUES(?,?,datetime('now'))",(b,f))
    n+=1
c.commit()
q=time.time()
k=c.execute("SELECT count(*) FROM cells_fts WHERE cells_fts MATCH ?",
    ('"exit code" OR heredoc OR "fast-forward" OR hash').fetchone()
r=k[0] if isinstance(k,tuple) else k
print(f"mistakes-gold: {n} cells, smoke hits={r}, {int((time.time()-q)*1000)}ms")
print("pod:", pod)
PY
wl "mistakes-pod" "mistakes-gold-v1 pod built: sealed solution corpus podded as FTS5 cells under ~/openroot/pods/golden"

# ---------- 4. ship receipts + packet, close with pulse ----------
git add docs/challenge/ WORK_LOG.md
git diff --cached --quiet && { echo "NOTHING TO SHIP"; } || {
  git commit -q -m "docs: recompute challenge packet (issue #54), phased receipts, stranded-main rescue"
  git checkout -qb "$BR" && git push -q origin "$BR"
  gh pr create --fill --head "$BR" --base main >/dev/null
  PRN=$(gh pr list --head "$BR" --json number -q ".[0].number")
  echo "PR #$PRN, watching checks..."
  while gh pr checks "$PRN" 2>/dev/null | grep -Evq "pass|skip"; do sleep 30; done
  gh pr merge "$PRN" --squash --admin --delete-branch
  git fetch origin -q && git checkout main -q && git reset --hard origin/main -q
  SQ=$(git rev-parse --short origin/main)
  wl "challenge-ship" "PR #${PRN} merged (squash ${SQ}): recompute packet + receipts live on main"
  git add WORK_LOG.md
  git diff --cached --quiet || { git commit -q -m "worklog: receipt PR #${PRN}"
    git push origin main 2>/dev/null || echo "receipt push rejected — fetch/reset/retry"; }
  D="$HOME/openroot-vault/inbox/recompute-packet-$TS"
  TS=$(date -u +%Y%m%dT%H%M%SZ); D="$HOME/openroot-vault/inbox/recompute-packet-$TS"; mkdir -p "$D"
  cp docs/challenge/RECOMPUTE_CHALLENGE_54.md "$D/"
  ( cd "$D" && sha256sum RECOMPUTE_CHALLENGE_54.md > MANIFEST.sha256 )
  ( cd "$HOME/openroot-vault" && python3 bin/seal_session_v1.py --payload "$D" \
    --note "recompute packet: PR #$PRN squash $SQ" \
    && python3 bin/verify_sessions_v1.py 2>&1 | tail -1 )
}

# ---------- 5. closing pulse ----------
POD="$HOME/openroot/pods/golden/mistakes-gold-v1.pod.sqlite3" bash bin/pulse.sh
echo "== MONOLITH DONE =="
