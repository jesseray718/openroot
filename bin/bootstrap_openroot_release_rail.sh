#!/usr/bin/env bash
set -Eeuo pipefail

# Idempotent setup for OpenRoot release rail with A15 + OptiPlex 3060 compute synergy
REPO_ROOT="${1:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
cd "$REPO_ROOT"

mkdir -p bin dist .openroot/manifests

# 0. Repair known subprocess.run([...], cwd=...) list-arg bug in active Python files
python3 - << 'PY'
import ast
from pathlib import Path
import py_compile

roots = [Path("bin"), Path("a15"), Path("scripts"), Path("lib"), Path("src")]
fixed_files = []

for root in roots:
    if not root.exists():
        continue
    for py_path in root.rglob("*.py"):
        parts = set(py_path.parts)
        if {".git", "dist", "__pycache__"} & parts or any("attic" in p or "rescue_staging" in p for p in parts):
            continue
        src = py_path.read_text(encoding="utf-8", errors="replace")
        try:
            ast.parse(src, filename=str(py_path))
            continue
        except SyntaxError:
            pass

        lines = src.splitlines(keepends=True)
        changed = False
        for i, line in enumerate(lines):
            if "subprocess.run(" in line and "cwd=" in line:
                # Fix common pattern: ["...", cwd=VAR] -> ["..."], cwd=VAR
                idx_cwd = line.find("cwd=")
                bracket_after = line.find("]", idx_cwd)
                if idx_cwd != -1 and bracket_after != -1:
                    cwd_expr = line[idx_cwd:bracket_after].strip().rstrip(",")
                    before_cwd = line[:idx_cwd].rstrip()
                    if before_cwd.endswith(","):
                        before_cwd = before_cwd[:-1].rstrip()
                    after_bracket = line[bracket_after + 1:]
                    lines[i] = f"{before_cwd}]{after_bracket}".replace(")", f", {cwd_expr})", 1) if after_bracket.lstrip().startswith(")") else f"{before_cwd}]{after_bracket}"
                    changed = True
        if changed:
            bak = py_path.with_name(py_path.name + ".bak-subprocess")
            if not bak.exists():
                bak.write_text(src, encoding="utf-8")
            patched = "".join(lines)
            py_path.write_text(patched, encoding="utf-8")
            try:
                py_compile.compile(str(py_path), doraise=True)
                fixed_files.append(str(py_path))
            except py_compile.PyCompileError:
                # Restore backup if heuristic didn't match cleanly
                py_path.write_text(src, encoding="utf-8")

if fixed_files:
    print("[FIX] Repaired subprocess cwd placement in:", ", ".join(fixed_files))
PY

# Resolve known paths for synergy.db and newton_chain.jsonl on Termux / A15
SYNERGY_DB_PATH="${OPENROOT_SYNERGY_DB:-}"
if [[ -z "$SYNERGY_DB_PATH" ]]; then
  for candidate in \
    "$HOME/pods/inbox/openroot_synergy/synergy.db" \
    "$HOME/openroot_synergy/synergy.db" \
    "$REPO_ROOT/openroot_synergy/synergy.db"
  do
    if [[ -e "$candidate" ]]; then
      SYNERGY_DB_PATH="$candidate"
      break
    fi
  done
  if [[ -z "$SYNERGY_DB_PATH" ]]; then
    SYNERGY_DB_PATH="$(find "$HOME" -maxdepth 4 -name "synergy.db" 2>/dev/null | head -n 1 || true)"
  fi
fi

NEWTON_LEDGER_PATH="${OPENROOT_NEWTON_LEDGER:-}"
if [[ -z "$NEWTON_LEDGER_PATH" ]]; then
  for candidate in \
    "$REPO_ROOT/ledger/newton_chain.jsonl" \
    "$REPO_ROOT/a15/ledger/newton_chain.jsonl" \
    "$HOME/openroot_synergy/ledger/newton_chain.jsonl"
  do
    if [[ -e "$candidate" ]]; then
      NEWTON_LEDGER_PATH="$candidate"
      break
    fi
  done
  if [[ -z "$NEWTON_LEDGER_PATH" ]]; then
    NEWTON_LEDGER_PATH="$(find "$HOME" -maxdepth 4 -name "newton_chain.jsonl" 2>/dev/null | head -n 1 || true)"
  fi
