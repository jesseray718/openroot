#!/usr/bin/env python3
"""Compile a gap-closing OpenRoot SQLite FTS5 pod + SHA-256/BLAKE2b receipt."""
from __future__ import annotations
import argparse, hashlib, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

SCHEMA_SQL = """
PRAGMA journal_mode = DELETE;
PRAGMA synchronous = FULL;
CREATE TABLE IF NOT EXISTS pod_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cells (
    cell_id TEXT PRIMARY KEY,
    loop_id TEXT NOT NULL,
    gap_key TEXT NOT NULL,
    record_type TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    body TEXT NOT NULL,
    cell_sha256 TEXT NOT NULL,
    cell_blake2b TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'promoted'
);
CREATE VIRTUAL TABLE IF NOT EXISTS cells_fts USING fts5(
    cell_id UNINDEXED, loop_id, gap_key, record_type, source_ref, body,
    content='cells', content_rowid='rowid', tokenize='porter unicode61'
);
CREATE TRIGGER IF NOT EXISTS cells_ai AFTER INSERT ON cells BEGIN
    INSERT INTO cells_fts(rowid, cell_id, loop_id, gap_key, record_type, source_ref, body)
    VALUES (new.rowid, new.cell_id, new.loop_id, new.gap_key, new.record_type, new.source_ref, new.body);
END;
"""

def digest_bytes(data: bytes):
    return hashlib.sha256(data).hexdigest(), hashlib.blake2b(data, digest_size=32).hexdigest()

def load_entries(input_path: Path):
    entries = []
    for idx, line in enumerate(input_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        body = str(row["body"])
        sha, b2b = digest_bytes(body.encode("utf-8"))
        entries.append({
            "cell_id": row.get("cell_id") or f"cell-{idx:05d}-{sha[:12]}",
            "loop_id": row.get("loop_id", "loop.unspecified"),
            "gap_key": row.get("gap_key", "gap.unspecified"),
            "record_type": row.get("record_type", "THM"),
            "source_ref": row.get("source_ref", str(input_path)),
            "body": body,
            "cell_sha256": sha,
            "cell_blake2b": b2b,
            "status": row.get("status", "promoted"),
        })
    return entries

def build_pod(entries, pod_path: Path, pod_name: str, gap_summary: str):
    if pod_path.exists():
        pod_path.unlink()
    conn = sqlite3.connect(str(pod_path))
    created_at = datetime.now(timezone.utc).isoformat()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.executemany("INSERT INTO pod_meta(key, value) VALUES (?, ?)", [
            ("pod_name", pod_name),
            ("gap_summary", gap_summary),
            ("created_at_utc", created_at),
            ("fts_mode", "read_only_immutable_target"),
        ])
        rows = [(e["cell_id"], e["loop_id"], e["gap_key"], e["record_type"],
                 e["source_ref"], e["body"], e["cell_sha256"], e["cell_blake2b"], e["status"])
                for e in entries]
        conn.executemany("""INSERT INTO cells(
            cell_id, loop_id, gap_key, record_type, source_ref,
            body, cell_sha256, cell_blake2b, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", rows)
        conn.execute("INSERT INTO cells_fts(cells_fts) VALUES('optimize')")
        conn.commit()
    finally:
        conn.close()
    pod_sha, pod_b2b = digest_bytes(pod_path.read_bytes())
    return {
        "pod_name": pod_name,
        "pod_path": str(pod_path),
        "cell_count": len(rows),
        "pod_sha256": pod_sha,
        "pod_blake2b_256": pod_b2b,
        "ots_status": "pending",
        "created_at_utc": created_at,
    }

def main():
    p = argparse.ArgumentParser(description="Build a gap-closing FTS5 pod.")
    p.add_argument("--input-jsonl", required=True, type=Path)
    p.add_argument("--out-pod", required=True, type=Path)
    p.add_argument("--pod-name", required=True)
    p.add_argument("--gap-summary", required=True)
    p.add_argument("--receipt-out", required=True, type=Path)
    args = p.parse_args()
    entries = load_entries(args.input_jsonl)
    receipt = build_pod(entries, args.out_pod, args.pod_name, args.gap_summary)
    args.receipt_out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))

if __name__ == "__main__":
    main()
