#!/usr/bin/env bash
set -euo pipefail

OPENROOT="${HOME}/openroot"
BIN_DIR="${OPENROOT}/bin"
PODS_DIR="${OPENROOT}/pods"
VENV_DIR="${OPENROOT}/.venv-toolbelt"
OUT_JSON="/tmp/optiplex_pulse.json"

mkdir -p "${BIN_DIR}" "${PODS_DIR}"

# 1. Hygiene check for stray literal redirect/test artifacts in ~/openroot
stray_count=$(find "${OPENROOT}" -maxdepth 3 -type f \( -name 'EOF' -o -name '[' \) 2>/dev/null | wc -l | tr -d ' ')

# 2. Check toolbelt venv & pods without heavy scans
venv_ok=false
[[ -x "${VENV_DIR}/bin/python" ]] && venv_ok=true

pod_count=$(find "${PODS_DIR}" -maxdepth 2 -type f -name '*.sqlite3' 2>/dev/null | wc -l | tr -d ' ')
manifest_ok=false
[[ -s "${PODS_DIR}/flood_roots.manifest" ]] && manifest_ok=true

# 3. Optional pathway chain check if present
pathway_status="missing"
if [[ -f "${BIN_DIR}/verify_pathway_chain.py" && "${venv_ok}" == true ]]; then
  if "${VENV_DIR}/bin/python" "${BIN_DIR}/verify_pathway_chain.py" >/dev/null 2>&1; then
    pathway_status="ok"
  else
    pathway_status="warn"
  fi
fi

# 4. Compact telemetry snapshot for A15
load_1m=$(awk '{print $1}' /proc/loadavg)
mem_avail_mb=$(awk '/MemAvailable:/ {printf "%.0f", $2/1024}' /proc/meminfo)
disk_avail=$(df -h "${OPENROOT}" | awk 'NR==2 {print $4}')
ts_utc=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

cat > "${OUT_JSON}" <<JSON
{
  "host": "optiplex3060",
  "ts_utc": "${ts_utc}",
  "load_1m": "${load_1m}",
  "mem_avail_mb": ${mem_avail_mb},
  "disk_avail_openroot": "${disk_avail}",
  "venv_toolbelt": ${venv_ok},
  "pod_sqlite_count": ${pod_count},
  "manifest_present": ${manifest_ok},
  "pathway_chain": "${pathway_status}",
  "stray_eof_bracket_files": ${stray_count}
}
JSON

cat "${OUT_JSON}"