fi

# Heal or reconcile ./universal_lattice_fts5.db symlink if present
if [[ -L "$REPO_ROOT/universal_lattice_fts5.db" && ! -e "$REPO_ROOT/universal_lattice_fts5.db" ]]; then
  TARGET_DB="$(find "$HOME" -maxdepth 5 -name "universal_lattice_fts5.db" -not -type l 2>/dev/null | head -n 1 || true)"
  if [[ -n "$TARGET_DB" ]]; then
    echo "[SYMLINK] Relinking ./universal_lattice_fts5.db -> $TARGET_DB"
    ln -sfn "$TARGET_DB" "$REPO_ROOT/universal_lattice_fts5.db"
  else
    echo "[SYMLINK] Target for ./universal_lattice_fts5.db not found on device; marking as node-ignored symlink."
    export OPENROOT_IGNORED_SYMLINKS="${OPENROOT_IGNORED_SYMLINKS:-./universal_lattice_fts5.db}"
  fi
fi

# 1. Create bin/agape_ipfs_bundle.sh
cat << 'INNER_EOF' > bin/agape_ipfs_bundle.sh
#!/usr/bin/env bash
set -Eeuo pipefail

usage() {
  cat << 'USAGE'
Usage: bin/agape_ipfs_bundle.sh [--source DIR] [--out-dir DIR] [--encrypt] [--dry-run]
  --source DIR    Directory to bundle (default: current git root or .)
  --out-dir DIR   Output directory for archive & manifest (default: dist)
  --encrypt       Symmetric GPG encrypt (AES256) prior to IPFS CID pinning
  --dry-run       Build manifest and archive locally without pinning to IPFS
USAGE
}

SOURCE_DIR="."
OUT_DIR="dist"
ENCRYPT=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --source) SOURCE_DIR="$2"; shift 2 ;;
    --out-dir) OUT_DIR="$2"; shift 2 ;;
    --encrypt) ENCRYPT=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "[ERROR] Unknown flag: $1" >&2; usage; exit 1 ;;
  esac
done

mkdir -p "$OUT_DIR"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
GIT_REV="$(git -C "$SOURCE_DIR" rev-parse --short HEAD 2>/dev/null || echo 'nogit')"
BUNDLE_BASE="agape_state_${STAMP}_${GIT_REV}"
MANIFEST_PATH="${OUT_DIR}/${BUNDLE_BASE}.sha256"
ARCHIVE_PATH="${OUT_DIR}/${BUNDLE_BASE}.tar.gz"

echo "[BUNDLE] Generating deterministic SHA-256 manifest..."
(
  cd "$SOURCE_DIR"
  find . -maxdepth 4 \
    \( -path '*/.git*' -o -path './dist*' -o -path './__pycache__*' -o -path '*/attic*' -o -path '*/rescue_staging*' -o -path './(*' \) -prune \
    -o -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum
) > "$MANIFEST_PATH"

echo "[BUNDLE] Packing deterministic tarball: $ARCHIVE_PATH"
tar --sort=name \
    --mtime='UTC 1970-01-01' \
    --owner=0 --group=0 --numeric-owner \
    --exclude='.git' \
    --exclude='dist' \
    --exclude='__pycache__' \
    --exclude='*attic*' \
    --exclude='*rescue_staging*' \
    --exclude='(*' \
    -czf "$ARCHIVE_PATH" -C "$SOURCE_DIR" .

TARGET_ARTIFACT="$ARCHIVE_PATH"

