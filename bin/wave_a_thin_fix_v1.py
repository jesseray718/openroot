#!/usr/bin/env python3
"""Re-derive accurate per-word thin/no-hit counts from a wave_a receipt JSON.
Usage: python3 wave_a_thin_fix_v1.py <receipt.json>"""
import json, sys
from collections import defaultdict

rec = json.load(open(sys.argv[1]))
by_q = defaultdict(lambda: defaultdict(int))   # question -> word -> pods with top-5 hits
for r in rec["results"]:
    words_hit = {h["word"] for h in r["sample"]}
    for w in r["words"]:
        if w in words_hit:
            by_q[r["question"]][w] += 1

print("PODS=%d" % len(rec["pods_found"]))
for q, wmap in by_q.items():
    thin = sorted(w for w in set(sum([r["words"] for r in rec["results"] if r["question"] == q], []))
                  if wmap.get(w, 0) <= 1)
    strong = sorted(w for w, c in wmap.items() if c >= 4)
    print("Q=%s..." % q[:60])
    print("  THIN (<=1 pod): %s" % (" ".join(thin) or "none"))
    print("  STRONG (>=4 pods): %s" % (" ".join(strong) or "none"))
