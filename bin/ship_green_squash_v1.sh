#!/usr/bin/env bash
# ship_green_squash_v1.sh — commit staged docs, push branch, open PR, wait green, squash-merge, receipt. MODE=dry default.
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${MODE:-dry}"
BRANCH="${BRANCH:-docs/milestone-canon-convergence}"
TITLE="${TITLE:-docs: add dossier hash canon convergence milestone (PR #181)}"
BODY="${BODY:-Milestone entry for README and landing page: dossier hash canonicalization converged in PR #181 (ae820b1). Basis: measured; live VERDICT=MATCH attestations in WORK_LOG.}"
BASE="${BASE:-main}"

echo "MODE=$MODE BRANCH=$BRANCH"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then :; else
  echo "FATAL: nothing staged/modified to ship"; exit 1; fi
git fetch origin
LOCAL_AHEAD=$(git rev-list --count origin/main..main)
[ "$LOCAL_AHEAD" -eq 0 ] || { echo "FATAL: local main ahead of origin by $LOCAL_AHEAD — reconcile first"; exit 1; }

if [ "$MODE" != "live" ]; then
  echo "DRY-RUN OK — would: branch $BRANCH, commit staged files, push, PR, wait-green, squash-merge."
  git status --short; exit 0; fi

git checkout -b "$BRANCH"
git add README.md site/ index.html 2>/dev/null || git add -u
git commit -m "$TITLE"
git push -u origin "$BRANCH"
sleep 3   # let GitHub register the branch before gh touches it
PR_URL=$(gh pr create --head "$BRANCH" --title "$TITLE" --body "$BODY")
PR_NUM=$(basename "$PR_URL")
echo "PR: #$PR_NUM"

echo "waiting for green checks..."
gh pr checks "$PR_NUM" --watch >/dev/null 2>&1 || true
FAILED=$(gh pr checks "$PR_NUM" 2>/dev/null | grep -c "fail" || true)
if [ "$FAILED" -gt 0 ]; then
  echo "CHECKS FAILED ($FAILED) — PR left open for inspection: $PR_URL"; exit 1; fi
echo "GREEN."

gh pr merge "$PR_NUM" --squash --delete-branch
git checkout "$BASE" && git fetch --prune origin && git reset --hard "origin/$BASE"

# Receipt: measured post-merge values only
MERGE_STATE=$(gh pr view "$PR_NUM" --json state --jq '.state')
[ "$MERGE_STATE" = "MERGED" ] || { echo "FATAL: PR not merged, no receipt"; exit 1; }
REAL_SHA=$(git log --format="%h" -1 "origin/$BASE")
printf -- "- PR #%s squash-merged: %s — %s\n" "$PR_NUM" "$REAL_SHA" "$TITLE" >> WORK_LOG.md
git add WORK_LOG.md
git commit -m "receipt: PR ${PR_NUM} squash SHA ${REAL_SHA}"
git push origin "$BASE"
echo "DONE: PR #$PR_NUM merged as $REAL_SHA, receipt pushed."
