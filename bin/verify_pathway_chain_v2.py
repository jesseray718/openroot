#!/usr/bin/env python3
"""Tolerant pathway chain verifier v2.
- Recomputes 'ph' accepting BOTH compact and spaced JSON forms.
- Reports exact line numbers where recorded_prev != expected_prev,
  so the sync-merge ordering damage is visible at a glance.
"""
import hashlib, json, sys
from pathlib import Path

LEDGER = Path(sys.argv[1] if len(sys.argv) > 1 else
              Path.home() / "openroot/ledger/query_pathways.jsonl")

def recompute_ph(rec):
    payload = {k: v for k, v in rec.items() if k != "ph"}
    for seps in ((",", ":"), (", ", ": ")):        # compact, then spaced
        for sk in (True, False):
            blob = json.dumps(payload, sort_keys=sk, separators=seps)
            if hashlib.blake2b(blob.encode(), digest_size=32).hexdigest() == rec["ph"]:
                return rec["ph"], seps
    return hashlib.blake2b(json.dumps(payload, sort_keys=True,
                          separators=(",", ":")).encode(),
                          digest_size=32).hexdigest(), None

lines = LEDGER.read_text().splitlines()
ok = bad_ph = bad_prev = bad_json = 0
prev_ph = None
broken = []
for i, ln in enumerate(lines, 1):
    if not ln.strip():
        continue
    try:
        rec = json.loads(ln)
    except Exception:
        bad_json += 1; broken.append((i, "BAD_JSON")); continue
    calc, form = recompute_ph(rec)
    if calc != rec.get("ph"):
        bad_ph += 1; broken.append((i, f"PH_MISMATCH calc={calc[:12]} rec={str(rec.get('ph'))[:12]}"))
        continue
    rec_prev = rec.get("prev")
    if prev_ph is not None and rec_prev != prev_ph:
        bad_prev += 1
        broken.append((i, f"BROKEN_PREV rec={str(rec_prev)[:12]} expected={prev_ph[:12]}"))
    prev_ph = rec["ph"]
    ok += 1

print(f"LEDGER={LEDGER}")
print(f"TOTAL={len(lines)} OK={ok} BAD_JSON={bad_json} PH_MISMATCH={bad_ph} BROKEN_PREV={bad_prev}")
for ln, why in broken:
    print(f"LINE_{ln}: {why}")
print("VERIFY_RESULT=" + ("PASS" if not broken else "FAIL"))
