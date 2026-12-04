#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# ship_green_squash_v3.sh - squash-merge ONE green PR, then append a receipt built from GitHub's facts.
# Usage: PR=177 MODE=dry bash ship_green_squash_v3.sh      (or: bash ship_green_squash_v3.sh 177)
# Dry (default) changes nothing: no checkout, no reset, no write. Live needs a clean tree.
# Fixes vs v2: PR read from env or $1; checks read as name<TAB>bucket (JSON first, plain text fallback), parsed on TABs
# because "Analyze (python)" contains spaces;
# pending/failed `gh pr checks` exit codes no longer kill the script silently; empty output is not green;
# dry run no longer resets the clone; merge pinned to the head SHA that was checked; receipt title from GitHub.
set -euo pipefail
REPO="${REPO:-jesseray718/openroot}"
CLONE="${CLONE:-$HOME/github/openroot}"
PR="${PR:-${1:-}}"
MODE="${MODE:-dry}"
[ -n "$PR" ] || { echo "usage: PR=<number> [MODE=dry|live] bash $0   (or: bash $0 <number>)"; exit 2; }
case "$PR" in *[!0-9]*) echo "FATAL: PR must be a number, got '$PR'"; exit 2;; esac
cd "$CLONE"
gv() { gh pr view "$PR" --repo "$REPO" --json "$1" --jq "$2"; }
STATE=$(gv state .state)
MERGE=$(gv mergeable .mergeable)
TITLE=$(gv title .title)
HEAD=$(gv headRefOid .headRefOid)
echo "=== ship_green_squash_v3: PR #$PR '$TITLE' head=${HEAD:0:10} state=$STATE/$MERGE MODE=$MODE ==="
[ "$STATE" = OPEN ] && [ "$MERGE" = MERGEABLE ] || { echo "FATAL: need OPEN/MERGEABLE"; exit 1; }
CHECKS=$(gh pr checks "$PR" --repo "$REPO" --json name,bucket --jq '.[] | [.name,.bucket] | @tsv' 2>/dev/null || true)
[ -n "$CHECKS" ] || CHECKS=$(gh pr checks "$PR" --repo "$REPO" 2>/dev/null || true)
[ -n "$CHECKS" ] || { echo "FATAL: no check output - silence is not green"; exit 1; }
BAD=$(printf '%s\n' "$CHECKS" | awk -F'\t' '$2!="pass" && $2!="skipping" && $2!=""')
if [ -n "$BAD" ]; then echo "FATAL: checks not green:"; echo "$BAD"; exit 1; fi
echo "CHECKS: $(printf '%s\n' "$CHECKS" | grep -c .) reported, none failing or pending"
if [ "$MODE" != live ]; then echo "DRY RUN: nothing changed. Rerun with MODE=live."; exit 0; fi
[ -z "$(git status --porcelain)" ] || { echo "FATAL: clone has uncommitted changes; refusing to reset"; git status --short | head -5; exit 1; }
gh pr merge "$PR" --repo "$REPO" --squash --delete-branch --match-head-commit "$HEAD"
SHA=$(gv mergeCommit .mergeCommit.oid)
[ -n "$SHA" ] && [ "$SHA" != null ] || { echo "FATAL: mergeCommit empty - not guessing the SHA"; exit 1; }
git fetch --quiet origin main
git checkout --quiet main
git reset --hard origin/main
{ printf '\n## %s - PR #%s merged via ship_green_squash_v3 (squash `%s`)\n\nTitle (from GitHub): %s\n' "$(date -u +%Y-%m-%d)" "$PR" "$SHA" "$TITLE"
  [ -z "${NOTE:-}" ] || printf 'Operator note (typed, unverified): %s\n' "$NOTE"; } >> WORK_LOG.md
git add WORK_LOG.md
git commit -q -m "receipt: PR $PR squash SHA $SHA"
git push origin main 2>/dev/null || { echo "push rejected - rebasing receipt, no force"; git fetch origin main; git rebase origin/main; git push origin main; }
echo "=== DONE ==="
git log --oneline -3
