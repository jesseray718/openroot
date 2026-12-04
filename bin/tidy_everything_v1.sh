#!/usr/bin/env bash
# tidy_everything_v1.sh - one-pass, non-destructive cleanup + audit for the cycle.sh / gitlink saga.
# Works on Termux and Linux. Default MODE=dry changes nothing. MODE=live applies ONLY these actions:
#   (a) PARK stray launchers (move to $PARK, never delete)
#   (b) append nested-repo paths to <repo>/.git/info/exclude (local-only, no commit, no history change)
# It never commits, pushes, rebases, edits tracked files, or touches crontab. Everything else is REPORT-ONLY.
# Usage:  bash tidy_everything_v1.sh            (dry)
#         MODE=live bash tidy_everything_v1.sh  (apply)
# Env overrides: REPOS STRAYS CONFLICT_FILES PARK RCPT_DIR GH_REPO
set -uo pipefail
MODE="${MODE:-dry}"
case "$MODE" in dry|live) ;; *) echo "FATAL: MODE must be dry or live"; exit 2;; esac
TS=$(date -u +%Y%m%dT%H%M%SZ)
PARK="${PARK:-$HOME/.parked}"
RCPT_DIR="${RCPT_DIR:-$HOME/.openroot_receipts}"
REPOS="${REPOS:-$HOME/openroot $HOME/github/openroot}"
STRAYS="${STRAYS:-$HOME/bin/cycle.sh $HOME/.termux/boot/run_hourly.sh}"
CONFLICT_FILES="${CONFLICT_FILES:-$HOME/src/aerocement/rmh.py}"
GH_REPO="${GH_REPO:-jesseray718/openroot}"
OUT=$(mktemp); N_ACT=0; N_FAIL=0; N_REPORT=0
say() { echo "$*" | tee -a "$OUT"; }
act() {
  local d="$1"; shift
  if [ "$MODE" = live ]; then
    if "$@"; then say "DONE   $d"; N_ACT=$((N_ACT+1)); else say "FAIL   $d"; N_FAIL=$((N_FAIL+1)); fi
  else say "WOULD  $d"; N_ACT=$((N_ACT+1)); fi
}
park_file() { mkdir -p "$PARK" && mv -n "$1" "$PARK/$(basename "$1").parked-$TS"; }
append_exclude() { mkdir -p "$1/.git/info" && printf '/%s/\n' "$2" >> "$1/.git/info/exclude"; }
report() { say "REPORT $*"; N_REPORT=$((N_REPORT+1)); }

say "tidy_everything_v1 MODE=$MODE TS=$TS HOST=$(uname -n)"

say; say "== 1. stray launchers (park, never delete)"
for f in $STRAYS; do
  if [ -e "$f" ]; then act "park $f -> $PARK" park_file "$f"; else say "ABSENT $f"; fi
done

say; say "== 2. nested repos and gitlinks"
for repo in $REPOS; do
  [ -d "$repo/.git" ] || { say "SKIP   $repo (not a repo)"; continue; }
  if [ -e "$repo/.git/index.lock" ]; then say "SKIP   $repo (index.lock present, git busy)"; continue; fi
  GL=$(git -C "$repo" ls-files -s 2>/dev/null | awk -F'\t' '$1 ~ /^160000/ {print $2}')
  if [ -n "$GL" ]; then
    echo "$GL" | while read -r g; do report "TRACKED GITLINK $repo : $g  (remove via a PR; not touched here)"; done
  else say "OK     $repo has no tracked gitlinks"; fi
  find "$repo" -mindepth 2 -maxdepth 4 -name .git -not -path "$repo/.git/*" -print 2>/dev/null | while read -r g; do
    rel=$(dirname "$g"); rel="${rel#$repo/}"
    if [ -n "$GL" ] && echo "$GL" | grep -qxF "$rel"; then continue; fi
    if git -C "$repo" check-ignore -q "$rel" 2>/dev/null; then say "OK     $repo : $rel already ignored"
    else act "exclude nested repo $rel in $repo/.git/info/exclude" append_exclude "$repo" "$rel"; fi
  done
done

say; say "== 3. broken callers (cron and Termux boot scripts pointing at missing files)"
{
  crontab -l 2>/dev/null | grep -v '^[[:space:]]*#' | grep -oE '(/|\$HOME/|~/)[^ ">;|]+\.(sh|py)'
  [ -d "$HOME/.termux/boot" ] && grep -ohE '\$HOME/bin/[A-Za-z0-9_.-]+' "$HOME"/.termux/boot/* 2>/dev/null
} | sort -u | while read -r p; do
  q="${p/#\~/$HOME}"; q="${q//\$HOME/$HOME}"
  [ -e "$q" ] || report "MISSING caller target: $q"
done

say; say "== 4. unresolved merge-conflict markers (report only)"
for f in $CONFLICT_FILES; do
  if [ -f "$f" ]; then
    hits=$(grep -nE '^(<<<<<<<|=======$|>>>>>>>)' "$f" | head -5)
    if [ -n "$hits" ]; then report "CONFLICT MARKERS in $f (needs your decision):"; echo "$hits" | tee -a "$OUT"; else say "OK     $f clean"; fi
  else say "ABSENT $f"; fi
done

say; say "== 5. CI status (if gh is available)"
if command -v gh >/dev/null 2>&1; then
  gh run list --repo "$GH_REPO" --workflow scorecard.yml --limit 3 2>&1 | tee -a "$OUT"
else say "SKIP   gh not installed on this host"; fi

say; say "SUMMARY mode=$MODE actions=$N_ACT failed=$N_FAIL reports=$N_REPORT"
if [ "$MODE" = live ]; then
  mkdir -p "$RCPT_DIR" && cp "$OUT" "$RCPT_DIR/tidy_$TS.txt" \
    && echo "RECEIPT $RCPT_DIR/tidy_$TS.txt sha256=$(sha256sum "$RCPT_DIR/tidy_$TS.txt" | cut -c1-16)"
fi
rm -f "$OUT"
[ "$N_FAIL" -eq 0 ]
