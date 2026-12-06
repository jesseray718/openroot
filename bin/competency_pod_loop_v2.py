#!/usr/bin/env python3
"""
Competency Pod & Autodossier/FTS5/LLM Loop (v2)
- Indexes every word from questions alongside paired cell data in SQLite3 FTS5
- Preserves premises, deductive/theoretical derivations, and bench hypotheses
- Runs local llama.cpp inference first (qwen2.5-coder-7b on :8080), with optional cloud pass
- Appends blake2b-256 hash-chained receipts to max_leverage_ledger.jsonl
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

VAULT_ENV = Path.home() / ".config" / "openroot" / "keys.env"
DEFAULT_POD_DB = Path.home() / "openroot" / "state" / "competency_pod" / "aerocement_commons_v1.sqlite"
DEFAULT_QUESTIONS = Path.home() / "openroot" / "state" / "competency_pod" / "questions.jsonl"
DEFAULT_DOSSIER_OUT = Path.home() / "openroot" / "state" / "competency_pod" / "dossier_out.jsonl"
DEFAULT_LEDGER = Path.home() / "openroot" / "state" / "max_leverage" / "max_leverage_ledger.jsonl"

VALID_BASES = {
    "measured",
    "given_premise",
    "deductive_inference",
    "theoretical_model",
    "design_claim",
    "hypothesis_pending_bench",
    "UNVERIFIED",
}

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "how", "in", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "why", "with"
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blake2b_hex(data: bytes) -> str:
    return hashlib.blake2b(data, digest_size=32).hexdigest()


def canonical_bytes(obj: Dict[str, Any]) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def load_vault_env() -> Dict[str, str]:
    env = dict(os.environ)
    if VAULT_ENV.exists():
        for raw in VAULT_ENV.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and ((v[0] == v[-1] == "'") or (v[0] == v[-1] == '"')):
                v = v[1:-1]
            env.setdefault(k.strip(), v)
    return env


def tokenize_all_words(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z0-9_./:-]+", text.lower())
    seen = set()
    out: List[str] = []
    for t in tokens:
        clean = t.strip("._:-/")
        if len(clean) >= 2 and clean not in STOPWORDS and clean not in seen:
            seen.add(clean)
            out.append(clean)
    return out


def init_pod_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=NORMAL;

        CREATE TABLE IF NOT EXISTS cells (
            cell_id TEXT PRIMARY KEY,
            wave TEXT NOT NULL,
            topic_plane TEXT NOT NULL,
            question_text TEXT NOT NULL,
            question_tokens TEXT NOT NULL,
            subject_tags TEXT NOT NULL,
            basis TEXT NOT NULL,
            content TEXT NOT NULL,
            source_ref TEXT NOT NULL,
            created_utc TEXT NOT NULL
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS cells_fts USING fts5(
            cell_id UNINDEXED,
            wave,
            topic_plane,
            question_text,
            question_tokens,
            subject_tags,
            basis,
            content,
            source_ref,
            tokenize='porter unicode61'
        );
        """
    )
    conn.commit()
    return conn


def upsert_cell(
    conn: sqlite3.Connection,
    *,
    wave: str,
    topic_plane: str,
    question_text: str,
    subject_tags: List[str],
    basis: str,
    content: str,
    source_ref: str,
) -> str:
    norm_basis = basis.strip() if basis.strip() in VALID_BASES else "UNVERIFIED"
    q_tokens = " ".join(tokenize_all_words(question_text))
    tags_str = " ".join(subject_tags)
    core = {
        "wave": wave,
        "topic_plane": topic_plane,
        "question_text": question_text.strip(),
        "question_tokens": q_tokens,
        "subject_tags": tags_str,
        "basis": norm_basis,
        "content": content.strip(),
        "source_ref": source_ref.strip(),
    }
    cell_id = blake2b_hex(canonical_bytes(core))[:24]
    exists = conn.execute("SELECT 1 FROM cells WHERE cell_id = ?", (cell_id,)).fetchone()
    if exists:
        return cell_id

    now = utc_now()
    conn.execute(
        """
        INSERT INTO cells (
            cell_id, wave, topic_plane, question_text, question_tokens,
            subject_tags, basis, content, source_ref, created_utc
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            cell_id, wave, topic_plane, core["question_text"], q_tokens,
            tags_str, norm_basis, core["content"], core["source_ref"], now
        ),
    )
    conn.execute(
        """
        INSERT INTO cells_fts (
            cell_id, wave, topic_plane, question_text, question_tokens,
            subject_tags, basis, content, source_ref
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            cell_id, wave, topic_plane, core["question_text"], q_tokens,
            tags_str, norm_basis, core["content"], core["source_ref"]
        ),
    )
    conn.commit()
    return cell_id


