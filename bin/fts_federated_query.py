#!/usr/bin/env python3
"""Batched read-only FTS5 federated query runner across pods & sidecars.

Respects SQLite's 10-database ATTACH cap by querying in batches of 8,
pairs *.fts-*.sqlite3 sidecars with their *.pod.sqlite3 payload stores,
and returns every match with payload_blob, file_path, metadata, and hashes.

Read-only; never mutates pods, /data/share, chain/, or intake.log.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sqlite3
from pathlib import Path


def discover_pods(pod_dirs: list[Path], manifest: Path | None) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()
    if manifest and manifest.is_file():
        for line in manifest.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            p = Path(line).resolve()
            if p.is_file() and p not in seen:
                seen.add(p)
                found.append(p)
    for d in pod_dirs:
        if not d.exists():
            continue
        for ext in ("*.sqlite3", "*.sqlite", "*.db"):
            for p in sorted(d.rglob(ext)):
                if p.name.endswith(("-wal", "-shm", "-journal")):
                    continue
                rp = p.resolve()
                if rp.is_file() and rp not in seen:
                    seen.add(rp)
                    found.append(rp)
    return found


def find_sidecar_fts(pod_path: Path, all_pods: list[Path]) -> Path | None:
    stem = pod_path.name.removesuffix(".sqlite3")
    prefix = stem.split(".fts-")[0] if ".fts-" in stem else stem
    for cand in all_pods:
        if cand == pod_path:
            continue
        if ".fts-" in cand.name and cand.name.startswith(prefix):
            return cand
    return None


def inspect_schema(conn: sqlite3.Connection, schema: str) -> tuple[list[str], set[str]]:
    rows = conn.execute(
        f"SELECT name, sql FROM {schema}.sqlite_master WHERE type IN ('table','view')"
    ).fetchall()
    fts = [r[0] for r in rows if r[1] and "fts5" in r[1].lower()]
    tables = {r[0] for r in rows}
    return fts, tables


def query_batch(
    batch: list[tuple[Path, Path | None]],
    match_query: str,
    limit: int,
    skipped: list[dict[str, str]],
) -> tuple[int, list[tuple]]:
    conn = sqlite3.connect(":memory:")
    union_parts: list[str] = []
    params: list[object] = []
    attached = 0

    for idx, (pod_path, fts_sidecar) in enumerate(batch):
        pod_alias = f"p_{idx}"
        try:
            pod_uri = f"file:{pod_path.as_posix()}?mode=ro&immutable=1"
            conn.execute(f"ATTACH DATABASE '{pod_uri}' AS {pod_alias}")
        except sqlite3.Error as exc:
            skipped.append({"pod": str(pod_path), "reason": f"attach_pod:{exc}"})
            continue

        fts_schema = pod_alias
        if fts_sidecar is not None:
            fts_alias = f"f_{idx}"
            try:
                fts_uri = f"file:{fts_sidecar.as_posix()}?mode=ro&immutable=1"
                conn.execute(f"ATTACH DATABASE '{fts_uri}' AS {fts_alias}")
                fts_schema = fts_alias
            except sqlite3.Error:
                fts_schema = pod_alias

        fts_tables, pod_tables = inspect_schema(conn, fts_schema)
        if not fts_tables:
            fts_tables, _ = inspect_schema(conn, pod_alias)
            fts_schema = pod_alias

        if not fts_tables:
            skipped.append({"pod": str(pod_path), "reason": "no_fts5_table"})
            continue

        fts_name = "pods_fts" if "pods_fts" in fts_tables else (
            "cells_fts" if "cells_fts" in fts_tables else fts_tables[0]
        )

        payload_table = None
        for cand in ("pods", "cells"):
            if cand in pod_tables:
                payload_table = cand
                break

        if not payload_table:
            skipped.append({"pod": str(pod_path), "reason": "no_pods_or_cells_table"})
            continue

        cols = {c[1] for c in conn.execute(f"PRAGMA {pod_alias}.table_info({payload_table})").fetchall()}
        cell_id_expr = "p.cell_id" if "cell_id" in cols else "CAST(p.rowid AS TEXT)"
        path_expr = "p.file_path" if "file_path" in cols else "''"
        mtime_expr = "p.mtime_epoch" if "mtime_epoch" in cols else "NULL"
        meta_expr = "p.metadata_json" if "metadata_json" in cols else "'{}'"
        sha_expr = "p.sha256" if "sha256" in cols else "NULL"
        b3_expr = "p.blake3" if "blake3" in cols else "NULL"
        b2_expr = "p.blake2b_256" if "blake2b_256" in cols else "NULL"
        blob_expr = "p.payload_blob" if "payload_blob" in cols else "CAST('' AS BLOB)"

        safe_pod = str(pod_path).replace("'", "''")
        union_parts.append(
            f"""
            SELECT
                '{safe_pod}' AS pod_path,
                {cell_id_expr} AS cell_id,
                {path_expr} AS file_path,
                {mtime_expr} AS mtime_epoch,
                {meta_expr} AS metadata_json,
                {sha_expr} AS sha256,
                {b3_expr} AS blake3,
                {b2_expr} AS blake2b_256,
                bm25({fts_schema}.{fts_name}) AS bm25_score,
                {blob_expr} AS payload_blob
            FROM {fts_schema}.{fts_name} AS f
            JOIN {pod_alias}.{payload_table} AS p ON p.rowid = f.rowid
            WHERE {fts_schema}.{fts_name} MATCH ?
            """
        )
        params.append(match_query)
        attached += 1

    if not union_parts:
        conn.close()
        return 0, []

    sql = "SELECT * FROM (" + " UNION ALL ".join(union_parts) + ") ORDER BY bm25_score LIMIT ?"
    params.append(limit)
    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.Error as exc:
        skipped.append({"pod": "batch", "reason": f"query:{exc}"})
        rows = []
    finally:
        conn.close()
    return attached, rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("match_query")
    ap.add_argument(
        "--pod-dir",
        action="append",
        type=Path,
        default=[
            Path("/home/jesse/openroot-vault/staging"),
            Path("/home/jesse/.local/state/openroot-cheater-v1/universal"),
        ],
    )
    ap.add_argument("--manifest", type=Path, default=None)
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--batch-size", type=int, default=4, help="Keep <=4 pairs (<=8 DBs) under SQLite's 10-ATTACH cap")
    ap.add_argument("--dump-dir", type=Path, default=None)
    ap.add_argument("--include-base64", action="store_true")
    args = ap.parse_args()

    pods = discover_pods(args.pod_dir, args.manifest)
    pairs = [(p, find_sidecar_fts(p, pods)) for p in pods if ".fts-" not in p.name]
    skipped: list[dict[str, str]] = []
    all_rows: list[tuple] = []
    total_attached = 0

    for i in range(0, len(pairs), max(1, args.batch_size)):
        batch = pairs[i : i + max(1, args.batch_size)]
        att, rows = query_batch(batch, args.match_query, args.limit, skipped)
        total_attached += att
        all_rows.extend(rows)

    all_rows.sort(key=lambda r: (r[8] is None, r[8] if r[8] is not None else 0.0))
    all_rows = all_rows[: args.limit]

    if args.dump_dir:
        args.dump_dir.mkdir(parents=True, exist_ok=True)

    hits = []
    for i, r in enumerate(all_rows):
        pod_path, cell_id, file_path, mtime_epoch, meta_json, sha256, b3, b2, score, blob = r
        blob_bytes = bytes(blob) if isinstance(blob, (bytes, memoryview)) else str(blob or "").encode("utf-8")
        if args.dump_dir:
            safe = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{i:04d}_{Path(pod_path).stem}_{cell_id}")
            (args.dump_dir / safe).write_bytes(blob_bytes)
        item = {
            "pod_path": pod_path,
            "cell_id": cell_id,
            "file_path": file_path,
            "mtime_epoch": mtime_epoch,
            "metadata_json": meta_json,
            "sha256": sha256,
            "blake3": b3,
            "blake2b_256": b2,
            "bm25_score": score,
            "payload_bytes": len(blob_bytes),
        }
        if args.include_base64:
            item["payload_b64"] = base64.b64encode(blob_bytes).decode("ascii")
        hits.append(item)

    print(json.dumps({
        "query": args.match_query,
        "candidate_pods": len(pairs),
        "attached_pods": total_attached,
        "hits_returned": len(hits),
        "skipped": skipped,
        "hits": hits,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
