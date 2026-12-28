#!/usr/bin/env python3
"""Full-keyword, full-payload poddizer for ALL Hermes files on optiplex3060.

- Every cell stores: file_path, mtime_epoch, file_size_bytes, metadata_json,
  sha256, blake3, blake2b_256, keywords_full, payload_blob (full file bytes).
- Every keyword in every cell (no 64KB/500-token cap) is indexed in cells_fts.
- One FTS5 query returns every matching instance + attached payload_blob.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import mimetypes
import os
import re
import sqlite3
import sys
from pathlib import Path

SKIP_SUFFIXES = {".sqlite-wal", ".sqlite-shm", ".sqlite-journal", ".tmp", ".swp"}
SKIP_NAMES = {".DS_Store", "Thumbs.db"}

DDL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA temp_store = MEMORY;

CREATE TABLE IF NOT EXISTS pod_meta (
    key        TEXT PRIMARY KEY,
    value_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cells (
    cell_id         TEXT PRIMARY KEY,
    source_group    TEXT NOT NULL,
    file_path       TEXT NOT NULL,
    mtime_epoch     REAL NOT NULL,
    file_size_bytes INTEGER NOT NULL CHECK (file_size_bytes >= 0),
    metadata_json   TEXT NOT NULL,
    sha256          TEXT NOT NULL,
    blake3          TEXT,
    blake2b_256     TEXT NOT NULL,
    keywords_full   TEXT NOT NULL,
    payload_blob    BLOB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cells_group  ON cells(source_group);
CREATE INDEX IF NOT EXISTS idx_cells_sha256 ON cells(sha256);

-- Standalone FTS5 index holding every keyword instance per cell + payload_blob
-- so a single MATCH query returns every instance and its attached payload.
CREATE VIRTUAL TABLE IF NOT EXISTS cells_fts USING fts5(
    cell_id,
    source_group,
    file_path,
    mtime_epoch,
    sha256,
    blake3,
    blake2b_256,
    metadata_json,
    keywords_full,
    payload_blob,
    tokenize='unicode61 remove_diacritics 2'
);
"""


def detect_blake3() -> tuple[bool, str]:
    try:
        import blake3 as b3  # type: ignore
        return True, f"python:{getattr(b3, '__version__', 'installed')}"
    except Exception:
        return False, "unavailable"


def compute_blake3_hex(data: bytes, has_blake3: bool) -> str | None:
    if not has_blake3:
        return None
    import blake3 as b3  # type: ignore
    return b3.blake3(data).hexdigest()


def is_probably_text(data: bytes) -> bool:
    return b"\x00" not in data[:4096]


def extract_all_keywords(cell_id: str, file_path: str, data: bytes, is_text: bool) -> str:
    parts = [cell_id, file_path]
    if is_text:
        text = data.decode("utf-8", errors="replace")
        # Full-file keyword stream (no truncation)
        parts.extend(re.findall(r"[A-Za-z0-9_./:-]+", text))
    return " ".join(parts)


def iter_files(root: Path):
    if not root.exists():
        return
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.name in SKIP_NAMES or p.suffix.lower() in SKIP_SUFFIXES:
            continue
        yield p


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hermes-out", type=Path, default=Path("/home/jesse/hermes_out"))
    parser.add_argument("--vault-inbox", type=Path, default=Path("/home/jesse/openroot-vault/inbox"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("/home/jesse/openroot-vault/staging/hermes_all_history_full_fts.pod.sqlite3"),
    )
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.out.exists():
        if not args.overwrite:
            print(f"ERROR: {args.out} exists (pass --overwrite)", file=sys.stderr)
            return 1
        for suf in ("", "-wal", "-shm"):
            c = Path(str(args.out) + suf)
            if c.exists():
                c.unlink()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    has_b3, b3_mode = detect_blake3()

    roots: list[tuple[str, Path]] = []
    if args.hermes_out.is_dir():
        roots.append(("hermes_out", args.hermes_out))
    if args.vault_inbox.is_dir():
        for d in sorted(args.vault_inbox.glob("hermes-*")):
            if d.is_dir():
                roots.append((f"inbox/{d.name}", d))

    conn = sqlite3.connect(str(args.out))
    conn.executescript(DDL)

    inserted = 0
    total_bytes = 0
    unreadable = []

    for group, root in roots:
        for fp in iter_files(root):
            try:
                st = fp.stat()
                data = fp.read_bytes()
            except OSError as exc:
                unreadable.append({"path": str(fp), "error": str(exc)})
                continue

            rel = fp.relative_to(root).as_posix()
            cell_id = f"{group}/{rel}"
            sha256_hex = hashlib.sha256(data).hexdigest()
            blake2b_hex = hashlib.blake2b(data, digest_size=32).hexdigest()
            blake3_hex = compute_blake3_hex(data, has_b3)
            total_bytes += st.st_size

            is_text = is_probably_text(data)
            mime, _ = mimetypes.guess_type(fp.name)
            meta_json = json.dumps(
                {
                    "source_group": group,
                    "relative_path": rel,
                    "extension": fp.suffix.lower(),
                    "mime_type": mime or "application/octet-stream",
                    "is_text": 1 if is_text else 0,
                    "provenance": "OBSERVED",
                },
                sort_keys=True,
            )
            keywords_full = extract_all_keywords(cell_id, str(fp), data, is_text)
            payload_text_or_hex = (
                data.decode("utf-8", errors="replace") if is_text else data.hex()
            )

            conn.execute(
                """
                INSERT INTO cells (
                    cell_id, source_group, file_path, mtime_epoch, file_size_bytes,
                    metadata_json, sha256, blake3, blake2b_256, keywords_full, payload_blob
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cell_id, group, str(fp), st.st_mtime, st.st_size,
                    meta_json, sha256_hex, blake3_hex, blake2b_hex,
                    keywords_full, sqlite3.Binary(data),
                ),
            )
            conn.execute(
                """
                INSERT INTO cells_fts (
                    cell_id, source_group, file_path, mtime_epoch, sha256,
                    blake3, blake2b_256, metadata_json, keywords_full, payload_blob
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cell_id, group, str(fp), str(st.st_mtime), sha256_hex,
                    blake3_hex or "", blake2b_hex, meta_json, keywords_full,
                    payload_text_or_hex,
                ),
            )
            inserted += 1

    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for k, v in {
        "created_utc": now_utc,
        "host": os.uname().nodename,
        "roots_scanned": [f"{g}:{p}" for g, p in roots],
        "hash_capabilities": ["sha256", "blake2b_256"] + (["blake3"] if has_b3 else []),
        "blake3_mode": b3_mode,
        "cells_total": inserted,
        "total_payload_bytes": total_bytes,
        "fts_keyword_cap": "NONE (full file)",
        "unreadable_count": len(unreadable),
    }.items():
        conn.execute("INSERT OR REPLACE INTO pod_meta(key, value_json) VALUES (?, ?)", (k, json.dumps(v, sort_keys=True)))

    conn.commit()
    conn.close()

    pod_sha = hashlib.sha256(args.out.read_bytes()).hexdigest()
    print(json.dumps({
        "pod_path": str(args.out),
        "pod_sha256": pod_sha,
        "pod_bytes": args.out.stat().st_size,
        "cells_total": inserted,
        "total_payload_bytes": total_bytes,
        "blake3_mode": b3_mode,
        "unreadable_count": len(unreadable),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
