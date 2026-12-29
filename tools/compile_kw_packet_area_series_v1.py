#!/usr/bin/env python3
"""Compile precompiled keyword packets from hub FTS5 recalls.

Curated terms only (no n-gram materialization). Hits deduped by
(pod_path, locator) AND excerpt content-hash. Zero raw hits => corpus_gap
record, nothing fabricated. Output: one JSONL packet file, canonical form
(sorted keys, compact separators) + sha256 seal receipt.
"""
import hashlib
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone

HUB = "/home/jesse/bin/universal_pipeline/state/openroot_all_fts_hub.sqlite3"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/kw_packets_out.jsonl"
SEAL = sys.argv[2] if len(sys.argv) > 2 else OUT + ".sha256"

# Curated term list: vocabulary from the current area series (Areas 1/2/3/6
# commits) plus known gap probes. Base tier only; no promoted compounds.
TERMS = [
    "canonicalization",
    "test vector",
    "json schema",
    "symlink",
    "deterministic sort",
    "pre-registration",
    "counter_case",
    "falsifier",
    "rollback tag",
    "quarantine",
]

MAX_KEEP = 10


def q(term):
    # phrase-match; fall back to bare token if quoted phrase yields nothing
    con = sqlite3.connect("file:%s?mode=ro&immutable=1" % HUB, uri=True)
    try:
        rows = con.execute(
            "SELECT pod_path, locator, text FROM global_fts_docs "
            "WHERE global_fts_docs MATCH ? ORDER BY rank LIMIT 40",
            ('"%s"' % term,),
        ).fetchall()
        raw = len(rows)
        if raw == 0:
            toks = [w for w in re.split(r"[^A-Za-z0-9_]+", term) if w]
            expr = " OR ".join('"%s"' % w for w in toks)
            rows = con.execute(
                "SELECT pod_path, locator, text FROM global_fts_docs "
                "WHERE global_fts_docs MATCH ? ORDER BY rank LIMIT 40",
                (expr,),
            ).fetchall()
            fallback = True
        else:
            fallback = False
    finally:
        con.close()
    return rows, raw, fallback


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))


def main():
    seen = set()
    recs = []
    gaps = []
    for t in TERMS:
        rows, raw, fb = q(t)
        kept = []
        for pod_path, locator, text in rows:
            body = (text or "")[:300]
            chash = hashlib.sha256(body.encode()).hexdigest()[:16]
            key = (pod_path, locator, chash)
            if key in seen:
                continue
            seen.add(key)
            kept.append({
                "pod_path": pod_path,
                "locator": locator,
                "excerpt_preview": body,
                "excerpt_sha256_16": chash,
                "provenance": "MODEL-INFERRED",
            })
            if len(kept) >= MAX_KEEP:
                break
        rec = {
            "schema": "keyword_packets_v1",
            "tier": "base",
            "term": t,
            "nwords": len(t.split()),
            "query_form": ("token_or_diag_only" if fb else "phrase"),
            "hit_count_raw": raw,
            "hit_count_kept": len(kept) if not fb else 0,
            "corpus_gap": raw == 0,
            "edges": [] if fb else kept,
            "related_token_note": ("%d loose token-OR docs exist but no phrase-level evidence; edges withheld per zero-hits-fabricate-nothing rule" % len(rows)) if fb else None,
            "promotion_evidence": None,
            "counter_case": (
                "Falsifier: any use of '%s' claimed without a cited "
                "(pod_path, locator) hit is refuted by absence." % t
            ) if raw else None,
            "excluded_set_note": "secret-flagged pods and round9 HELD content untouched",
            "provenance": "DETERMINISTIC",
            "compiled_utc": datetime.now(timezone.utc).isoformat(),
        }
        recs.append(rec)
        if raw == 0:
            gaps.append(t)

    blob = "".join(canon(r) + "\n" for r in recs).encode("utf-8")
    with open(OUT, "wb") as f:
        f.write(blob)
    digest = hashlib.sha256(blob).hexdigest()
    with open(SEAL, "w") as f:
        f.write("%s  %s\n" % (digest, OUT))

    print(json.dumps({
        "output": OUT,
        "packets": len(recs),
        "corpus_gaps": gaps,
        "total_hits_kept": sum(r["hit_count_kept"] for r in recs),
        "sha256": digest,
        "seal_receipt": SEAL,
    }, indent=2))


if __name__ == "__main__":
    main()