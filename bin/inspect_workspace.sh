#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

usage() {
  cat <<'USAGE_EOF'
Usage:
  inspect_workspace.sh scan <target_dir> [--out-jsonl <path>] [--max-depth <n>]
  inspect_workspace.sh verify-chain <jsonl_path> [--genesis-dir <dir>]
  inspect_workspace.sh grep-code <target_dir> <regex_pattern>

Read-only diagnostic and integrity-chaining helper for local files and scripts.
Does not modify or delete target files.
USAGE_EOF
}

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "Required command not found: $1"
}

cmd_scan() {
  local target_dir="${1:-}"
  shift || true
  local out_jsonl=""
  local max_depth=""

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --out-jsonl)
        out_jsonl="${2:-}"
        [[ -n "$out_jsonl" ]] || die "--out-jsonl requires a file path"
        shift 2
        ;;
      --max-depth)
        max_depth="${2:-}"
        [[ "$max_depth" =~ ^[0-9]+$ ]] || die "--max-depth must be a non-negative integer"
        shift 2
        ;;
      *)
        die "Unknown option for scan: $1"
        ;;
    esac
  done

  [[ -n "$target_dir" ]] || die "scan requires <target_dir>"
  [[ -d "$target_dir" ]] || die "Target directory does not exist: $target_dir"
  require_cmd python3

  if [[ -n "$out_jsonl" ]]; then
    mkdir -p "$(dirname "$out_jsonl")"
  fi

  local script_dir scanner summary file_count byte_count head_chain
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  scanner="${script_dir}/scan_chain.py"
  [[ -f "$scanner" ]] || die "Missing scanner helper: $scanner"

  summary="$(python3 "$scanner" "$target_dir" "$out_jsonl" "$max_depth")"
  IFS=$'\t' read -r file_count byte_count head_chain <<< "$summary"

  if [[ -n "$out_jsonl" ]]; then
    printf 'Scanned %s files (%s bytes) -> %s\nhead_chain=%s\n' \
      "$file_count" "$byte_count" "$out_jsonl" "$head_chain" >&2
  else
    printf 'Scanned %s files (%s bytes); head_chain=%s\n' \
      "$file_count" "$byte_count" "$head_chain" >&2
  fi
}
cmd_verify_chain() {
  local jsonl_path="${1:-}"
  shift || true
  local genesis_dir=""

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --genesis-dir)
        genesis_dir="${2:-}"
        [[ -n "$genesis_dir" ]] || die "--genesis-dir requires a directory path"
        shift 2
        ;;
      *)
        die "Unknown option for verify-chain: $1"
        ;;
    esac
  done

  [[ -n "$jsonl_path" ]] || die "verify-chain requires <jsonl_path>"
  [[ -f "$jsonl_path" ]] || die "JSONL file does not exist: $jsonl_path"
  require_cmd python3

  python3 - "$jsonl_path" "$genesis_dir" <<'PYEOF'
import hashlib
import json
import os
import sys

path = sys.argv[1]
genesis_dir = sys.argv[2] or os.path.dirname(os.path.abspath(path))
expected_prev = hashlib.sha256(f"GENESIS:{genesis_dir}".encode("utf-8")).hexdigest()
count = 0
required = {"seq", "path", "ext", "bytes", "lines", "mtime", "sha256", "prev_chain", "chain_hash"}

with open(path, "r", encoding="utf-8") as fh:
    for line_no, raw in enumerate(fh, start=1):
        line = raw.strip()
        if not line:
            continue
        row = json.loads(line)
        missing = required - set(row.keys())
        if missing:
            print(f"FAIL line {line_no}: missing keys {sorted(missing)}", file=sys.stderr)
            sys.exit(2)

        if row["seq"] != count:
            print(f"FAIL line {line_no}: seq mismatch (got {row['seq']}, expected {count})", file=sys.stderr)
            sys.exit(2)

        if row["prev_chain"] != expected_prev:
            print(
                f"FAIL line {line_no}: prev_chain mismatch (got {row['prev_chain']}, expected {expected_prev})",
                file=sys.stderr,
            )
            sys.exit(2)

        payload_obj = {
            "seq": row["seq"],
            "path": row["path"],
            "ext": row["ext"],
            "bytes": row["bytes"],
            "lines": row["lines"],
            "mtime": row["mtime"],
            "sha256": row["sha256"],
            "prev_chain": row["prev_chain"],
        }
        payload = json.dumps(payload_obj, separators=(",", ":"), ensure_ascii=False)
        computed = hashlib.sha256(f"{row['prev_chain']}|{payload}".encode("utf-8")).hexdigest()
        if computed != row["chain_hash"]:
            print(
                f"FAIL line {line_no}: chain_hash mismatch (got {row['chain_hash']}, expected {computed})",
                file=sys.stderr,
            )
            sys.exit(2)

        expected_prev = row["chain_hash"]
        count += 1

print(f"OK verified {count} records; genesis_dir={genesis_dir}; head_chain={expected_prev}")
PYEOF
}

cmd_grep_code() {
  local target_dir="${1:-}"
  local pattern="${2:-}"
  [[ -n "$target_dir" ]] || die "grep-code requires <target_dir>"
  [[ -n "$pattern" ]] || die "grep-code requires <regex_pattern>"
  [[ -d "$target_dir" ]] || die "Target directory does not exist: $target_dir"
  require_cmd grep

  set +e
  grep -rnE \
    --exclude-dir='.git' \
    --exclude-dir='__pycache__' \
    --exclude-dir='.venv' \
    --exclude-dir='venv' \
    --exclude-dir='node_modules' \
    -- "$pattern" "$target_dir"
  local rc=$?
  set -e

  if [[ "$rc" -ne 0 && "$rc" -ne 1 ]]; then
    die "grep failed with exit code $rc"
  fi
}

main() {
  local subcmd="${1:-}"
  case "$subcmd" in
    scan)
      shift
      cmd_scan "$@"
      ;;
    verify-chain)
      shift
      cmd_verify_chain "$@"
      ;;
    grep-code)
      shift
      cmd_grep_code "$@"
      ;;
    ""|"-h"|"--help")
      usage
      ;;
    *)
      die "Unknown subcommand: $subcmd"
      ;;
  esac
}

main "$@"