if [[ "$ENCRYPT" -eq 1 ]]; then
  command -v gpg >/dev/null 2>&1 || { echo "[ERROR] --encrypt requested but gpg is not installed." >&2; exit 1; }
  ENC_PATH="${ARCHIVE_PATH}.gpg"
  echo "[BUNDLE] Encrypting payload with AES256 (symmetric)..."
  if [[ -n "${AGAPE_BUNDLE_PASSPHRASE:-}" ]]; then
    gpg --batch --yes --passphrase "$AGAPE_BUNDLE_PASSPHRASE" \
        --symmetric --cipher-algo AES256 -o "$ENC_PATH" "$ARCHIVE_PATH"
  else
    gpg --yes --symmetric --cipher-algo AES256 -o "$ENC_PATH" "$ARCHIVE_PATH"
  fi
  rm -f "$ARCHIVE_PATH"
  TARGET_ARTIFACT="$ENC_PATH"
fi

ARTIFACT_SHA256="$(sha256sum "$TARGET_ARTIFACT" | awk '{print $1}')"
MANIFEST_SHA256="$(sha256sum "$MANIFEST_PATH" | awk '{print $1}')"
echo "[BUNDLE] Artifact ready: $TARGET_ARTIFACT (sha256: $ARTIFACT_SHA256)"

SYNERGY_DB_RESOLVED="${OPENROOT_SYNERGY_DB:-}"
if [[ -z "$SYNERGY_DB_RESOLVED" ]]; then
  SYNERGY_DB_RESOLVED="$(find "$HOME" -maxdepth 4 -name "synergy.db" 2>/dev/null | head -n 1 || true)"
fi
SYNERGY_SHA256="MISSING"
SYNERGY_CAPTURES=0
if [[ -n "$SYNERGY_DB_RESOLVED" && -f "$SYNERGY_DB_RESOLVED" ]]; then
  SYNERGY_SHA256="$(sha256sum "$SYNERGY_DB_RESOLVED" | awk '{print $1}')"
  if command -v sqlite3 >/dev/null 2>&1; then
    SYNERGY_CAPTURES="$(sqlite3 "$SYNERGY_DB_RESOLVED" "SELECT COUNT(*) FROM captures;" 2>/dev/null || echo 0)"
  fi
fi

NEWTON_LEDGER_RESOLVED="${OPENROOT_NEWTON_LEDGER:-}"
if [[ -z "$NEWTON_LEDGER_RESOLVED" ]]; then
  for cand in \
    "$SOURCE_DIR/ledger/newton_chain.jsonl" \
    "$SOURCE_DIR/a15/ledger/newton_chain.jsonl" \
    "$HOME/openroot_synergy/ledger/newton_chain.jsonl"
  do
    if [[ -f "$cand" ]]; then
      NEWTON_LEDGER_RESOLVED="$cand"
      break
    fi
  done
fi
NEWTON_HEAD_HASH="NONE"
if [[ -n "$NEWTON_LEDGER_RESOLVED" && -f "$NEWTON_LEDGER_RESOLVED" ]]; then
  LAST_LINE="$(tail -n 1 "$NEWTON_LEDGER_RESOLVED" 2>/dev/null || true)"
  if command -v jq >/dev/null 2>&1 && [[ -n "$LAST_LINE" ]]; then
    NEWTON_HEAD_HASH="$(printf '%s\n' "$LAST_LINE" | jq -r '.block_hash // .hash // "UNPARSED"' 2>/dev/null || echo "UNPARSED")"
  elif [[ -n "$LAST_LINE" ]]; then
    NEWTON_HEAD_HASH="$(printf '%s' "$LAST_LINE" | sha256sum | awk '{print $1}')"
  fi
fi

CID="DRY_RUN_NO_CID"
if [[ "$DRY_RUN" -eq 0 ]]; then
  if command -v ipfs >/dev/null 2>&1; then
    echo "[IPFS] Pinning $TARGET_ARTIFACT..."
    CID="$(ipfs add -Q --pin=true "$TARGET_ARTIFACT")"
    echo "[IPFS] Pinned CID: $CID"
  else
    echo "[WARN] ipfs binary not found; skipping pin." >&2
    CID="IPFS_CLI_MISSING"
  fi
