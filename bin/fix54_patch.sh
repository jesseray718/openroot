#!/usr/bin/env bash
set -uo pipefail
cd "$HOME/github/openroot"
# new issue, don't cannibalize the rig request
gh issue create --title "Recompute Challenge: reproduce the H-003 Mode A energy balance from first principles (no hardware needed)" \
  --body-file docs/challenge/RECOMPUTE_CHALLENGE_54.md --label docs >/dev/null 2>&1 \
  && echo "challenge issue CREATED" || echo "issue create failed (body-file may not exist yet — fine, monolith will write it first)"
git add context_bridge/mistake_solutions/687bd6ca789c7238.md 2>/dev/null
echo "staged: 687bd6ca solution file"