def retrieve_all_word_evidence(
    conn: sqlite3.Connection,
    question_text: str,
    top_k: int = 8,
    max_chars: int = 4400,
) -> Tuple[List[str], List[Dict[str, Any]], str]:
    terms = tokenize_all_words(question_text)
    if not terms:
        return [], [], ""

    fts_expr = " OR ".join(f'"{t.replace(chr(34), "")}"' for t in terms)
    rows = conn.execute(
        """
        SELECT
            c.cell_id, c.wave, c.topic_plane, c.question_text, c.question_tokens,
            c.subject_tags, c.basis, c.content, c.source_ref,
            bm25(cells_fts) AS rank_score
        FROM cells_fts
        JOIN cells c ON c.cell_id = cells_fts.cell_id
        WHERE cells_fts MATCH ?
        ORDER BY rank_score ASC
        LIMIT ?
        """,
        (fts_expr, top_k),
    ).fetchall()

    hits: List[Dict[str, Any]] = []
    packet_lines: List[str] = []
    used_chars = 0

    for r in rows:
        item = dict(r)
        block = (
            f"[CELL {item['cell_id']} | basis={item['basis']} | plane={item['topic_plane']}]\n"
            f"Q_ORIGIN: {item['question_text']}\n"
            f"Q_WORDS: {item['question_tokens']}\n"
            f"DATA: {item['content']}\n"
            f"REF: {item['source_ref']}\n"
        )
        if used_chars + len(block) > max_chars and packet_lines:
            break
        packet_lines.append(block)
        hits.append(item)
        used_chars += len(block)

    return terms, hits, "\n---\n".join(packet_lines)


