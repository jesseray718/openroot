#!/usr/bin/env bash
set -euo pipefail

DB_PATH="${1:-${PACKET_DB:-$HOME/openroot/pods/golden/golden_sealed_precompiled_packets.sqlite3}}"
QUERY="${2:-blake2b OR zirconia OR qwen}"
LIMIT="${3:-10}"
OUT_DIR="${4:-$HOME/openroot/workareas/graded_v3_runs}"
BENCH_QUERIES_FILE="${5:-}"

mkdir -p "$OUT_DIR"
RUN_STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_JSON="$OUT_DIR/graded_v3_${RUN_STAMP}.json"
BENCH_JSON="$OUT_DIR/graded_v3_bench_${RUN_STAMP}.json"

python3 - "$DB_PATH" "$QUERY" "$LIMIT" "$OUT_JSON" "$BENCH_JSON" "$BENCH_QUERIES_FILE" <<'OC_QUERY_AND_BENCH_PY'
import json
import re
import sqlite3
import sys
from pathlib import Path

db_path, query, limit_s, out_json, bench_json, bench_file = sys.argv[1:7]
k = max(1, int(limit_s))

def sanitize_fts(q: str) -> str:
    tokens = re.findall(r"\b(?:AND|OR|NOT|NEAR)\b|[A-Za-z0-9_.*-]+", q)
    cleaned = [re.sub(r"[^A-Za-z0-9_.*-]", "", t) for t in tokens]
    cleaned = [t for t in cleaned if t]
    if not cleaned:
        fallback_words = re.findall(r"[A-Za-z0-9_]+", q)
        return " OR ".join(fallback_words[:6]) or "openroot"
    return " ".join(cleaned)

def query_terms(q: str) -> list[str]:
    raw = re.findall(r"[A-Za-z0-9_.-]+", q.lower())
    ops = {"and", "or", "not", "near"}
    terms = [t for t in raw if t not in ops and len(t) >= 2]
    return list(dict.fromkeys(terms)) or [q.strip().lower()]

def run_tier(con: sqlite3.Connection, table: str, fts_q: str, limit_n: int) -> list[dict]:
    if table == "packets_fts":
        sql = """
            SELECT keyword, filepath, bm25(packets_fts) AS score, text
            FROM packets_fts
            WHERE packets_fts MATCH ?
            ORDER BY bm25(packets_fts)
            LIMIT ?
        """
    else:
        sql = """
            SELECT keyword, '' AS filepath, bm25(cells_fts) AS score, text
            FROM cells_fts
            WHERE cells_fts MATCH ?
            ORDER BY bm25(cells_fts)
            LIMIT ?
        """
    try:
        cur = con.execute(sql, (fts_q, limit_n))
        return [
            {
                "keyword": r[0] or "",
                "filepath": r[1] or "",
                "bm25": r[2],
                "text": r[3] or "",
            }
            for r in cur.fetchall()
        ]
    except sqlite3.OperationalError:
        return []

def score_tier_hits(q: str, hits: list[dict], top_k: int) -> dict:
    terms = query_terms(q)
    top_hits = hits[:top_k]
    reciprocal_rank = 0.0
    matched_terms = set()

    for rank_idx, item in enumerate(top_hits, start=1):
        haystack = f"{item['keyword']} {item['filepath']} {item['text']}".lower()
        row_matches = {t for t in terms if t in haystack}
        if row_matches and reciprocal_rank == 0.0:
            reciprocal_rank = 1.0 / rank_idx
        matched_terms.update(row_matches)

    recall_at_k = len(matched_terms) / max(len(terms), 1)
    return {
        "mrr_at_k": round(reciprocal_rank, 6),
        "recall_at_k": round(recall_at_k, 6),
        "hit_count": len(top_hits),
        "matched_terms": sorted(matched_terms),
        "total_terms": len(terms),
    }

resolved_db = Path(db_path).resolve()
con = sqlite3.connect(f"file:{resolved_db}?mode=ro", uri=True)

# 1. Primary two-level execution: packets_fts first, fallback to cells_fts
fts_q = sanitize_fts(query)
packet_hits = run_tier(con, "packets_fts", fts_q, k)
cell_hits = run_tier(con, "cells_fts", fts_q, k)

