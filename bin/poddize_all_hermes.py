#!/usr/bin/env python3
"""Read-only poddizer for ALL Hermes output files on optiplex3060.

Scans every file under /home/jesse/hermes_out (all rounds) and any
/home/jesse/openroot-vault/inbox/hermes-* directories, storing 1 row per file:
  cell_id, source_group, file_path, mtime_epoch, file_size_bytes,
  metadata_json, sha256, blake3 (NULL if unavailable), blake2b_256,
  keywords_text, payload_blob
plus a unified FTS5 virtual table `cells_fts`.

Read-only on sources; never touches chain/, intake.log, or /data/share.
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
    keywords_text   TEXT NOT NULL,
    payload_blob    BLOB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cells_group  ON cells(source_group);
CREATE INDEX IF NOT EXISTS idx_cells_sha256 ON cells(sha256);

CREATE VIRTUAL TABLE IF NOT EXISTS cells_fts USING fts5(
    cell_id UNINDEXED,
    source_group,
    file_path,
    keywords_text,
    metadata_json,
    body_text,
    tokenize='porter unicode61'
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


def extract_keywords(cell_id: str, data: bytes, is_text: bool) -> str:
    tokens = [cell_id]
    if is_text:
        text = data.decode("utf-8", errors="replace")
        seen: set[str] = set()
        for tok in re.findall(r"[A-Za-z0-9_./:-]{2,}", text[:65536]):
            low = tok.lower()
            if low not in seen:
                seen.add(low)
                tokens.append(tok)
                if len(tokens) >= 500:
                    break
    return " ".join(tokens)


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
        default=Path("/home/jesse/openroot-vault/staging/hermes_all_history_universal.pod.sqlite3"),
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
    unreadable = []
    total_bytes = 0
    seen_sha256: set[str] = set()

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
            seen_sha256.add(sha256_hex)
            total_bytes += st.st_size

            is_text = is_probably_text(data)
            mime, _ = mimetypes.guess_type(fp.name)
            meta = {
                "source_group": group,
                "relative_path": rel,
                "extension": fp.suffix.lower(),
                "mime_type": mime or "application/octet-stream",
                "is_text": 1 if is_text else 0,
                "provenance": "OBSERVED",
            }
            meta_json = json.dumps(meta, sort_keys=True)
            keywords = extract_keywords(cell_id, data, is_text)
            body_text = data.decode("utf-8", errors="replace") if is_text else ""

            cur = conn.execute(
                """
                INSERT INTO cells (
                    cell_id, source_group, file_path, mtime_epoch, file_size_bytes,
                    metadata_json, sha256, blake3, blake2b_256, keywords_text, payload_blob
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cell_id,
                    group,
                    str(fp),
                    st.st_mtime,
                    st.st_size,
                    meta_json,
                    sha256_hex,
                    blake3_hex,
                    blake2b_hex,
                    keywords,
                    sqlite3.Binary(data),
                ),
            )
            conn.execute(
                """
                INSERT INTO cells_fts(rowid, cell_id, source_group, file_path, keywords_text, metadata_json, body_text)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (cur.lastrowid, cell_id, group, str(fp), keywords, meta_json, body_text),
            )
            inserted += 1

    meta_kv = {
        "created_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "host": os.uname().nodename,
        "roots_scanned": [f"{g}:{p}" for g, p in roots],
        "hash_capabilities": ["sha256", "blake2b_256"] + (["blake3"] if has_b3 else []),
        "blake3_mode": b3_mode,
        "cells_total": inserted,
        "unique_sha256": len(seen_sha256),
        "total_payload_bytes": total_bytes,
        "unreadable_count": len(unreadable),
    }
    for k, v in meta_kv.items():
        conn.execute(
            "INSERT OR REPLACE INTO pod_meta(key, value_json) VALUES (?, ?)",
            (k, json.dumps(v, sort_keys=True)),
        )

    conn.commit()
    conn.close()

    pod_sha = hashlib.sha256(args.out.read_bytes()).hexdigest()
    print(json.dumps({
        "pod_path": str(args.out),
        "pod_sha256": pod_sha,
        "pod_bytes": args.out.stat().st_size,
        **meta_kv,
        "unreadable": unreadable[:10],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
