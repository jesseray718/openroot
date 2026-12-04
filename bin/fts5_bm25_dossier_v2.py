#!/usr/bin/env python3
import hashlib, json, os, re, sqlite3, sys, time
from pathlib import Path

STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "on", "and", "or", "is", "are",
    "was", "were", "what", "how", "why", "for", "with", "does", "do", "per",
    "by", "from", "into", "that", "this", "it", "as", "at", "be", "can"
}
PREFER_WEIGHTS = [
    ("/home/jesse/openroot/bin/", 1.5),
    ("/home/jesse/openroot/", 1.3),
    ("cheatsheets", 1.25),
    ("knowledge.pod.sqlite3", 1.2),
]

def digest_b2(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=32).hexdigest()

def extract_terms(question: str) -> list[str]:
    raw = re.findall(r"[A-Za-z0-9_.-]{2,}", question.lower())
    terms = []
    for tok in raw:
        clean = tok.strip(".-_")
        if len(clean) >= 2 and clean not in STOPWORDS and clean not in terms:
            terms.append(clean)
    return terms[:10]

def path_multiplier(pod_path: str) -> float:
    low = pod_path.lower()
    mult = 1.0
    for needle, w in PREFER_WEIGHTS:
        if needle.lower() in low:
            mult *= w
    return mult

def discover_fts5_pods(roots: list[Path]) -> list[Path]:
    found, seen = [], set()
    for root in roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*.sqlite3")):
            rp = str(p.resolve())
            if rp in seen:
                continue
            seen.add(rp)
            try:
                con = sqlite3.connect(f"file:{rp}?mode=ro", uri=True, timeout=2)
                vt = con.execute("SELECT 1 FROM sqlite_master WHERE sql LIKE '%USING fts5%' LIMIT 1").fetchone()
                con.close()
                if vt:
                    found.append(Path(rp))
            except sqlite3.Error:
                continue
    return found

def query_pod_bm25(pod_path: Path, terms: list[str], per_term_limit: int = 40) -> list[dict]:
    hits = []
    con = sqlite3.connect(f"file:{pod_path}?mode=ro", uri=True, timeout=3)
    try:
        fts_tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%USING fts5%'").fetchall()]
        for tname in fts_tables:
            cols = [r[1] for r in con.execute(f"PRAGMA table_info('{tname}')").fetchall()]
            body_col = next((c for c in ("body", "content", "text") if c in cols), None) or next((c for c in cols if c not in ("rowid", "tid", "doc_id", "word")), None)
            if not body_col:
                continue
            id_expr = "tid" if "tid" in cols else "CAST(rowid AS TEXT)"
            for term in terms:
                q_tok = ('word:' if ('word' in cols and body_col != 'word') else '') + '"' + term.replace('"', '') + '"'
                try:
                    sql = f"SELECT {id_expr}, bm25({tname}), substr({body_col}, 1, 900) FROM {tname} WHERE {tname} MATCH ? ORDER BY bm25({tname}) LIMIT ?"
                    for tid, bm_score, snippet in con.execute(sql, (q_tok, per_term_limit)).fetchall():
                        score = max(0.05, -float(bm_score or 0.0)) * path_multiplier(str(pod_path))
                        hits.append({"pod": str(pod_path), "table": tname, "tid": str(tid), "term": term, "bm25_raw": float(bm_score or 0.0), "score": round(score, 6), "snippet": (snippet or "").strip()})
                except sqlite3.Error:
                    continue
    finally:
        con.close()
    return hits

def build_pruned_dossier(question: str, roots: list[Path], max_items: int = 8, max_total_chars: int = 4800) -> dict:
    t0 = time.time()
    terms = extract_terms(question)
    pods = discover_fts5_pods(roots)
    all_hits = []
    for pod in pods:
        all_hits.extend(query_pod_bm25(pod, terms))
    dedup = {}
    for h in all_hits:
        k = f"{h['pod']}::{digest_b2(h['snippet'])}"
        if k not in dedup or h["score"] > dedup[k]["score"]:
            dedup[k] = h
    ranked = sorted(dedup.values(), key=lambda x: (-x["score"], x["pod"], x["tid"]))
    pruned, used = [], 0
    for item in ranked:
        if len(pruned) >= max_items:
            break
        snip = item["snippet"]
        rem = max_total_chars - used
        if rem < 120:
            break
        if len(snip) > rem:
            snip = snip[:rem].rsplit(" ", 1)[0] + " ...[PRUNED]"
        pruned.append({"rank": len(pruned) + 1, "score": item["score"], "bm25_raw": item["bm25_raw"], "pod": item["pod"], "table": item["table"], "tid": item["tid"], "matched_term": item["term"], "snippet_hash_b2": digest_b2(snip), "snippet": snip})
        used += len(snip)
    dossier = {"question": question, "terms": terms, "fts5_pods_scanned": len(pods), "raw_hits": len(all_hits), "dedup_candidates": len(dedup), "pruned_count": len(pruned), "pruned_chars": used, "max_total_chars": max_total_chars, "elapsed_ms": round((time.time() - t0) * 1000.0, 2), "evidence": pruned}
    canonical_payload = json.dumps({k: v for k, v in dossier.items() if k != "dossier_hash_b2"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    dossier["dossier_hash_b2"] = digest_b2(canonical_payload)
    return dossier

if __name__ == "__main__":
    q = " ".join(sys.argv[1:]).strip() or os.environ.get("QPIPE_QUESTION", "")
    if not q:
        sys.exit(2)
    roots = [Path.home() / "pods", Path.home() / "openroot/pods", Path.home() / ".local/state/openroot-fulltext-v2"]
    print(json.dumps(build_pruned_dossier(q, roots), indent=2))
