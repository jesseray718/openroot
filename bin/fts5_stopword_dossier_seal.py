#!/usr/bin/env python3
"""Stop-word filtered FTS5 + BM25 retrieval -> local AI stop-on-answer dossier -> sealed bundle for a15."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pathway_stress_mesh import assemble_bundle, make_entry

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "doing", "done", "for", "from",
    "had", "has", "have", "he", "her", "hers", "him", "his", "how", "i",
    "if", "in", "into", "is", "it", "its", "just", "may", "might", "must",
    "my", "no", "nor", "not", "of", "off", "on", "or", "our", "ours", "out",
    "over", "she", "should", "so", "some", "such", "than", "that", "the",
    "their", "theirs", "them", "then", "there", "these", "they", "this",
    "those", "through", "to", "too", "under", "until", "up", "very", "was",
    "we", "were", "what", "when", "where", "which", "who", "whom", "why",
    "will", "with", "would", "you", "your", "yours",
}


def extract_content_terms(question: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9_./:-]+", question.lower())
    seen: list[str] = []
    for tok in tokens:
        cleaned = tok.strip("._:/-")
        if len(cleaned) < 2 or cleaned in STOP_WORDS:
            continue
        if cleaned not in seen:
            seen.append(cleaned)
    return seen


def build_fts_match_expr(terms: list[str], mode: str) -> str:
    quoted = [f'"{t.replace(chr(34), "")}"' for t in terms if t]
    if not quoted:
        return ""
    joiner = " AND " if mode == "and" else " OR "
    return joiner.join(quoted)


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {str(r[1]) for r in rows}


def retrieve_bm25_dossier(
    db_path: Path,
    question: str,
    match_mode: str,
    limit: int,
    basis: str | None,
) -> tuple[list[str], str, list[dict[str, Any]], float]:
    if not db_path.is_file():
        raise FileNotFoundError(f"SQLite DB not found: {db_path}")

    terms = extract_content_terms(question)
    fts_expr = build_fts_match_expr(terms, match_mode)
    if not fts_expr:
        return terms, "", [], 0.0

    t0 = time.perf_counter()
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    # Support either sad_tidbits / sad_tidbits_fts or generic pod/cell tables with FTS5
    tables = {str(r[0]) for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    if "sad_tidbits" in tables and "sad_tidbits_fts" in tables:
        cols = _table_columns(conn, "sad_tidbits")
        path_expr = "t.path" if "path" in cols else ("t.entry_label" if "entry_label" in cols else "''")
        mtime_expr = "t.mtime" if "mtime" in cols else "''"
        meta_expr = "t.metadata" if "metadata" in cols else "''"
        sha_expr = "t.sha256" if "sha256" in cols else ("t.line_sha256" if "line_sha256" in cols else "''")
        b3_expr = "t.blake3" if "blake3" in cols else "''"
        emb_expr = "t.embedding" if "embedding" in cols else "''"
        basis_expr = "t.epistemic_basis" if "epistemic_basis" in cols else "''"
        content_expr = "t.raw_line" if "raw_line" in cols else ("t.action" if "action" in cols else "''")

        where_parts = ["sad_tidbits_fts MATCH ?"]
        params: list[Any] = [fts_expr]
        if basis and "epistemic_basis" in cols:
            where_parts.append("t.epistemic_basis = ?")
            params.append(basis)

        sql = f"""
            SELECT
                {path_expr} AS file_path,
                {mtime_expr} AS mtime,
                {meta_expr} AS metadata,
                {sha_expr} AS sha256,
                {b3_expr} AS blake3,
                {emb_expr} AS embedding_info,
                {basis_expr} AS epistemic_basis,
                {content_expr} AS content_text,
                bm25(sad_tidbits_fts) AS bm25_score
            FROM sad_tidbits_fts
            JOIN sad_tidbits t ON t.rowid = sad_tidbits_fts.rowid
            WHERE {' AND '.join(where_parts)}
            ORDER BY bm25_score ASC
            LIMIT ?
        """
        params.append(limit)
        rows = conn.execute(sql, params).fetchall()
    else:
        rows = []

    conn.close()
    query_ms = (time.perf_counter() - t0) * 1000.0

    dossier: list[dict[str, Any]] = []
    for idx, r in enumerate(rows, start=1):
        emb_raw = r["embedding_info"]
        if isinstance(emb_raw, (bytes, bytearray)):
            emb_summary = f"bytes:{len(emb_raw)}:sha256:{hashlib.sha256(emb_raw).hexdigest()[:12]}"
        elif emb_raw:
            emb_summary = str(emb_raw)[:120]
        else:
            emb_summary = None

        dossier.append(
            {
                "rank": idx,
                "bm25_score": r["bm25_score"],
                "path": r["file_path"],
                "mtime": r["mtime"],
                "metadata": r["metadata"],
                "sha256": r["sha256"],
                "blake3": r["blake3"],
                "embedding": emb_summary,
                "epistemic_basis": r["epistemic_basis"],
                "text": str(r["content_text"] or "").strip(),
            }
        )

    return terms, fts_expr, dossier, query_ms



def call_llama_pipe(pipe_cmd: str, system_prompt: str, user_prompt: str, timeout_s: float) -> str:
    combined = f"[SYSTEM]\n{system_prompt}\n\n[USER]\n{user_prompt}\n"
    try:
        proc = subprocess.run(
            pipe_cmd,
            shell=True,
            input=combined,
            text=True,
            capture_output=True,
            timeout=timeout_s,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip()
            return f"Local llama pipe failed (rc={proc.returncode}): {err}\nSTOP."
        out = proc.stdout.strip()
        return out if out else "Local llama pipe returned empty output.\nSTOP."
    except (subprocess.TimeoutExpired, OSError) as exc:
        return f"Local llama pipe error ({exc}). Review the ranked dossier below to complete the answer.\nSTOP."

def call_local_ai(endpoint: str, model: str, system_prompt: str, user_prompt: str, timeout_s: float = 60.0) -> str:
    if endpoint.rstrip("/").endswith("/api/chat"):
        body: dict[str, Any] = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
    else:
        body = {
            "model": model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return f"Local AI unreachable ({exc}). Review the ranked dossier below to complete the answer.\nSTOP."

    if isinstance(data.get("message"), dict):
        return str(data["message"].get("content", "")).strip()
    choices = data.get("choices", [])
    if choices and isinstance(choices[0], dict):
        msg = choices[0].get("message", {})
        return str(msg.get("content", "")).strip()
    return "No answer produced.\nSTOP."


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Filter stop words, search FTS5 + BM25, answer with stop rule, and seal a bundle for a15."
    )
    ap.add_argument("--db", type=Path, default=Path("/tmp/sad_tidbits_fts5.sqlite3"))
    ap.add_argument("--question", type=str, required=True)
    ap.add_argument("--mode", type=str, choices=["or", "and"], default="or")
    ap.add_argument("--basis", type=str, default=None, help="Optional epistemic_basis filter")
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--endpoint", type=str, default="http://127.0.0.1:8080/v1/chat/completions")
    ap.add_argument("--model", type=str, default="qwen2.5-coder-7b")
    ap.add_argument("--llama-pipe", type=str, default=None, help="Optional shell pipe command reading prompt on stdin and printing reply on stdout")
    ap.add_argument("--timeout-s", type=float, default=180.0, help="Timeout in seconds for local AI or llama pipe")
    ap.add_argument("--dossier-out", type=Path, default=None)
    ap.add_argument("--bundle-out", type=Path, default=Path("/tmp/answer_dossier_a15.json"))
    ap.add_argument("--ledger", type=Path, default=Path("/home/jesse/openroot/openroot-dossier/answer_seal_ledger.jsonl"))
    args = ap.parse_args()

    terms, fts_expr, dossier, query_ms = retrieve_bm25_dossier(
        db_path=args.db,
        question=args.question,
        match_mode=args.mode,
        limit=args.limit,
        basis=args.basis,
    )

    system_prompt = (
        "Search the relevance-ranked dossier in rank order until you find the complete answer to the question, "
        "cite the source path/hash of the matching record, and then stop immediately. Do not add extra sections."
    )
    user_prompt = (
        f"Question: {args.question}\n"
        f"Filtered FTS5 terms ({args.mode.upper()}): {fts_expr or '[none]'}\n\n"
        "Search the ranked dossier below until you find the complete answer, then stop:\n"
        + json.dumps(dossier, ensure_ascii=False, indent=2)
    )

    if args.llama_pipe:
        answer_text = call_llama_pipe(args.llama_pipe, system_prompt, user_prompt, args.timeout_s)
    else:
        answer_text = call_local_ai(args.endpoint, args.model, system_prompt, user_prompt, timeout_s=args.timeout_s)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dossier_payload = {
        "schema": "openroot.ranked_answer_dossier.v1",
        "timestamp_utc": stamp,
        "origin_host": platform.node(),
        "question": args.question,
        "filtered_terms": terms,
        "fts_match_expr": fts_expr,
        "fts_query_ms": round(query_ms, 3),
        "ranked_hits_count": len(dossier),
        "ranked_dossier": dossier,
        "answer": answer_text,
    }
    dossier_json = json.dumps(dossier_payload, ensure_ascii=False, indent=2)

    if args.dossier_out:
        args.dossier_out.parent.mkdir(parents=True, exist_ok=True)
        args.dossier_out.write_text(dossier_json + "\n", encoding="utf-8")

    # Seal the dossier as a portable JSONL/JSON entry stream so a15 can recompute & verify
    sealed_lines = [
        json.dumps(
            {
                "source": f"fts5_rank_{item['rank']}",
                "action": "answer_dossier_hit",
                "destination": "a15_recompute",
                "epistemic_basis": item.get("epistemic_basis") or "measured",
                "path": item.get("path", ""),
                "mtime": item.get("mtime", ""),
                "sha256": item.get("sha256", ""),
                "blake3": item.get("blake3", ""),
                "embedding": item.get("embedding"),
                "text": item.get("text", ""),
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )
        for item in dossier
    ]
    sealed_lines.append(
        json.dumps(
            {
                "source": "local_ai_stop_answer",
                "action": "complete_answer_stopped",
                "destination": "a15_recompute",
                "epistemic_basis": "measured",
                "question": args.question,
                "answer": answer_text,
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )
    )

    entry = make_entry(f"answer_dossier:{stamp}", "\n".join(sealed_lines) + "\n")
    bundle = assemble_bundle([entry])

    args.bundle_out.parent.mkdir(parents=True, exist_ok=True)
    tmp_bundle = args.bundle_out.with_suffix(args.bundle_out.suffix + f".tmp.{os.getpid()}")
    tmp_bundle.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_bundle, args.bundle_out)

    # Verify locally right after sealing
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(bundle["verifier_code"])
        ver_path = Path(tf.name)
    try:
        ver_proc = subprocess.run([sys.executable, str(ver_path), str(args.bundle_out)], capture_output=True, text=True)
    finally:
        ver_path.unlink(missing_ok=True)

    audit = {
        "timestamp_utc": stamp,
        "question": args.question,
        "filtered_terms": terms,
        "fts_query_ms": round(query_ms, 3),
        "ranked_hits": len(dossier),
        "bundle_out": str(args.bundle_out),
        "bundle_id": bundle["bundle_id"],
        "bundle_merkle_sha256": bundle["bundle_merkle_sha256"],
        "tidbits_merkle_sha256": bundle["tidbits_merkle_sha256"],
        "local_verify_rc": ver_proc.returncode,
        "answer_preview": answer_text[:240],
    }
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    with args.ledger.open("a", encoding="utf-8") as lf:
        lf.write(json.dumps(audit, ensure_ascii=False) + "\n")

    print(json.dumps(audit, indent=2))
    return 0 if ver_proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
