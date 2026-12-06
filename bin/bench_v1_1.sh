#!/usr/bin/env bash
set -eu
# v1.1: auto-discover pod with sha verification; fallback to env override
CAND=$(find "$HOME/openroot" -maxdepth 4 -name "*.pod.sqlite3" 2>/dev/null | sort | head -5)
echo "--- candidate pods ---"
echo "$CAND"
echo "--- shas ---"
find "$HOME/openroot" -maxdepth 4 -name "*.pod.sqlite3" -exec sha256sum {} \; 2>/dev/null
echo "--- pipeline ---"
find "$HOME/openroot" -maxdepth 3 -name "query_pipeline.py" 2>/dev/null
POD="${POD:-$(find "$HOME/openroot" -maxdepth 4 -name "cheatsheets-20261128*.pod.sqlite3" 2>/dev/null | head -1)}"
if [ -n "$POD" ] && [ -f "$POD" ]; then
  ACT=$(sha256sum "$POD" | cut -c1-16)
  echo "pod=$POD"
  echo "sha_prefix=$ACT (whitepaper pins b998114370bb90c8)"
else
  echo "POD STILL NOT FOUND — paste finder output back to Lumo"
fi
