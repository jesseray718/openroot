#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
fail=0
echo "python: $(python3 --version 2>&1)"
bad=""
for f in $(git ls-files '*.py'); do
  python3 -c 'import ast,sys; ast.parse(open(sys.argv[1],encoding="utf-8").read())' "$f" 2>/dev/null || bad="$bad $f"
done
if [ -n "$bad" ]; then echo "PARSE FAIL:$bad"; fail=1; else echo "parse check: ok"; fi
if python3 -m unittest discover -q 2>&1 | tail -n 4; then :; fi
python3 -m unittest discover -q >/dev/null 2>&1 && echo "unittest: ok" || { echo "unittest: FAIL"; fail=1; }
[ "$fail" = 0 ] && echo "VERIFY: PASS" || echo "VERIFY: FAIL"
exit $fail