if packet_hits:
    tier_used = "packets_fts"
    fallback_used = False
    chosen_hits = packet_hits
else:
    tier_used = "cells_fts"
    fallback_used = True
    chosen_hits = cell_hits

payload = {
    "db_path": str(resolved_db),
    "raw_query": query,
    "fts_query": fts_q,
    "k": k,
    "tier_used": tier_used,
    "fallback_used": fallback_used,
    "result_count": len(chosen_hits),
    "results": [
        {
            "keyword": h["keyword"],
            "filepath": h["filepath"],
            "bm25": h["bm25"],
            "snippet": h["text"][:400],
        }
        for h in chosen_hits
    ],
}
Path(out_json).write_text(json.dumps(payload, indent=2) + "\n")

# 2. Benchmark MRR@K and Recall@K across packets_fts vs cells_fts fallback
default_queries = [
    query,
    "blake2b OR zirconia OR qwen",
    "aerocement OR cooling OR stirling",
    "permaculture OR seed OR soil",
    "openroot OR ledger OR blake3",
]

bench_list = []
if bench_file and Path(bench_file).is_file():
    for line in Path(bench_file).read_text().splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            bench_list.append(s)

if not bench_list:
    seen_q = set()
    for q_item in default_queries:
        norm = q_item.strip()
        if norm and norm.lower() not in seen_q:
            seen_q.add(norm.lower())
            bench_list.append(norm)

per_query = []
pkt_mrr_sum = 0.0
pkt_rec_sum = 0.0
cell_mrr_sum = 0.0
cell_rec_sum = 0.0

for bq in bench_list:
    bq_fts = sanitize_fts(bq)
    p_rows = run_tier(con, "packets_fts", bq_fts, k)
    c_rows = run_tier(con, "cells_fts", bq_fts, k)
    p_metrics = score_tier_hits(bq, p_rows, k)
    c_metrics = score_tier_hits(bq, c_rows, k)

    pkt_mrr_sum += p_metrics["mrr_at_k"]
    pkt_rec_sum += p_metrics["recall_at_k"]
    cell_mrr_sum += c_metrics["mrr_at_k"]
    cell_rec_sum += c_metrics["recall_at_k"]

    per_query.append({
        "query": bq,
        "fts_query": bq_fts,
        "packets_fts": p_metrics,
        "cells_fts_fallback": c_metrics,
        "delta_mrr": round(p_metrics["mrr_at_k"] - c_metrics["mrr_at_k"], 6),
        "delta_recall": round(p_metrics["recall_at_k"] - c_metrics["recall_at_k"], 6),
    })

con.close()

n_q = max(len(per_query), 1)
pkt_mrr_mean = round(pkt_mrr_sum / n_q, 6)
pkt_rec_mean = round(pkt_rec_sum / n_q, 6)
cell_mrr_mean = round(cell_mrr_sum / n_q, 6)
cell_rec_mean = round(cell_rec_sum / n_q, 6)

bench_report = {
    "db_path": str(resolved_db),
    "k": k,
    "query_count": len(per_query),
    "summary": {
        "packets_fts": {
            "mrr_at_k": pkt_mrr_mean,
            "recall_at_k": pkt_rec_mean,
        },
        "cells_fts_fallback": {
            "mrr_at_k": cell_mrr_mean,
            "recall_at_k": cell_rec_mean,
        },
        "comparison": {
            "mrr_delta_packets_minus_cells": round(pkt_mrr_mean - cell_mrr_mean, 6),
            "recall_delta_packets_minus_cells": round(pkt_rec_mean - cell_rec_mean, 6),
        },
    },
    "queries": per_query,
}

Path(bench_json).write_text(json.dumps(bench_report, indent=2) + "\n")

print(json.dumps({
    "tier_used": tier_used,
    "fallback_used": fallback_used,
    "result_count": len(chosen_hits),
    "out_json": out_json,
    "bench_json": bench_json,
    "packets_fts_mrr_at_k": pkt_mrr_mean,
    "packets_fts_recall_at_k": pkt_rec_mean,
    "cells_fts_mrr_at_k": cell_mrr_mean,
    "cells_fts_recall_at_k": cell_rec_mean,
}))
OC_QUERY_AND_BENCH_PY
