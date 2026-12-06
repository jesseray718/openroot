#!/usr/bin/env python3
"""Verify a sealed OpenRoot pathway bundle and load its S/A/D tidbits into SQLite FTS5."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

_STRUCTURAL_CHARS = set("{}[],:" + chr(34) + chr(39) + " \t\r\n")


def _clean_token(val: str) -> str:
    return val.strip().strip("," + chr(34) + chr(39)).strip()


def _is_structural_json_line(stripped: str) -> bool:
    if not stripped:
        return True
    return all(ch in _STRUCTURAL_CHARS for ch in stripped)


def merkle_root(leaves: list[str]) -> str:
    if not leaves:
        return hashlib.sha256(b"EMPTY_MERKLE_TREE").hexdigest()
    layer = list(leaves)
    while len(layer) > 1:
        nxt: list[str] = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else left
            nxt.append(hashlib.sha256(f"{left}:{right}".encode("utf-8")).hexdigest())
        layer = nxt
    return layer[0]


def verify_bundle_before_load(bundle_path: Path, bundle: dict[str, Any]) -> bool:
    verifier_code = bundle.get("verifier_code")
    if isinstance(verifier_code, str) and verifier_code.strip():
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
            tf.write(verifier_code)
            ver_script = Path(tf.name)
        try:
            res = subprocess.run(
                [sys.executable, str(ver_script), str(bundle_path)],
                capture_output=True,
                text=True,
            )
            if res.returncode != 0:
                print(res.stdout + res.stderr, file=sys.stderr)
                return False
            return True
        finally:
            try:
                ver_script.unlink(missing_ok=True)
            except OSError:
                pass

    entries = bundle.get("entries", [])
    entry_roots = [
        hashlib.sha256(f"{e.get('payload_sha256', '')}:{e.get('lines_merkle_sha256', '')}".encode("utf-8")).hexdigest()
        for e in entries
    ]
    return merkle_root(entry_roots) == bundle.get("bundle_merkle_sha256", "")


def _first_str(obj: dict[str, Any], keys: tuple[str, ...], default: str) -> str:
    for k in keys:
        v = obj.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, (int, float)):
            return str(v)
    return default


def extract_tidbits_from_entry(entry: dict[str, Any]) -> list[dict[str, Any]]:
    payload_text = entry.get("payload_text", "")
    entry_label = str(entry.get("label", "unknown_entry"))
    lines = [ln for ln in payload_text.splitlines() if ln.strip()]
    out: list[dict[str, Any]] = []

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if _is_structural_json_line(stripped):
            continue

        line_sha = hashlib.sha256(line.encode("utf-8")).hexdigest()
        source = f"line_{idx}"
        action = "observe_pathway"
        destination = "pod_ledger"
        basis = "hypothesis_pending_bench"

        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                rec = json.loads(stripped)
                if isinstance(rec, dict):
                    source = _clean_token(_first_str(rec, ("source", "src", "from", "actor", "origin"), source)) or source
                    action = _clean_token(_first_str(rec, ("action", "act", "op", "verb", "event"), action)) or action
                    destination = _clean_token(_first_str(rec, ("destination", "dst", "dest", "to", "target"), destination)) or destination
                    raw_basis = _first_str(rec, ("epistemic_basis", "basis", "evidence_basis"), "").lower()
                    if "measured" in raw_basis or "bench" in raw_basis or "verified" in raw_basis:
                        basis = "measured"
                    elif "hypothesis" in raw_basis or "pending" in raw_basis or "estimate" in raw_basis:
                        basis = "hypothesis_pending_bench"
                    elif rec.get("measured") is True:
                        basis = "measured"
            except json.JSONDecodeError:
                pass
        else:
            parts = [_clean_token(p) for p in stripped.split("|") if _clean_token(p)]
            if len(parts) >= 3:
                source, action, destination = parts[0], parts[1], parts[2]
            elif ":" in stripped:
                head, tail = stripped.split(":", 1)
                cleaned_head = _clean_token(head)
                cleaned_tail = _clean_token(tail)[:80]
                if cleaned_head:
                    source = cleaned_head
                if cleaned_tail:
                    action = cleaned_tail

        source = _clean_token(source) or f"line_{idx}"
        action = _clean_token(action) or "observe_pathway"
        destination = _clean_token(destination) or "pod_ledger"

        low_all = f"{action} {basis} {stripped}".lower()
        if basis != "measured" and ("measured_bench" in low_all or "benchmarked" in low_all):
            basis = "measured"

        core = {
            "source": source,
            "action": action,
            "destination": destination,
            "epistemic_basis": basis,
            "line_sha256": line_sha,
        }
        canonical = json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        tidbit_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

        out.append({
            "tidbit_id": f"sad:{tidbit_sha[:24]}",
            "bundle_id": "",
            "entry_label": entry_label,
            "line_index": idx,
            "source": source,
            "action": action,
            "destination": destination,
            "epistemic_basis": basis,
            "line_sha256": line_sha,
            "tidbit_sha256": tidbit_sha,
            "raw_line": stripped,
        })

    return out


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS sad_tidbits (
            tidbit_id TEXT PRIMARY KEY,
            bundle_id TEXT NOT NULL,
            entry_label TEXT NOT NULL,
            line_index INTEGER NOT NULL,
            source TEXT NOT NULL,
            action TEXT NOT NULL,
            destination TEXT NOT NULL,
            epistemic_basis TEXT NOT NULL,
            line_sha256 TEXT NOT NULL,
            tidbit_sha256 TEXT NOT NULL,
            raw_line TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_sad_basis ON sad_tidbits(epistemic_basis);
        CREATE INDEX IF NOT EXISTS idx_sad_bundle ON sad_tidbits(bundle_id);

        CREATE VIRTUAL TABLE IF NOT EXISTS sad_tidbits_fts USING fts5(
            tidbit_id UNINDEXED,
            source,
            action,
            destination,
            epistemic_basis,
            raw_line,
            content='sad_tidbits',
            content_rowid='rowid'
        );

        CREATE TRIGGER IF NOT EXISTS sad_tidbits_ai AFTER INSERT ON sad_tidbits BEGIN
            INSERT INTO sad_tidbits_fts(rowid, tidbit_id, source, action, destination, epistemic_basis, raw_line)
            VALUES (new.rowid, new.tidbit_id, new.source, new.action, new.destination, new.epistemic_basis, new.raw_line);
        END;

        CREATE TRIGGER IF NOT EXISTS sad_tidbits_ad AFTER DELETE ON sad_tidbits BEGIN
            INSERT INTO sad_tidbits_fts(sad_tidbits_fts, rowid, tidbit_id, source, action, destination, epistemic_basis, raw_line)
            VALUES ('delete', old.rowid, old.tidbit_id, old.source, old.action, old.destination, old.epistemic_basis, old.raw_line);
        END;
        """
    )
    conn.commit()
    return conn


