#!/usr/bin/env python3
"""Read-only SQLite pod + sidecar discovery and secrets candidate scanner."""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", "proc", "sys", "dev", "run"}
EXTS = {".sqlite3", ".sqlite", ".db"}
SKIP_SUFFIXES = ("-wal", "-shm", "-journal")
SIDECAR_RE = re.compile(r"^(?P<base>.+?)\.fts(?:-[^.]+)?(?P<ext>\.(?:sqlite3|sqlite|db))$")

SECRET_NAME_RE = re.compile(
    r"(secret|secrets|token|tokens|credential|credentials|auth|oauth|api[_-]?key|"
    r"private[_-]?key|privkey|mnemonic|seed[_-]?phrase|wallet|keystore|vault[_-]?key|passwd|password)",
    re.IGNORECASE,
)
SECRET_SCHEMA_RE = re.compile(
    r"(secret|token|credential|private_key|mnemonic|seed_phrase|api_key|password)",
    re.IGNORECASE,
)


def scan_files(roots: list[Path]) -> list[tuple[Path, int, float]]:
    seen: set[Path] = set()
    out: list[tuple[Path, int, float]] = []
    for root in roots:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".cache")]
            for fn in sorted(filenames):
                if fn.endswith(SKIP_SUFFIXES):
                    continue
                p = Path(dirpath) / fn
                if p.suffix.lower() not in EXTS:
                    continue
                try:
                    rp = p.resolve()
                    st = rp.stat()
                except OSError:
                    continue
                if rp in seen:
                    continue
                seen.add(rp)
                out.append((rp, st.st_size, st.st_mtime))
    return out


def inspect_db(path: Path) -> dict:
    info = {
        "size_bytes": path.stat().st_size,
        "tables": [],
        "fts5_tables": [],
        "payload_table": None,
        "error": None,
    }
    try:
        conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro&immutable=1", uri=True)
        rows = conn.execute("SELECT name, sql FROM sqlite_master WHERE type IN ('table','view')").fetchall()
        conn.close()
        tables = [r[0] for r in rows]
        fts5 = [r[0] for r in rows if r[1] and "fts5" in r[1].lower()]
        payload = next((t for t in ("pods", "cells") if t in tables), None)
        info.update({"tables": tables, "fts5_tables": fts5, "payload_table": payload})
    except sqlite3.Error as exc:
        info["error"] = str(exc)
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--root",
        action="append",
        type=Path,
        default=[Path("/home/jesse"), Path("/opt"), Path("/srv"), Path("/var/lib")],
    )
    ap.add_argument("--out", type=Path, default=Path("/tmp/pod_registry_all.jsonl"))
    args = ap.parse_args()

    files = scan_files(args.root)
    primaries: dict[str, dict] = {}
    sidecars: list[tuple[Path, str]] = []

    for p, _size, mtime in files:
        m = SIDECAR_RE.match(p.name)
        if m:
            sidecars.append((p, m.group("base")))
        else:
            entry = {"pod_path": str(p), "mtime_epoch": mtime, "sidecars": [], "secret_flags": [], **inspect_db(p)}
            if SECRET_NAME_RE.search(str(p)):
                entry["secret_flags"].append("path_match")
            if any(SECRET_SCHEMA_RE.search(t) for t in entry["tables"]):
                entry["secret_flags"].append("schema_match")
            primaries[str(p)] = entry

    for sc, base in sidecars:
        sc_info = {"path": str(sc), **inspect_db(sc)}
        flags = []
        if SECRET_NAME_RE.search(str(sc)):
            flags.append("path_match")
        if any(SECRET_SCHEMA_RE.search(t) for t in sc_info["tables"]):
            flags.append("schema_match")
        sc_info["secret_flags"] = flags

        matched = None
        for cand, entry in primaries.items():
            cp = Path(cand)
            stem = cp.name[: -len(cp.suffix)]
            if cp.parent == sc.parent and (stem == base or stem.startswith(base)):
                matched = entry
                break
        if matched is None:
            for cand, entry in primaries.items():
                cp = Path(cand)
                stem = cp.name[: -len(cp.suffix)]
                if stem == base or stem.startswith(base):
                    matched = entry
                    break
        if matched is not None:
            matched["sidecars"].append(sc_info)
            matched["secret_flags"] = sorted(set(matched["secret_flags"] + flags))
        else:
            primaries[f"orphan::{sc}"] = {
                "pod_path": None,
                "sidecars": [sc_info],
                "fts5_tables": sc_info["fts5_tables"],
                "payload_table": None,
                "secret_flags": flags,
                "error": sc_info["error"],
            }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as fh:
        for k in sorted(primaries):
            fh.write(json.dumps(primaries[k], sort_keys=True) + "\n")

    flagged = sum(1 for e in primaries.values() if e.get("secret_flags"))
    print(json.dumps({
        "registry": str(args.out),
        "total_entries": len(primaries),
        "sidecars_grouped": len(sidecars),
        "secret_flagged_entries": flagged,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
