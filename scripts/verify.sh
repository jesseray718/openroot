#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
fail=0
echo "python: $(python3 --version 2>&1)"
python3 -c 'import yaml' 2>/dev/null || echo "note: pip install pyyaml (needed by chain validator)"
python3 - <<'PY' || fail=1
import ast, subprocess, sys
bad = 0
for f in subprocess.check_output(["git","ls-files","*.py"], text=True).split():
    try: ast.parse(open(f, encoding="utf-8").read(), f)
    except SyntaxError as e:
        bad += 1; print(f"PARSE FAIL {f}:{e.lineno}: {e.msg}")
print("parse check:", "ok" if not bad else f"{bad} failing")
sys.exit(1 if bad else 0)
PY
cmds=$(grep -rhoE 'run:[[:space:]]*python3? (-m (unittest|pytest)|scripts/[A-Za-z0-9_./-]+\.py)[^#]*' .github/workflows | sed -E 's/^run:[[:space:]]*//' | sort -u)
[ -n "$cmds" ] || { echo "no CI test commands found"; fail=1; }
while IFS= read -r c; do
  [ -z "$c" ] && continue
  echo "+ $c"
  if PYTHONPATH=. bash -c "$c" >${TMPDIR:-/tmp}/verify_cmd.log 2>&1; then echo "  ok"; else echo "  FAIL"; tail -n 5 ${TMPDIR:-/tmp}/verify_cmd.log; fail=1; fi
done <<< "$cmds"
[ "$fail" = 0 ] && echo "VERIFY: PASS" || echo "VERIFY: FAIL"
exit $fail
