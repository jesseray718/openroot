#!/usr/bin/env bash
set -euo pipefail
# SPDX-License-Identifier: GPL-3.0
# Invoke stack_gate.sh with the arg it requires.
set -eu
cd "$(dirname "$0")/.."
RC=0
COUNT=0
for f in bin/*.sh bin/*.py; do
  [ -e "$f" ] || continue
  COUNT=$((COUNT+1))
  if bash bin/stack_gate.sh "$f"; then
    echo "[SWEEP-PASS] $f"
  else
    echo "[SWEEP-FAIL] $f"
    RC=1
  fi
done
echo "[SWEEP] gated ${COUNT} scripts, rc=${RC}"
exit $RC
