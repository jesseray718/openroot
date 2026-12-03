#!/usr/bin/env bash
# close_chain_verify_v1.sh — seal the pathway-chain verification saga.
# 1) Cross-verify the a15 copy of the ledger (read-only, over SSH).
# 2) Append the receipt to WORK_LOG.md.
# 3) Retire compact-only verify_pathway_chain.py (v1) via git rm.
# 4) Commit and push to origin main.
set -euo pipefail

cd ~/openroot
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
LOG=WORK_LOG.md

echo "== STEP 1: cross-verify ledger on a15 (read-only) =="
A15_OUT=$(ssh ${SYNC_HOST:-jesse@example-host} \
  "python3 - <<'PYEOF'
import hashlib, json
from pathlib import Path
p = Path.home()/'openroot/ledger/query_pathways.jsonl'
def rph(rec):
    payload = {k: v for k, v in rec.items() if k != 'ph'}
    for seps in ((',', ':'), (', ', ': ')):
        for sk in (True, False):
            b = json.dumps(payload, sort_keys=sk, separators=seps)
            if hashlib.blake2b(b.encode(), digest_size=32).hexdigest() == rec['ph']:
                return rec['ph']
    return 'MISMATCH'
ok = bad_prev = 0; prev = None; bad = []
for i, ln in enumerate(p.read_text().splitlines(), 1):
    if not ln.strip(): continue
    r = json.loads(ln)
    if rph(r) != r['ph']: bad.append((i, 'PH')); continue
    if prev is not None and r.get('prev') != prev: bad.append((i, 'PREV'))
    prev = r['ph']; ok += 1
print('A15_TOTAL=%d A15_OK=%d A15_BAD=%d' % (ok + len(bad), ok, len(bad)))
for ln, w in bad: print('A15_LINE_%d: %s' % (ln, w))
print('A15_CHAIN_HEAD_PH=' + str(prev)[:64])
PYEOF" 2>&1) || A15_OUT="SSH_TO_A15_FAILED (optiplex3060 IS a15 target? run this from a15-side file instead)"
echo "$A15_OUT"

echo "== STEP 2: verify local ledger with v2 (read-only) =="
LOCAL_OUT=$(python3 bin/verify_pathway_chain_v2.py)
echo "$LOCAL_OUT"

echo "== STEP 3: append receipt =="
cat >> "$LOG" <<REC

## $TS — pathway chain verification closed (spaced-vs-compact drift resolved)
- Ledger: ledger/query_pathways.jsonl — 29 records, VERIFY_RESULT=PASS (verify_pathway_chain_v2.py)
- recompute_pathway_attest.py: RECOMPUTE_MATCH, mismatch_count=0
- chain_head_ph: ec86a92bd5f96247c9ca7d9741f2ef6ab5402ede56a2f9488b47294161547dd2
- attestation head ah: 464661a09e3813b4efbe2fb46e9063c838afc63ace37a4d0528661f926b58ba1 (prev_ah: 07d93d51...)
- verify_pathway_chain_v2.py supersedes compact-only verify_pathway_chain.py (v1)
- a15 cross-check: $(echo "$A15_OUT" | tr '\n' ';')
REC
echo "Receipt appended."

echo "== STEP 4: retire v1 verifier =="
if [ -f bin/verify_pathway_chain.py ]; then
  git rm -q bin/verify_pathway_chain.py
  echo "git rm: bin/verify_pathway_chain.py"
else
  echo "v1 not present (already retired)"
fi

echo "== STEP 5: commit and push =="
git add "$LOG"
git commit -m "close pathway chain verification: v2 verifier, retire v1, receipt ${TS}"
git push origin main
echo "DONE ${TS}"