def detect_local_model(local_url: str, fallback_model: str) -> str:
    models_url = re.sub(r"/v1/chat/completions/?$", "/v1/models", local_url.strip())
    try:
        with urllib.request.urlopen(models_url, timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        entries = data.get("models") or data.get("data") or []
        if entries and isinstance(entries[0], dict):
            mid = str(entries[0].get("id") or entries[0].get("model") or "").strip()
            if mid:
                return mid
    except Exception:
        pass
    return fallback_model


def call_openai_compatible(
    url: str,
    model: str,
    prompt: str,
    api_key: str = "",
    max_tokens: int = 900,
    timeout: int = 30,
) -> Optional[str]:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are the OpenRoot Autodossier engine. Ground answers in the EVIDENCE PACKET "
                    "and explicit logical/physical reasoning. Deductive steps (such as equivalence, "
                    "substitution, or conservation laws) are valid when premises and conditions are "
                    "stated clearly, without inventing empirical measurements. Separate claims by basis "
                    "(measured, given_premise, deductive_inference, theoretical_model, design_claim, "
                    "hypothesis_pending_bench, UNVERIFIED)."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        choices = data.get("choices") or []
        if choices:
            msg = choices[0].get("message") or {}
            content = str(msg.get("content") or "").strip()
            if content:
                return content
    except Exception:
        return None
    return None


def synthesize_dossier(
    question_text: str,
    evidence_packet: str,
    hits_count: int,
    env: Dict[str, str],
    local_url: str,
    local_model: str,
    allow_cloud_pass: bool,
    skip_local: bool = False,
    max_tokens: int = 900,
) -> Tuple[str, str]:
    prompt = (
        f"QUESTION:\n{question_text}\n\n"
        f"EVIDENCE PACKET ({hits_count} FTS5 cells matched):\n"
        f"{evidence_packet if evidence_packet else '[NO MATCHING CELLS YET — MARK EMPIRICAL CLAIMS UNVERIFIED]'}\n\n"
        "Return concise structured sections:\n"
        "1. Premises & Cited Cells (list cell IDs and basis tags)\n"
        "2. Logical / Theoretical Derivation (show step-by-step reasoning and required boundary/equivalence conditions)\n"
        "3. Bench Checks & Missing Data (what empirical measurement or test closes remaining gaps)\n"
        "4. Next 2 FTS5 Probe Questions"
    )

    if not skip_local:
        resolved_model = detect_local_model(local_url, local_model)
        local_ans = call_openai_compatible(
            local_url, resolved_model, prompt, max_tokens=max_tokens, timeout=30
        )
        if local_ans:
            return local_ans, f"local:{resolved_model}"

    or_key = env.get("OPENROUTER_API_KEY", "").strip()
    if allow_cloud_pass and or_key and or_key != "sk-or-v1-your-real-key":
        raw_chain = env.get("OPENROUTER_MODEL_CHAIN", "openrouter/free")
        candidates = [
            m.strip() for m in raw_chain.split(",")
            if m.strip() and "lyria" not in m.lower()
        ]
        for mid in candidates[:4]:
            ans = call_openai_compatible(
                "https://openrouter.ai/api/v1/chat/completions",
                mid,
                prompt,
                api_key=or_key,
                max_tokens=max_tokens,
                timeout=12,
            )
            if ans:
                return ans, f"openrouter:{mid}"

    fallback = (
        f"[OFFLINE_EVIDENCE_ONLY] Matched {hits_count} FTS5 cells for question.\n"
        f"{evidence_packet if evidence_packet else 'No cells matched; ingest seed notes or bench logs first.'}"
    )
    return fallback, "offline:fts5_packet_only"


def append_leverage_receipt(ledger_path: Path, summary: Dict[str, Any]) -> str:
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    prev_hash: Optional[str] = None
    if ledger_path.exists():
        lines = [ln for ln in ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            try:
                prev_hash = json.loads(lines[-1]).get("ph")
            except Exception:
                prev_hash = None

    rec: Dict[str, Any] = {
        "ts_utc": utc_now(),
        "node_id": os.uname().nodename if hasattr(os, "uname") else "node",
        "type": "competency_pod_pass",
        **summary,
        "prev": prev_hash,
        "algo": "blake2b-256",
    }
    payload = json.dumps({k: v for k, v in rec.items() if k != "ph"}, sort_keys=True).encode("utf-8")
    rec["ph"] = blake2b_hex(payload)
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec["ph"]


def seed_initial_cells(conn: sqlite3.Connection) -> int:
    seeds = [
        (
            "WaveA", "subject",
            "What are the target metrics, mix components, and porosity trade-offs for open-cell aerated GFRC?",
            ["aerocement", "gfrc", "porosity", "foam", "thermal", "structural"],
            "design_claim",
            "Open-cell aerated GFRC balances structural skin continuity with interconnected pore channels "
            "for convective/evaporative heat exchange; compressive strength vs. open-pore permeability "
            "requires per-batch density and water-cement ratio bench logging.",
            "aerocement://specs/open_cell_gfrc_v1"
        ),
        (
            "WaveA", "subject",
            "Where is black locust used structurally or as a thermal/moisture interface, and what constraints apply?",
            ["black_locust", "robinia", "timber", "moisture", "fasteners", "thermal_break"],
            "design_claim",
            "Black locust (Robinia pseudoacacia) provides rot-resistant structural framing and low-conductivity "
            "thermal breaks at wet-zone interfaces; pre-drilling and stainless/coated fasteners prevent splitting "
            "and tannin corrosion.",
            "aerocement://specs/black_locust_interface_v1"
        ),
        (
            "WaveA", "subject",
            "How does the wet labyrinth thermal siphon move heat and what boundaries or failure modes apply?",
            ["wet_labyrinth", "thermal_siphon", "evaporation", "airflow", "condensation", "cooling"],
            "hypothesis_pending_bench",
            "The wet labyrinth couples capillary-wetted open-cell surfaces with tortuous air channels so latent "
            "evaporative cooling drives buoyancy-assisted airflow; primary risks are mineral scaling, dry-out "
            "zones, and stagnant humidity pockets requiring delta-T and RH sensor verification.",
            "aerocement://specs/wet_labyrinth_siphon_v1"
        ),
        (
            "WaveA", "subject",
            "How does the Stirling or passive solar cooling element couple to the thermal mass and what is measured?",
            ["stirling", "passive_solar", "activated_carbon", "thermal_mass", "delta_t"],
            "hypothesis_pending_bench",
            "Passive solar heating and thermal mass gradients provide the temperature differential across the "
            "Stirling displacer/heat-exchanger interface; continuous watt-output and delta-T curves remain "
            "hypothesis_pending_bench until logged on instrumented test runs.",
            "aerocement://specs/stirling_passive_coupling_v1"
        ),
        (
            "WaveB", "forming_system",
            "How does SQLite3 FTS5 store all words from questions alongside associated cell data for compounding recall?",
            ["sqlite3", "fts5", "bm25", "question_tokens", "autodossier", "pod"],
            "measured",
            "Each cell stores question_text, deduplicated question_tokens, subject_tags, basis, and content inside "
            "a porter-unicode61 FTS5 table so querying any question word retrieves both the originating question "
            "and its paired evidence payload via BM25 ranking.",
            "openroot://bin/competency_pod_loop_v2.py"
        ),
    ]
    added = 0
    for wave, plane, q, tags, basis, content, ref in seeds:
        upsert_cell(
            conn, wave=wave, topic_plane=plane, question_text=q,
            subject_tags=tags, basis=basis, content=content, source_ref=ref
        )
        added += 1
    return added


def main() -> int:
    p = argparse.ArgumentParser(description="Run Competency Pod FTS5 + Autodossier Loop (v2)")
    p.add_argument("--db", type=Path, default=DEFAULT_POD_DB)
    p.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    p.add_argument("--out", type=Path, default=DEFAULT_DOSSIER_OUT)
    p.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    p.add_argument("--seed-defaults", action="store_true", help="Seed baseline Wave A/B cells if missing")
    p.add_argument("--wave", default="", help="Optional filter: WaveA, WaveB, or WaveC")
    p.add_argument("--local-url", default="http://127.0.0.1:8080/v1/chat/completions")
    p.add_argument("--local-model", default="qwen2.5-coder-7b")
    p.add_argument("--skip-local", action="store_true", help="Skip local endpoint probe")
    p.add_argument("--cloud-fallback", action="store_true", help="Use OPENROUTER_MODEL_CHAIN if local fails")
    p.add_argument("--max-tokens", type=int, default=900)
    p.add_argument("--crystallize", action="store_true", help="Store non-offline dossier drafts back as cells")
    p.add_argument(
        "--crystallize-basis",
        default="deductive_inference",
        choices=sorted(VALID_BASES),
        help="Basis assigned when crystallizing model synthesis",
    )
    args = p.parse_args()

    env = load_vault_env()
    conn = init_pod_db(args.db)

    if args.seed_defaults:
        seed_initial_cells(conn)

    if not args.questions.exists():
        print(json.dumps({"ok": False, "error": f"Missing questions file: {args.questions}"}))
        return 1

    questions = [
        json.loads(ln) for ln in args.questions.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    if args.wave:
        questions = [q for q in questions if q.get("wave", "").lower() == args.wave.lower()]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    processed = 0
    total_hits = 0
    crystallized = 0

    for item in questions:
        qid = item.get("qid") or f"q_{processed+1}"
        wave = item.get("wave") or "WaveA"
        plane = item.get("topic_plane") or "subject"
        q_text = item["question"]

        t0 = time.perf_counter()
        terms, hits, packet = retrieve_all_word_evidence(conn, q_text, top_k=8, max_chars=4400)
        answer, provider = synthesize_dossier(
            q_text,
            packet,
            len(hits),
            env,
            args.local_url,
            args.local_model,
            args.cloud_fallback,
            skip_local=args.skip_local,
            max_tokens=args.max_tokens,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        new_cell_id: Optional[str] = None
        if args.crystallize and not provider.startswith("offline:"):
            new_cell_id = upsert_cell(
                conn,
                wave=wave,
                topic_plane=plane,
                question_text=q_text,
                subject_tags=terms[:10] + ["dossier_synthesis", args.crystallize_basis],
                basis=args.crystallize_basis,
                content=answer,
                source_ref=f"dossier://{qid}@{provider}",
            )
            crystallized += 1

        record = {
            "ts_utc": utc_now(),
            "qid": qid,
            "wave": wave,
            "topic_plane": plane,
            "question": q_text,
            "matched_terms": terms,
            "fts_hits": len(hits),
            "cited_cell_ids": [h["cell_id"] for h in hits],
            "provider": provider,
            "crystallized_basis": args.crystallize_basis if new_cell_id else None,
            "crystallized_cell_id": new_cell_id,
            "elapsed_ms": elapsed_ms,
            "dossier": answer,
        }
        with open(args.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        processed += 1
        total_hits += len(hits)

    ph = append_leverage_receipt(
        args.ledger,
        {
            "pod_db": str(args.db),
            "wave_filter": args.wave or "ALL",
            "questions_processed": processed,
            "total_fts_hits": total_hits,
            "crystallized_cells": crystallized,
            "crystallized_basis": args.crystallize_basis,
            "basis": "measured",
        },
    )

    print(
        json.dumps(
            {
                "ok": True,
                "pod_db": str(args.db),
                "questions_processed": processed,
                "total_fts_hits": total_hits,
                "crystallized_cells": crystallized,
                "crystallized_basis": args.crystallize_basis,
                "dossier_out": str(args.out),
                "ledger_head_ph": ph,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
