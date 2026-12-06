#!/usr/bin/env bash
set -euo pipefail
f=$(ls -t ~/openroot/corpus/dossiers/dossier-pathway-*.md | head -1)
head -c 1200 "$f" | python3 ~/openroot/bin/fim_ctx_manager_v3.py append --agent autodossier --file "$(basename "$f")"
