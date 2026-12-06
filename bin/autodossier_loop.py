#!/usr/bin/env python3
"""Autodossier local AI loop backed by verified S/A/D tidbits in SQLite FTS5."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def query_by_basis(db_path: Path, topic: str, basis: str, limit: int) -> list[dict[str, Any]]:
    if not db_path.is_file():
        raise FileNotFoundError(f"Missing FTS5 DB: {db_path}")
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    sql = """
        SELECT
            t.tidbit_id,
            t.source,
            t.action,
            t.destination,
            t.epistemic_basis,
            t.entry_label,
            bm25(sad_tidbits_fts) AS bm25_score,
            substr(t.raw_line, 1, 180) AS raw_preview
        FROM sad_tidbits_fts
        JOIN sad_tidbits t ON t.rowid = sad_tidbits_fts.rowid
        WHERE sad_tidbits_fts MATCH ?
          AND t.epistemic_basis = ?
        ORDER BY bm25_score ASC
        LIMIT ?
    """
    rows = [dict(r) for r in conn.execute(sql, (topic, basis, limit)).fetchall()]
    conn.close()
    return rows


def build_prompt(topic: str, measured: list[dict[str, Any]], hypotheses: list[dict[str, Any]]) -> str:
    m_block = json.dumps(measured, ensure_ascii=False, indent=2)
    h_block = json.dumps(hypotheses, ensure_ascii=False, indent=2)
    return (
        f"Topic: {topic}\n\n"
        "Generate a concise technical dossier in Markdown using ONLY the tidbits below.\n"
        "Rules:\n"
        "1. Separate 'Measured Evidence' from 'Hypotheses Pending Bench'.\n"
        "2. Cite exact tidbit_id values (for example sad:...) for claims.\n"
        "3. Do not promote hypothesis_pending_bench items to measured facts.\n\n"
        f"MEASURED TIDBITS ({len(measured)}):\n{m_block}\n\n"
        f"HYPOTHESIS_PENDING_BENCH TIDBITS ({len(hypotheses)}):\n{h_block}\n"
    )


def call_local_llm(endpoint: str, model: str, prompt: str, timeout_s: float = 45.0) -> tuple[str, str]:
    payload: dict[str, Any]
    if endpoint.rstrip("/").endswith("/api/chat"):
        payload = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": "You are a technical dossier builder for OpenRoot."},
                {"role": "user", "content": prompt},
            ],
        }
    else:
        payload = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": "You are a technical dossier builder for OpenRoot."},
                {"role": "user", "content": prompt},
            ],
        }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "message" in data and isinstance(data["message"], dict):
            return str(data["message"].get("content", "")).strip(), f"local_llm:{model}"
        choices = data.get("choices", [])
        if choices and isinstance(choices[0], dict):
            msg = choices[0].get("message", {})
            return str(msg.get("content", "")).strip(), f"local_llm:{model}"
        return "", f"local_llm_empty:{model}"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return "", f"fallback_no_llm ({exc})"


def format_fallback_dossier(topic: str, measured: list[dict[str, Any]], hypotheses: list[dict[str, Any]]) -> str:
    lines = [
        f"# Autodossier: {topic}",
        "",
        "## Measured Evidence",
    ]
    if measured:
        for r in measured:
            lines.append(
                f"- `{r['tidbit_id']}` | `{r['source']}` -> `{r['action']}` -> `{r['destination']}` "
                f"(`{Path(r['entry_label']).name}`)"
            )
    else:
        lines.append("- None matched in `measured` for this query.")

    lines.extend(["", "## Hypotheses Pending Bench"])
    if hypotheses:
        for r in hypotheses:
            lines.append(
                f"- `{r['tidbit_id']}` | `{r['source']}` -> `{r['action']}` -> `{r['destination']}` "
                f"(`{Path(r['entry_label']).name}`)"
            )
    else:
        lines.append("- None matched in `hypothesis_pending_bench` for this query.")

    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Run local AI autodossier synthesis over verified S/A/D FTS5 tidbits.")
    ap.add_argument("--db", type=Path, default=Path("/tmp/sad_tidbits_fts5.sqlite3"))
    ap.add_argument("--topic", type=str, required=True, help="FTS5 query term (e.g. pathway or seal_and_route)")
    ap.add_argument("--measured-limit", type=int, default=8)
    ap.add_argument("--hypothesis-limit", type=int, default=8)
    ap.add_argument("--endpoint", type=str, default="http://127.0.0.1:8080/v1/chat/completions")
    ap.add_argument("--model", type=str, default="qwen2.5-coder-7b")
    ap.add_argument("--out-dir", type=Path, default=Path("/home/jesse/openroot/openroot-dossier/autodossier"))
    ap.add_argument("--ledger", type=Path, default=Path("/home/jesse/openroot/openroot-dossier/autodossier_ledger.jsonl"))
    args = ap.parse_args()

    t0 = time.perf_counter()
    measured = query_by_basis(args.db, args.topic, "measured", args.measured_limit)
    hypotheses = query_by_basis(args.db, args.topic, "hypothesis_pending_bench", args.hypothesis_limit)

    prompt = build_prompt(args.topic, measured, hypotheses)
    content, engine = call_local_llm(args.endpoint, args.model, prompt)
    if not content:
        content = format_fallback_dossier(args.topic, measured, hypotheses)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in args.topic)[:40]
    out_file = args.out_dir / f"{stamp}_{slug}.md"
    out_file.write_text(content, encoding="utf-8")

    dossier_sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    record = {
        "timestamp_utc": stamp,
        "topic": args.topic,
        "db": str(args.db),
        "engine": engine,
        "measured_count": len(measured),
        "hypothesis_pending_bench_count": len(hypotheses),
        "measured_ids": [r["tidbit_id"] for r in measured],
        "hypothesis_ids": [r["tidbit_id"] for r in hypotheses],
        "dossier_path": str(out_file),
        "dossier_sha256": dossier_sha,
        "elapsed_ms": elapsed_ms,
    }
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    with args.ledger.open("a", encoding="utf-8") as lf:
        lf.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
