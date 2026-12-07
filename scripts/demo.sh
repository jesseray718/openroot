#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
echo "== pathway-cache behavior"; python3 examples/pathway-cache-behavior/demo.py
echo "== tracked hash chains"; python3 scripts/check_tracked_chains.py
echo "== newton chain validation"; python3 scripts/validate_newton_chain.py
echo "== thermal ledger rows: $(wc -l < ledger/popw_thermal.jsonl)"