else
  echo "[DRY-RUN] Skipping ipfs add."
fi

cat << JSON > "${OUT_DIR}/${BUNDLE_BASE}.receipt.json"
{
  "bundle": "${BUNDLE_BASE}",
  "git_rev": "${GIT_REV}",
  "encrypted": ${ENCRYPT},
  "dry_run": ${DRY_RUN},
  "artifact": "${TARGET_ARTIFACT}",
  "sha256": "${ARTIFACT_SHA256}",
  "manifest_sha256": "${MANIFEST_SHA256}",
  "synergy_db": "${SYNERGY_DB_RESOLVED:-MISSING}",
  "synergy_db_sha256": "${SYNERGY_SHA256}",
  "synergy_captures_count": ${SYNERGY_CAPTURES},
  "newton_ledger": "${NEWTON_LEDGER_RESOLVED:-MISSING}",
  "newton_chain_head": "${NEWTON_HEAD_HASH}",
  "ipfs_cid": "${CID}",
  "timestamp_utc": "${STAMP}"
}
JSON

echo "[BUNDLE] Receipt written to ${OUT_DIR}/${BUNDLE_BASE}.receipt.json"
INNER_EOF

# 2. Create bin/release_push_v1.sh with OptiPlex 3060 compute offload + A15 fallback
cat << 'INNER_EOF' > bin/release_push_v1.sh
#!/usr/bin/env bash
set -Eeuo pipefail

DRY_RUN=0
ENCRYPT=0
ALLOW_DIRTY=0
PUSH_REMOTE="origin"
TAG_NAME=""
OPTIPLEX_HOST="${OPENROOT_OPTIPLEX_HOST:-jesse@100.122.169.43}"
OPTIPLEX_MODE="${OPENROOT_OFFLOAD_OPTIPLEX:-auto}" # auto | 1 | 0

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
  \( -path '*/.git*' -o -path './dist*' -o -path '*/attic*' -o -path '*/rescue_staging*' -o -path './(*' \) -prune \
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
  ssh -o BatchMode=yes "$OPTIPLEX_HOST" 'cd ~/openroot && python3 - << "PY"
import py_compile, subprocess
from pathlib import Path

roots = [Path(p) for p in ["bin", "lib", "src", "scripts", "a15"] if Path(p).exists()]
py_files = []
sh_files = []
for r in roots:
    for f in r.rglob("*"):
        if not f.is_file():
            continue
        parts = set(f.parts)
        if {".git", "dist", "__pycache__"} & parts or any("attic" in x or "rescue_staging" in x for x in parts):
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
PY'
else
  PY_COUNT=0
  while IFS= read -r -d '' pyfile; do
    python3 -m py_compile "$pyfile"
    PY_COUNT=$((PY_COUNT + 1))
  done < <(find "${SCAN_ROOTS[@]}" \
    \( -path '*/.git*' -o -path './dist*' -o -path '*/__pycache__*' -o -path '*/attic*' -o -path '*/rescue_staging*' -o -path './(*' \) -prune \
    -o -name '*.py' -type f -print0)

  SH_COUNT=0
  while IFS= read -r -d '' shfile; do
    bash -n "$shfile"
    SH_COUNT=$((SH_COUNT + 1))
  done < <(find "${SCAN_ROOTS[@]}" \
    \( -path '*/.git*' -o -path './dist*' -o -path '*/__pycache__*' -o -path '*/attic*' -o -path '*/rescue_staging*' -o -path './(*' \) -prune \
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
INNER_EOF

chmod +x bin/agape_ipfs_bundle.sh bin/release_push_v1.sh

echo "[SETUP] Installed A15 + OptiPlex synergistic release rail"
echo "[TEST] Running --dry-run --allow-dirty verification pass..."
./bin/release_push_v1.sh --dry-run --allow-dirty
