#!/usr/bin/env bash
# OpenRoot QR bootstrap verifier v2: EXACT port of verify_sessions_v1.py
# blake2b-256 over canonical JSON (sort_keys, compact, ensure_ascii=False)
# body excludes record_digest AND head; head = blake2b(prev_head + record_digest)
set -euo pipefail
F=${1:-sessions.jsonl}
python3 - "$F" <<'PY'
import sys, json, hashlib
prev, n, bad = 'GENESIS', 0, []
for i, line in enumerate(open(sys.argv[1]), 1):
    if not line.strip(): continue
    r = json.loads(line); n += 1
    body = {k: v for k, v in r.items() if k not in ('record_digest', 'head')}
    rd = hashlib.blake2b(json.dumps(body, sort_keys=True, separators=(',', ':'),
                        ensure_ascii=False).encode(), digest_size=32).hexdigest()
    hd = hashlib.blake2b((prev + rd).encode(), digest_size=32).hexdigest()
    if r.get('prev_head') != prev: bad.append(i)
    if r.get('record_digest') != rd: bad.append(i)
    if r.get('head') != hd: bad.append(i)
    prev = r['head']
print(('BROKEN at ' + ','.join(map(str, sorted(set(bad))))) if bad
      else 'INTACT rows=%d head=%s' % (n, prev[:16]))
sys.exit(1 if bad else 0)
PY