def load_bundle(bundle_path: Path, db_path: Path, skip_verify: bool = False) -> dict[str, int]:
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    if not isinstance(bundle, dict):
        raise ValueError("Bundle JSON must be an object")

    if not skip_verify and not verify_bundle_before_load(bundle_path, bundle):
        raise RuntimeError(f"Bundle integrity check failed for {bundle_path}; aborting SQLite load")

    bundle_id = str(bundle.get("bundle_id", "unknown_bundle"))
    entries = bundle.get("entries", [])
    all_tidbits: list[dict[str, Any]] = []
    for entry in entries:
        if isinstance(entry, dict):
            for t in extract_tidbits_from_entry(entry):
                t["bundle_id"] = bundle_id
                all_tidbits.append(t)

    conn = init_db(db_path)
    inserted = 0
    with conn:
        for t in all_tidbits:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO sad_tidbits (
                    tidbit_id, bundle_id, entry_label, line_index,
                    source, action, destination, epistemic_basis,
                    line_sha256, tidbit_sha256, raw_line
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    t["tidbit_id"],
                    t["bundle_id"],
                    t["entry_label"],
                    t["line_index"],
                    t["source"],
                    t["action"],
                    t["destination"],
                    t["epistemic_basis"],
                    t["line_sha256"],
                    t["tidbit_sha256"],
                    t["raw_line"],
                ),
            )
            inserted += cur.rowcount

    total_rows = conn.execute("SELECT COUNT(*) FROM sad_tidbits").fetchone()[0]
    measured_rows = conn.execute(
        "SELECT COUNT(*) FROM sad_tidbits WHERE epistemic_basis = 'measured'"
    ).fetchone()[0]
    hyp_rows = conn.execute(
        "SELECT COUNT(*) FROM sad_tidbits WHERE epistemic_basis = 'hypothesis_pending_bench'"
    ).fetchone()[0]
    conn.close()

    return {
        "extracted": len(all_tidbits),
        "inserted": inserted,
        "total_rows": int(total_rows),
        "measured_rows": int(measured_rows),
        "hypothesis_pending_bench_rows": int(hyp_rows),
    }


