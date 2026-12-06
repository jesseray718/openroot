#!/usr/bin/env bash
set -Eeuo pipefail

DRY_RUN=0
ENCRYPT=0
ALLOW_DIRTY=0
PUSH_REMOTE="origin"
TAG_NAME=""
OPTIPLEX_HOST="${OPENROOT_OPTIPLEX_HOST:-jesse@100.122.169.43}"
OPTIPLEX_MODE="${OPENROOT_OFFLOAD_OPTIPLEX:-auto}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --encrypt) ENCRYPT=1; shift ;;
    --allow-dirty) ALLOW_DIRTY=1; shift ;;
    --remote) PUSH_REMOTE="$2"; shift 2 ;;
    --tag) TAG_NAME="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: bin/release_push_v1.sh [--dry-run] [--encrypt] [--allow-dirty] [--remote origin] [--tag vX.Y.Z]"
      exit 0
      ;;
    *) echo "[ERROR] Unknown option: $1" >&2; exit 1 ;;
  esac
done

SCAN_ROOTS=()
if [[ "${OPENROOT_FULL_TREE:-0}" -eq 1 ]]; then
  SCAN_ROOTS=(".")
else
  for candidate in ./bin ./lib ./src ./scripts ./a15; do
    [[ -d "$candidate" ]] && SCAN_ROOTS+=("$candidate")
  done
  for top_file in ./*.py ./*.sh; do
    [[ -f "$top_file" ]] && SCAN_ROOTS+=("$top_file")
  done
  [[ "${#SCAN_ROOTS[@]}" -eq 0 ]] && SCAN_ROOTS=(".")
fi

OPTIPLEX_READY=0
if [[ "$OPTIPLEX_MODE" == "1" ]] || [[ "$OPTIPLEX_MODE" == "auto" ]]; then
  if command -v ssh >/dev/null 2>&1 && ssh -o BatchMode=yes -o ConnectTimeout=3 "$OPTIPLEX_HOST" "true" >/dev/null 2>&1; then
    OPTIPLEX_READY=1
  fi
fi

echo "=== [PRE-GATE 1/3] Git Working Tree & Symlink Audit ==="
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if [[ "$ALLOW_DIRTY" -eq 0 ]] && [[ -n "$(git status --porcelain)" ]]; then
    echo "[FAIL] Working tree is dirty. Commit/stash changes or pass --allow-dirty." >&2
    exit 1
  fi
fi

DANGLING_RAW="$(find "${SCAN_ROOTS[@]}" \
  \( -path '*/.git*' -o -path './dist*' -o -path '*/attic*' -o -path '*/rescue_staging*' -o -path '*/inbox*' -o -path '*/friction_triage*' -o -path './(*' \) -prune \
  -o -xtype l -print 2>/dev/null || true)"

DANGLING=""
if [[ -n "$DANGLING_RAW" ]]; then
  while IFS= read -r link_path; do
    [[ -z "$link_path" ]] && continue
    if [[ -n "${OPENROOT_IGNORED_SYMLINKS:-}" ]] && [[ ":${OPENROOT_IGNORED_SYMLINKS}:" == *":${link_path}:"* ]]; then
      echo "[WARN] Ignoring configured node symlink: $link_path" >&2
      continue
    fi
    DANGLING="${DANGLING}${link_path}"$'\n'
  done <<< "$DANGLING_RAW"
fi

if [[ -n "$DANGLING" ]]; then
  echo "[FAIL] Dangling symlinks detected:" >&2
  printf '%s' "$DANGLING" >&2
  exit 1
fi
echo "[PASS] Tree & symlinks clean (roots: ${SCAN_ROOTS[*]})."

echo "=== [PRE-GATE 2/3] Python & Shell Syntax Compile Gate ==="
if [[ "$OPTIPLEX_READY" -eq 1 ]]; then
  echo "[COMPUTE] Offloading parallel compile check to OptiPlex ($OPTIPLEX_HOST)..."
  ssh -o BatchMode=yes "$OPTIPLEX_HOST" 'cd ~/openroot && python3 -W ignore::SyntaxWarning -' << 'PY'
import py_compile
import subprocess
from pathlib import Path

roots = [Path(p) for p in ["bin", "lib", "src", "scripts", "a15"] if Path(p).exists()]
skip_names = {".git", "dist", "__pycache__", "inbox", "friction_triage"}
py_files = []
sh_files = []

for r in roots:
    for f in r.rglob("*"):
        if not f.is_file():
            continue
        parts = set(f.parts)
        if skip_names & parts or any("attic" in x or "rescue_staging" in x for x in parts):
            continue
        if f.suffix == ".py":
            py_files.append(str(f))
        elif f.suffix == ".sh":
            sh_files.append(str(f))

for pf in py_files:
    py_compile.compile(pf, doraise=True)
for sf in sh_files:
    subprocess.run(["bash", "-n", sf], check=True)

print(f"[PASS] OptiPlex compile audit GREEN ({len(py_files)} .py files, {len(sh_files)} .sh files).")
PY
else
  PY_COUNT=0
  while IFS= read -r -d '' pyfile; do
    python3 -W ignore::SyntaxWarning -m py_compile "$pyfile"
    PY_COUNT=$((PY_COUNT + 1))
  done < <(find "${SCAN_ROOTS[@]}" \
    \( -path '*/.git*' -o -path './dist*' -o -path '*/__pycache__*' -o -path '*/attic*' -o -path '*/rescue_staging*' -o -path '*/inbox*' -o -path '*/friction_triage*' -o -path './(*' \) -prune \
    -o -name '*.py' -type f -print0)

  SH_COUNT=0
  while IFS= read -r -d '' shfile; do
    bash -n "$shfile"
    SH_COUNT=$((SH_COUNT + 1))
  done < <(find "${SCAN_ROOTS[@]}" \
    \( -path '*/.git*' -o -path './dist*' -o -path '*/__pycache__*' -o -path '*/attic*' -o -path '*/rescue_staging*' -o -path '*/inbox*' -o -path '*/friction_triage*' -o -path './(*' \) -prune \
    -o -name '*.sh' -type f -print0)

  echo "[PASS] Local A15 compile audit GREEN ($PY_COUNT .py files, $SH_COUNT .sh files)."
fi

echo "=== [PRE-GATE 3/3] Agape IPFS State Bundling ==="
BUNDLE_ARGS=(--source . --out-dir dist)
[[ "$ENCRYPT" -eq 1 ]] && BUNDLE_ARGS+=(--encrypt)
[[ "$DRY_RUN" -eq 1 ]] && BUNDLE_ARGS+=(--dry-run)

./bin/agape_ipfs_bundle.sh "${BUNDLE_ARGS[@]}"

if [[ "$OPTIPLEX_READY" -eq 1 ]] && command -v scp >/dev/null 2>&1; then
  LATEST_RECEIPT="$(ls -1t dist/*.receipt.json 2>/dev/null | head -n 1 || true)"
  if [[ -n "$LATEST_RECEIPT" ]]; then
    scp -q "$LATEST_RECEIPT" "$OPTIPLEX_HOST:~/openroot/dist/" 2>/dev/null || true
    echo "[SYNC] Mirrored latest receipt to OptiPlex: $LATEST_RECEIPT"
  fi
fi

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "=== [DRY-RUN COMPLETE] Skipping git tag/push. ==="
  exit 0
fi

if [[ -n "$TAG_NAME" ]]; then
  echo "=== [RELEASE] Tagging and pushing $TAG_NAME to $PUSH_REMOTE ==="
  git tag -a "$TAG_NAME" -m "OpenRoot release $TAG_NAME (Agape verified)"
  git push "$PUSH_REMOTE" HEAD --follow-tags
else
  echo "=== [RELEASE] Pushing HEAD to $PUSH_REMOTE (no --tag specified) ==="
  git push "$PUSH_REMOTE" HEAD
fi
