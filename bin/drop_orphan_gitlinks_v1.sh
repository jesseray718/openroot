#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# drop_orphan_gitlinks_v1.sh - remove gitlinks (mode 160000) that have no .gitmodules entry, via a PR branch.
# Usage: MODE=dry|live bash drop_orphan_gitlinks_v1.sh      (dry is the default and changes nothing)
# Why: a gitlink without a .gitmodules URL makes `git submodule foreach` die with
#   "fatal: No url found for submodule path '<path>' in .gitmodules"  (this breaks actions/checkout cleanup).
# Index-only: working-tree directories and their inner .git are never touched or deleted.
# Exact paths are appended to .gitignore so an automated `git add -A` cannot re-add them.
set -euo pipefail
REPO="${REPO:-jesseray718/openroot}"
CLONE="${CLONE:-$HOME/github/openroot}"
MODE="${MODE:-dry}"
BR="${BR:-fix/drop-orphan-gitlinks}"
cd "$CLONE"

find_orphans() {
  local -A mapped=()
  local k p
  if [ -f .gitmodules ]; then
    while read -r k p; do mapped["$p"]=1; done < <(git config -f .gitmodules --get-regexp '^submodule\..*\.path$' || true)
  fi
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    [ -n "${mapped[$p]:-}" ] || printf '%s\n' "$p"
  done < <(git ls-files -s | awk -F'\t' '$1 ~ /^160000 / {print $2}')
}

mapfile -t ORPHANS < <(find_orphans)
echo "ORPHAN_GITLINKS=${#ORPHANS[@]}"
printf '  %s\n' "${ORPHANS[@]}"
[ "${#ORPHANS[@]}" -gt 0 ] || { echo "Nothing to do."; exit 0; }
if [ "$MODE" != live ]; then echo "DRY RUN: nothing changed. Rerun with MODE=live to open a PR."; exit 0; fi

[ -z "$(git status --porcelain)" ] || { echo "FATAL: clone has uncommitted changes"; git status --short | head -5; exit 1; }
git fetch --quiet origin main
git checkout --quiet -B "$BR" origin/main
mapfile -t ORPHANS < <(find_orphans)
[ "${#ORPHANS[@]}" -gt 0 ] || { echo "origin/main has no orphan gitlinks; nothing to do."; exit 0; }
for p in "${ORPHANS[@]}"; do git rm -q --cached -- "$p"; done
touch .gitignore
grep -qxF '# nested repos that were committed as gitlinks without .gitmodules (never submodules)' .gitignore \
  || printf '\n# nested repos that were committed as gitlinks without .gitmodules (never submodules)\n' >> .gitignore
for p in "${ORPHANS[@]}"; do grep -qxF "/$p/" .gitignore || echo "/$p/" >> .gitignore; done
git add .gitignore
git commit -q -m "fix: drop ${#ORPHANS[@]} orphan gitlink(s) with no .gitmodules entry (breaks checkout cleanup in Scorecard)"
git push -q -u origin "$BR"
BODY="Removes gitlinks that have no .gitmodules entry, which make git submodule foreach fail with 'No url found for submodule path' and fail the OpenSSF Scorecard job (persist-credentials: false).

Paths (index-only removal; files and inner .git on disk are untouched; added to .gitignore):
$(printf -- '- %s\n' "${ORPHANS[@]}")"
gh pr create --repo "$REPO" --head "$BR" --title "fix: drop orphan gitlinks (Scorecard checkout failure)" --body "$BODY"
echo "NEXT: PR=<number> MODE=dry bash ~/openroot/bin/ship_green_squash_v4.sh"
