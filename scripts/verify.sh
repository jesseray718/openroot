#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
fail=0
echo "python: $(python3 --version 2>&1)"
python3 - <<'PY' || fail=1
import ast, subprocess, sys
bad = 0
for f in subprocess.check_output(["git","ls-files","*.py"], text=True).split():
    try:
        ast.parse(open(f, encoding="utf-8").read(), f)
    except SyntaxError as e:
        bad += 1; print(f"PARSE FAIL {f}:{e.lineno}: {e.msg}")
print("parse check:", "ok" if not bad else f"{bad} failing")
sys.exit(1 if bad else 0)
PY
dirs=$(git ls-files | grep -E '(^|/)test[^/]*\.py$' | xargs -r -n1 dirname | sort -u)
[ -n "$dirs" ] || { echo "no test files found"; fail=1; }
for d in $dirs; do
  out=$(PYTHONPATH=. python3 -m unittest discover -s "$d" 2>&1)
  echo "[$d] $(echo "$out" | tail -n 3 | tr '\n' ' ')"
  echo "$out" | grep -qE '^OK' || fail=1
done
[ "$fail" = 0 ] && echo "VERIFY: PASS" || echo "VERIFY: FAIL"
exit $fail