def query_tidbits(
    db_path: Path,
    match_query: str | None,
    basis: str,
    limit: int,
) -> list[dict[str, Any]]:
    if not db_path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {db_path}")
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    params: list[Any] = []
    where_clauses: list[str] = []

    if basis != "all":
        where_clauses.append("t.epistemic_basis = ?")
        params.append(basis)

    if match_query:
        sql = """
            SELECT
                t.tidbit_id,
                t.source,
                t.action,
                t.destination,
                t.epistemic_basis,
                t.entry_label,
                bm25(sad_tidbits_fts) AS bm25_score,
                substr(t.raw_line, 1, 140) AS raw_preview
            FROM sad_tidbits_fts
            JOIN sad_tidbits t ON t.rowid = sad_tidbits_fts.rowid
            WHERE sad_tidbits_fts MATCH ?
        """
        params.insert(0, match_query)
        if where_clauses:
            sql += " AND " + " AND ".join(where_clauses)
        sql += " ORDER BY bm25_score LIMIT ?"
        params.append(limit)
    else:
        sql = """
            SELECT
                t.tidbit_id,
                t.source,
                t.action,
                t.destination,
                t.epistemic_basis,
                t.entry_label,
                NULL AS bm25_score,
                substr(t.raw_line, 1, 140) AS raw_preview
            FROM sad_tidbits t
        """
        if where_clauses:
            sql += " WHERE " + " AND ".join(where_clauses)
        sql += " ORDER BY t.rowid ASC LIMIT ?"
        params.append(limit)

    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Load verified bundle S/A/D tidbits into SQLite FTS5.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_load = sub.add_parser("load", help="Verify bundle and insert S/A/D tidbits into SQLite + FTS5")
    p_load.add_argument("--bundle", type=Path, required=True, help="Path to sealed bundle JSON")
    p_load.add_argument("--db", type=Path, required=True, help="Target SQLite database path")
    p_load.add_argument("--skip-verify", action="store_true", help="Skip pre-load bundle verification")

    p_q = sub.add_parser("query", help="Search FTS5 tidbits with optional epistemic basis filter")
    p_q.add_argument("--db", type=Path, required=True, help="SQLite database path")
    p_q.add_argument("--match", type=str, default=None, help="FTS5 MATCH query expression")
    p_q.add_argument(
        "--basis",
        type=str,
        choices=["all", "measured", "hypothesis_pending_bench"],
        default="all",
        help="Filter by epistemic basis",
    )
    p_q.add_argument("--limit", type=int, default=10, help="Max rows to return")

    args = parser.parse_args()

    if args.cmd == "load":
        stats = load_bundle(args.bundle, args.db, skip_verify=args.skip_verify)
        print(json.dumps({"status": "ok", "db": str(args.db), **stats}, indent=2))
        return 0

    if args.cmd == "query":
        hits = query_tidbits(args.db, args.match, args.basis, args.limit)
        print(json.dumps({"count": len(hits), "basis": args.basis, "results": hits}, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
