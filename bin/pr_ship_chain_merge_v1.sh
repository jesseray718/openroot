#!/usr/bin/env bash
# pr_ship_chain_merge_v1.sh — ship 45-commit dossier line into openroot:main via PR.
# Gate 0: hygiene scan (absolute paths, secrets). Gate 1: branch. Gate 2: push. Gate 3: PR. Gate 4: checks. Gate 5: squash.
set -euo pipefail

cd ~/openroot
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
BR=feat/dossier-chain-verify

echo "== GATE 0: hygiene scan over 45 unique commits =="
DIRTY=0
if git diff --name-only openroot/main...HEAD | xargs grep -l '/home/jesse' 2>/dev/null | grep -v -E '(WORK_LOG|\.md$)' ; then
  DIRTY=1
fi
if git diff --name-only openroot/main...HEAD | xargs grep -l -E '(ghp_[A-Za-z0-9]|gho_[A-Za-z0-9]|[0-9]+-[0-9a-f]{20,}@users\.noreply)' 2>/dev/null ; then
  DIRTY=1
fi
if [ "$DIRTY" = "1" ]; then
  echo "HYGIENE_FAIL — absolute paths or token patterns above. Fix before shipping."; exit 1
fi
echo "HYGIENE_OK"

echo "== GATE 1: branch =="
git fetch openroot main 2>&1 | tail -1
git branch --show-current | grep -q '^main$' || { echo "NOT_ON_MAIN"; exit 1; }
git checkout -b "$BR"

echo "== GATE 2: push =="
git push openroot "$BR"

echo "== GATE 3: PR =="
gh pr create --repo jesseray718/openroot --head "$BR" --base main \
  --title "Merge dossier line: sealed pathway chain verification closed" \
  --body "Squash-merge of openroot-dossier local line (45 commits). Milestone: pathway ledger verified 29/29 on two independent nodes (chain head ec86a92b), attestation chain green, v2 verifier canonical. Receipt in WORK_LOG.md."

echo "== GATE 4: wait for checks =="
gh pr checks --repo jesseray718/openroot --watch || { echo "CHECKS_RED — aborting merge"; exit 1; }

echo "== GATE 5: squash-merge =="
SQUASH_SHA=$(gh pr merge --repo jesseray718/openroot --squash --delete-branch \
  | grep -oE '[0-9a-f]{7,}' | head -1 || true)
echo "SQUASH_SHA=${SQUASH_SHA:-check gh output}"

cat >> WORK_LOG.md <<REC

## $TS — dossier line shipped to openroot via squash-merge
- Branch feat/dossier-chain-verify → PR against openroot:main, hygiene gate passed
- SQUASH_SHA: ${SQUASH_SHA:-see gh output}
- Two-node verified chain head at ship time: ec86a92bd5f96247c9ca7d9741f2ef6ab5402ede56a2f9488b47294161547dd2
REC
git add WORK_LOG.md && git commit -m "receipt: dossier merge PR ${TS}" && git push openroot HEAD:main
echo "DONE ${TS}"
