#!/usr/bin/env python3
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

OPENROOT_DIR = Path.home() / "openroot"
BIN_DIR = OPENROOT_DIR / "bin"
LEDGER_PATH = OPENROOT_DIR / "ledger/query_pathways.jsonl"
RAPL_SCRIPT = Path("/usr/local/bin/rapl_read.sh")

DEFAULT_ROOTS = [
    Path.home() / "pods",
    OPENROOT_DIR / "pods",
    Path.home() / ".local/state/openroot-fulltext-v2",
]

sys.path.insert(0, str(BIN_DIR))
import fts5_bm25_dossier_v2 as dmod
def digest_b2(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=32).hexdigest()


def read_rapl_mj() -> int | None:
    if not RAPL_SCRIPT.exists():
        return None
    try:
        out = subprocess.check_output(["sudo", "-n", str(RAPL_SCRIPT)], stderr=subprocess.DEVNULL, timeout=3)
        return int(out.decode("utf-8").strip())
    except Exception:
        return None


def call_warm_llamacpp(endpoint: str, question: str, dossier: dict, max_tokens: int = 256, timeout: int = 180) -> dict:
    evidence_blocks = []
    for item in dossier.get("evidence", []):
        evidence_blocks.append(
            f"[#{item['rank']} tid={item['tid']} score={item['score']} pod={Path(item['pod']).name}]\n{item['snippet']}"
        )
    context_text = "\n\n".join(evidence_blocks)
    system_prompt = (
        "Answer using ONLY the provided pruned BM25 dossier snippets. "
        "Cite snippet ranks [#n] where applicable. If the evidence is insufficient, say INSUFFICIENT_EVIDENCE."
    )
    user_prompt = f"Question:\n{question}\n\nPruned BM25 Dossier ({dossier.get('dossier_hash_b2', '')[:16]}):\n{context_text}"

    base = endpoint.rstrip("/")
    chat_url = f"{base}/v1/chat/completions"
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.1,
        "stream": False,
    }
    req = urllib.request.Request(
        chat_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        choices = raw.get("choices") or []
        content = ""
        if choices:
            msg = choices[0].get("message") or {}
            content = (msg.get("content") or choices[0].get("text") or "").strip()
        return {
            "ok": True,
            "endpoint": chat_url,
            "model": raw.get("model") or os.environ.get("LLAMA_MODEL", "warm-llamacpp"),
            "answer": content,
            "error": None,
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
        return {
            "ok": False,
            "endpoint": chat_url,
            "model": os.environ.get("LLAMA_MODEL", "warm-llamacpp"),
            "answer": "",
            "error": str(exc),
        }


def append_pathway_block(block: dict, ledger_file: Path = LEDGER_PATH) -> dict:
    ledger_file.parent.mkdir(parents=True, exist_ok=True)
    prev_hash = None
    if ledger_file.exists():
        lines = [ln.strip() for ln in ledger_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            last = json.loads(lines[-1])
            prev_hash = last.get("ph")

    record = dict(block)
    record["hash_algo"] = "blake2b-256"
    record["prev"] = prev_hash
    canonical = json.dumps({k: v for k, v in record.items() if k != "ph"}, sort_keys=True, separators=(",", ":"))
    record["ph"] = digest_b2(canonical)

    with ledger_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def run_loop(question: str, endpoint: str | None = None, min_score: float = 0.0) -> dict:
    t0 = time.time()
    rapl_start = read_rapl_mj()

    # Step 1: Deterministic read-only FTS5 + BM25 rerank + prune BEFORE any LLM call
    dossier = dmod.build_pruned_dossier(question, DEFAULT_ROOTS)
    pruned_count = int(dossier.get("pruned_count", 0))
    top_score = float(dossier["evidence"][0]["score"]) if pruned_count > 0 else 0.0

    llm_endpoint = endpoint or os.environ.get("LLAMA_ENDPOINT", "http://127.0.0.1:8080")
    llm_called = False
    llm_result = {
        "ok": False,
        "endpoint": llm_endpoint,
        "model": os.environ.get("LLAMA_MODEL", "warm-llamacpp"),
        "answer": "",
        "error": None,
    }

    # Step 2: Hard zero-LLM gate unless pruned_count > 0 and top score clears min_score
    if pruned_count > 0 and top_score >= min_score:
        llm_called = True
        llm_result = call_warm_llamacpp(llm_endpoint, question, dossier)
        status = "ANSWERED" if llm_result["ok"] and llm_result["answer"] else "LLM_ERROR"
        if status == "ANSWERED" and "insufficient" in (llm_result["answer"] or "").lower():
            status = "ABSTAIN_MODEL_INSUFFICIENT"
        answer_text = llm_result["answer"] or f"ABSTAIN_LLM_ERROR: {llm_result['error']}"
    else:
        status = "ABSTAIN_NO_PRUNED_EVIDENCE"
        answer_text = "ABSTAIN_NO_PRUNED_EVIDENCE: zero pruned BM25 snippets met gate criteria; LLM was not called."

    rapl_end = read_rapl_mj()
    delta_mj = (rapl_end - rapl_start) if (rapl_start is not None and rapl_end is not None) else None
    elapsed_s = round(time.time() - t0, 3)

    evidence_hashes = [e["snippet_hash_b2"] for e in dossier.get("evidence", [])]
    block = {
        "id": f"path-{int(time.time())}",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "node_id": os.environ.get("NODE_ID", "optiplex3060"),
        "type": "dossier_pathway",
        "status": status,
        "llm_called": llm_called,
        "endpoint": llm_result["endpoint"],
        "model": llm_result["model"],
        "question": question,
        "question_hash_b2": digest_b2(question),
        "dossier_hash_b2": dossier["dossier_hash_b2"],
        "pruned_count": pruned_count,
        "pruned_chars": dossier["pruned_chars"],
        "evidence_hashes_b2": evidence_hashes,
        "answer": answer_text,
        "answer_hash_b2": digest_b2(answer_text),
        "elapsed_seconds": elapsed_s,
        "delta_mj": delta_mj,
    }
    sealed = append_pathway_block(block)
    return {
        "sealed_pathway": sealed,
        "dossier_summary": {
            "terms": dossier["terms"],
            "fts5_pods_scanned": dossier["fts5_pods_scanned"],
            "raw_hits": dossier["raw_hits"],
            "dedup_candidates": dossier["dedup_candidates"],
            "pruned_count": pruned_count,
            "pruned_chars": dossier["pruned_chars"],
            "dossier_hash_b2": dossier["dossier_hash_b2"],
        },
    }


if __name__ == "__main__":
    _args = sys.argv[1:]
    if _args and _args[0] in ("--query", "-q"):
        _args = _args[1:]
    q_arg = " ".join(_args).strip() or os.environ.get("QPIPE_QUESTION", "").strip()
    if not q_arg:
        print("Usage: llama_dossier_runner.py <question>", file=sys.stderr)
        sys.exit(2)
    ep = os.environ.get("LLAMA_ENDPOINT")
    ms = float(os.environ.get("MIN_BM25_SCORE", "0.0"))
    print(json.dumps(run_loop(q_arg, endpoint=ep, min_score=ms), indent=2))
