#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# find_autocommitters_v1.sh - READ-ONLY discovery of what creates "[auto]" commits and who else runs `git add -A`.
# Usage: bash find_autocommitters_v1.sh [repo_dir]     (default: $HOME/github/openroot)
# Prints to stdout only. Writes nothing, kills nothing, edits nothing. Run it on the OptiPlex and on the phone.
set -uo pipefail
REPO="${1:-${REPO:-$HOME/github/openroot}}"
SCAN="${SCAN:-$HOME/openroot $HOME/github/openroot $HOME/.local/bin $HOME/bin $HOME/src}"
cd "$REPO" 2>/dev/null || { echo "FATAL: no repo at $REPO"; exit 2; }
echo "REPO=$(pwd) HEAD=$(git rev-parse --short HEAD 2>/dev/null)"

echo; echo "== 1. commits whose message contains [auto]"
n=$(git log --all --grep='\[auto\]' --format=%h | wc -l)
echo "count=$n"
git log --all --grep='\[auto\]' --format='%h %ad %an %s' --date=iso | sed -n '1,3p'
echo "..."
git log --all --grep='\[auto\]' --format='%h %ad %an %s' --date=iso | tail -3
echo "-- weekday+hour histogram (commit time zone):"
git log --all --grep='\[auto\]' --format='%ad' --date=format:'%a %H:00' | sort | uniq -c | sort -rn | head -5

echo; echo "== 2. commits that ADDED a gitlink (mode 160000), with the path"
git log --all --raw --diff-filter=A --format='C %h %ad %s' --date=short 2>/dev/null \
  | awk '/^C /{c=$0} /^:000000 160000/{print c "  => " $NF}' | head -20

echo; echo "== 3a. files containing the literal [auto] commit tag"
for d in $SCAN; do
  [ -d "$d" ] && grep -rIlF --include='*.sh' --include='*.py' --exclude-dir=.git --exclude-dir=node_modules --exclude-dir=attic --exclude-dir=archive -e '[auto]' "$d" 2>/dev/null
done | sort -u | head -20
echo "== 3b. files that blindly stage everything (git add -A / --all / . / commit -a)"
for d in $SCAN; do
  [ -d "$d" ] && grep -rIlE --include='*.sh' --include='*.py' --exclude-dir=.git --exclude-dir=node_modules --exclude-dir=attic --exclude-dir=archive \
      -e 'git add (-A|--all|\.)( |$|")' -e 'git commit (-a|-am)' -e '.add.,[[:space:]]*.(-A|--all|\.).' -e '.commit.,[[:space:]]*.-a' "$d" 2>/dev/null
done | sort -u | head -40

echo; echo "== 4. schedulers and running loops"
crontab -l 2>/dev/null | grep -v '^#' | grep . || echo "(no user crontab entries)"
ls /etc/cron.d 2>/dev/null | head
systemctl --user list-timers --all --no-pager 2>/dev/null | head -8
systemctl list-timers --all --no-pager 2>/dev/null | grep -iE 'openroot|cycle|loop|weaver|sync' | head
tmux ls 2>/dev/null || echo "(no tmux sessions)"
pgrep -af 'cycle|weaver|sync_loop|autoupdate|_loop' 2>/dev/null | grep -v pgrep | head

echo; echo "== 5. nested repos inside this working tree, and gitlinks in HEAD"
find "$PWD" -maxdepth 5 -name .git -not -path "$PWD/.git" -not -path "$PWD/.git/*" 2>/dev/null | head -10
git ls-files -s | awk -F'\t' '$1 ~ /^160000/ {print "gitlink: " $2}'
echo; echo "DISCOVERY_DONE (read-only)"
