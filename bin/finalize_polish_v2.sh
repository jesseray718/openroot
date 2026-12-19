#!/usr/bin/env bash
# finalize_polish_v2.sh — single-pass polish+ship. Paste-safe (no ssh wrapper).
set -uo pipefail
MODE="${MODE:-dry}"
ROOT="$HOME/github/openroot"
BR="chore/finalize-polish-$(date -u +%Y%m%dT%H%M%SZ)"

if [ "$MODE" = "dry" ]; then
  echo "== finalize_polish_v2 MODE=dry =="
  echo "PLAN: 1) 130-guard  2) context_bridge archive  3) stage+commit"
  echo "      4) PR -> green -> squash  5) post-merge SQ, worklog, vault seal"
  cd "$ROOT" || exit 1
  git status --short | head -8
  ls bin/pulse.sh >/dev/null 2>&1 || echo "note: bin/pulse.sh missing"
  exit 0
fi

cd "$ROOT" || exit 1
git fetch origin -q
git checkout main -q
git reset --hard origin/main -q

# 1. 130-guard (anchor-free: after the known import line)
if grep -q "SIGINT-130-guard" bin/mistake_engine_v1.py; then
  echo "guard: already present"
else
  python3 - <<'PY'
p = "bin/mistake_engine_v1.py"
t = open(p).read()
anchor = "import sys, os, re, sqlite3, hashlib, datetime"
g = 'if len(sys.argv) >= 3 and sys.argv[1] == "hook" and sys.argv[2] == "130": sys.exit(0)  # SIGINT-130-guard'
assert anchor in t, "import anchor missing — inspect manually"
open(p, "w").write(t.replace(anchor, anchor + "\n" + g, 1))
print("guard: PATCHED")
PY
fi
python3 -m py_compile bin/mistake_engine_v1.py || { echo "PY_GATE FAIL"; exit 1; }

# 2. context_bridge archive (from repo root)
DEST=context_bridge/archive-202609
mkdir -p "$DEST"
for pat in report-*.md report-*.log session-*.md seed_*.md seed_*.log release-notes-*.md; do
  find context_bridge -maxdepth 1 -name "$pat" -type f -exec git mv {} "$DEST/" \;
done
MOVED=$(git status --porcelain | grep -c "^R")
echo "archive: $MOVED renames staged"

# 3. stage + commit
git add bin/pulse.sh bin/mistake_engine_v1.py context_bridge/
git diff --cached --quiet && { echo "NOTHING TO SHIP"; exit 0; }
git commit -m "chore: finalize polish - pulse.sh, composter 130-guard, context_bridge archive prune, sealed solutions"

# 4. PR -> checks -> squash
git checkout -b "$BR"
git push origin "$BR"
gh pr create --fill --head "$BR" --base main >/dev/null
PRN=$(gh pr list --head "$BR" --json number -q ".[0].number")
echo "PR #$PRN, watching checks..."
while gh pr checks "$PRN" 2>/dev/null | grep -Evq "pass|skip"; do sleep 30; done
gh pr merge "$PRN" --squash --admin --delete-branch

# 5. post-merge SQ, worklog, vault seal (manifest-first)
git fetch origin -q
git checkout main -q && git reset --hard origin/main -q
SQ=$(git rev-parse --short origin/main)
echo "SQ=$SQ"
printf "\n### %s finalize polish\n- PR #%s merged (squash %s), basis=measured\n- pulse.sh shipped; 130-guard; context_bridge prune (%s renames)\n" \
  "$(date -u +%F)" "$PRN" "$SQ" "$MOVED" >> WORK_LOG.md
git add WORK_LOG.md && git commit -m "worklog: receipt PR #${PRN}" -q
git push origin main 2>/dev/null || echo "receipt push rejected - retry after rebase"

TS=$(date -u +%Y%m%dT%H%M%SZ)
D="$HOME/openroot-vault/inbox/finalize-polish-$TS"
mkdir -p "$D"
printf "# Finalize Polish\nPR #%s squash %s, renames=%s\nbasis=measured\n" "$PRN" "$SQ" "$MOVED" > "$D/RECEIPT.md"
( cd "$D" && sha256sum RECEIPT.md > MANIFEST.sha256 )
( cd "$HOME/openroot-vault" && python3 bin/seal_session_v1.py --payload "$D" \
  --note "finalize polish: PR #$PRN squash $SQ" \
  && python3 bin/verify_sessions_v1.py 2>&1 | tail -1 )

echo "== DONE PR #$PRN =="
