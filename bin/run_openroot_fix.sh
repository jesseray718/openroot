#!/usr/bin/env bash
set -euo pipefail

BASE_HOME="${HOME:-/data/data/com.termux/files/home}"
TARGET_DIR="${BASE_HOME}/openroot"

mkdir -p "${TARGET_DIR}/.openroot/backups" "${TARGET_DIR}/bin" "${TARGET_DIR}/dist"
cd "${TARGET_DIR}"

python3 - << 'PY_FIX'
from pathlib import Path
import py_compile
import subprocess

tilde = chr(126)
slash = chr(92)
quote = chr(34)

friction = Path("bin/friction_observer_v1.py")
if friction.is_file():
    raw = friction.read_text(encoding="utf-8", errors="replace")
    fixed = raw.replace(slash + tilde, tilde)
    if fixed != raw:
        friction.write_text(fixed, encoding="utf-8")
    py_compile.compile(str(friction), doraise=True)
    print("OK compiled bin/friction_observer_v1.py")

for sh_name in ["bin/round1_envs_battery.sh", "bin/master_mesh_sync_loop.sh"]:
    sp = Path(sh_name)
    if not sp.is_file():
        continue
    sraw = sp.read_text(encoding="utf-8", errors="replace")
    chk = subprocess.run(["bash", "-n"], input=sraw, text=True, capture_output=True)
    if chk.returncode != 0:
        out_lines = []
        for ln in sraw.splitlines():
            if ln.startswith("ROOT_DIR="):
                out_lines.append(
                    "ROOT_DIR=" + quote + "$(cd " + quote + "$(dirname " + quote + "${BASH_SOURCE[0]}" + quote + ")/.." + quote + " && pwd)" + quote
                )
            else:
                out_lines.append(ln)
        candidate = chr(10).join(out_lines) + chr(10)
        if subprocess.run(["bash", "-n"], input=candidate, text=True, capture_output=True).returncode != 0:
            candidate = candidate + "Q_EOF" + chr(10)
        if subprocess.run(["bash", "-n"], input=candidate, text=True, capture_output=True).returncode == 0:
            sp.write_text(candidate, encoding="utf-8")
            print("OK fixed " + sh_name)
PY_FIX

if [ -f "hive_swarm_v2.py" ]; then
  python3 -B hive_swarm_v2.py self-test
elif [ -f "bin/hive_swarm_v2.py" ]; then
  python3 -B bin/hive_swarm_v2.py self-test
fi

./bin/release_push_v1.sh --dry-run --allow-dirty
