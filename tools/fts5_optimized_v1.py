#!/usr/bin/env python3
"""Read-only SQLite FTS5 pod query helper with shadow-table filtering and dedupe."""
import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path


SHADOW_SUFFIXES = ("_data", "_idx", "_docsize", "_config", "_content")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def discover_fts_tables(con: sqlite3.Connection) -> list[str]:
    rows = con.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type='table' AND (name LIKE '%fts%' OR sql LIKE '%USING fts5%')
        """
    ).fetchall()
    out = []
    for (name,) in rows:
        if any(name.endswith(s) for s in SHADOW_SUFFIXES):
            continue
        out.append(name)
    return out


def query_pods(terms: list[str], pod_paths: list[str], limit: int = 5) -> dict:
    pod_hashes: dict[str, str] = {}
    raw_hits = []
    errors = []
    gaps = []

    for raw_path in pod_paths:
        p = Path(raw_path)
        if not p.exists():
            errors.append({"pod_path": raw_path, "error": "missing"})
            continue
        pod_hashes[raw_path] = sha256_file(p)
        uri = f"file:{p.resolve()}?mode=ro&immutable=1"
        try:
            con = sqlite3.connect(uri, uri=True)
            tables = discover_fts_tables(con)
            for term in terms:
                term_hits = 0
                for table in tables:
                    try:
                        rows = con.execute(
                            f"SELECT rowid, * FROM {table} WHERE {table} MATCH ? LIMIT ?",
                            (term, limit),
                        ).fetchall()
                    except sqlite3.Error as exc:
                        errors.append({"pod_path": raw_path, "table": table, "term": term, "error": str(exc)})
                        continue
                    for row in rows:
                        rowid = row[0]
                        excerpt = " ".join(str(x) for x in row[1:] if x is not None)[:400]
                        excerpt_hash = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()[:16]
                        raw_hits.append(
                            {
                                "term": term,
                                "pod_path": raw_path,
                                "pod_sha256": pod_hashes[raw_path],
                                "table": table,
                                "locator": f"rowid:{rowid}",
                                "excerpt_hash": excerpt_hash,
                                "excerpt": excerpt,
                            }
                        )
                        term_hits += 1
                if term_hits == 0:
                    gaps.append({"term": term, "pod_path": raw_path, "flag": "CORPUS_GAP"})
            con.close()
        except sqlite3.Error as exc:
            errors.append({"pod_path": raw_path, "error": str(exc)})

    seen = set()
    deduped = []
    for h in raw_hits:
        key = (h["pod_sha256"], h["table"], h["locator"], h["excerpt_hash"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(h)

    return {
        "stats": {
            "total_pods_queried": len(pod_paths),
            "total_terms": len(terms),
            "raw_hit_count": len(raw_hits),
            "deduplicated_hit_count": len(deduped),
            "corpus_gap_count": len(gaps),
            "error_count": len(errors),
        },
        "hits": deduped,
        "corpus_gaps": gaps,
        "errors": errors,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pods", required=True, help="Comma-separated sqlite3 paths")
    ap.add_argument("--terms", required=True, help="Comma-separated search terms")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    pods = [x.strip() for x in args.pods.split(",") if x.strip()]
    terms = [x.strip() for x in args.terms.split(",") if x.strip()]
    result = query_pods(terms=terms, pod_paths=pods, limit=args.limit)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(result["stats"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
