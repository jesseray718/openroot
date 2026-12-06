#!/usr/bin/env python3
import hashlib, json, math, re, time
from collections import Counter
from typing import Any, Callable, Dict, List, Tuple

class PathwayCache:
    def __init__(self):
        self.store: Dict[str, Any] = {}
        self.hits = 0
        self.misses = 0

    def _key(self, namespace: str, payload: Any) -> str:
        raw = f"{namespace}:{json.dumps(payload, sort_keys=True)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def get_or_compute(self, namespace: str, payload: Any, compute_fn: Callable[[], Any]) -> Tuple[Any, bool]:
        k = self._key(namespace, payload)
        if k in self.store:
            self.hits += 1
            return self.store[k], True
        self.misses += 1
        result = compute_fn()
        self.store[k] = result
        return result, False

class BM25Retriever:
    def __init__(self, corpus: List[Dict[str, str]], k1: float = 1.5, b: float = 0.75):
        self.corpus = corpus
        self.k1 = k1
        self.b = b
        self.doc_freqs: Counter = Counter()
        self.doc_len: List[int] = []
        self.tokenized_docs: List[List[str]] = []
        self.avgdl: float = 0.0
        self._index()

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"\b[a-z0-9_]+\b", text.lower())

    def _index(self):
        total_len = 0
        for doc in self.corpus:
            tokens = self._tokenize(f"{doc['title']} {doc['content']}")
            self.tokenized_docs.append(tokens)
            length = len(tokens)
            self.doc_len.append(length)
            total_len += length
            for token in set(tokens):
                self.doc_freqs[token] += 1
        self.avgdl = total_len / max(len(self.corpus), 1)

    def score(self, query: str) -> List[Tuple[Dict[str, str], float]]:
        q_tokens = self._tokenize(query)
        N = len(self.corpus)
        scores = []
        for idx, doc_tokens in enumerate(self.tokenized_docs):
            doc_score = 0.0
            term_counts = Counter(doc_tokens)
            dl = self.doc_len[idx]
            for qt in q_tokens:
                if qt not in term_counts:
                    continue
                df = self.doc_freqs[qt]
                idf = math.log(1 + (N - df + 0.5) / (df + 0.5))
                tf = term_counts[qt]
                denom = tf + self.k1 * (1 - self.b + self.b * (dl / self.avgdl))
                doc_score += idf * ((tf * (self.k1 + 1)) / denom)
            scores.append((self.corpus[idx], round(doc_score, 4)))
        return sorted(scores, key=lambda x: x[1], reverse=True)

class TuringTidbit:
    def __init__(self, name: str, rule_fn: Callable[[Dict[str, Any]], float]):
        self.name = name
        self.rule_fn = rule_fn
    def evaluate(self, state: Dict[str, Any]) -> float:
        return max(0.0, min(1.0, self.rule_fn(state)))

def build_turing_tidbits() -> List[TuringTidbit]:
    return [
        TuringTidbit("tidbit_local_autonomy", lambda s: 1.0 if any(k in s["content"].lower() for k in ["offline", "local", "zero-dependency", "sandbox"]) else 0.3),
        TuringTidbit("tidbit_synergy_coupling", lambda s: 1.0 if any(k in s["content"].lower() for k in ["synergy", "agape", "node", "compounding", "mesh"]) else 0.2),
        TuringTidbit("tidbit_deterministic_state", lambda s: 0.95 if any(k in s["content"].lower() for k in ["hash", "cache", "turing", "state", "gate"]) else 0.4),
    ]

class AgapeSynergeticCalculus:
    def __init__(self, alpha: float = 0.42):
        self.alpha = alpha
    def compute_synergy(self, bm25_score: float, tidbit_scores: Dict[str, float], active_nodes: int = 12) -> Dict[str, float]:
        base_potential = bm25_score
        coherence_index = sum(tidbit_scores.values()) / max(len(tidbit_scores), 1)
        synergy_multiplier = 1.0 + (self.alpha * math.log1p(active_nodes) * coherence_index)
        compounded_score = base_potential * synergy_multiplier
        return {
            "base_bm25": round(base_potential, 4),
            "coherence_index": round(coherence_index, 4),
            "synergy_multiplier": round(synergy_multiplier, 4),
            "agape_compounded_score": round(compounded_score, 4),
        }

class TinyModelLoop:
    def __init__(self, cache: PathwayCache, tidbits: List[TuringTidbit], calculus: AgapeSynergeticCalculus):
        self.cache = cache
        self.tidbits = tidbits
        self.calculus = calculus

    def _tiny_inference_step(self, query: str, candidate: Dict[str, str], bm25_score: float) -> Dict[str, Any]:
        time.sleep(0.01)
        t_scores = {tb.name: tb.evaluate(candidate) for tb in self.tidbits}
        synergy_metrics = self.calculus.compute_synergy(bm25_score, t_scores, active_nodes=64)
        q_terms = set(re.findall(r"\b[a-z0-9_]+\b", query.lower()))
        d_terms = set(re.findall(r"\b[a-z0-9_]+\b", candidate["content"].lower()))
        overlap_ratio = len(q_terms & d_terms) / max(len(q_terms), 1)
        final_rank_score = round(synergy_metrics["agape_compounded_score"] * (1.0 + overlap_ratio), 4)
        return {
            "doc_id": candidate["id"],
            "title": candidate["title"],
            "final_rank_score": final_rank_score,
            "tidbits": t_scores,
            "calculus": synergy_metrics,
            "overlap_ratio": round(overlap_ratio, 4),
        }

    def run_loop(self, query: str, bm25_results: List[Tuple[Dict[str, str], float]], passes: int = 2) -> List[Dict[str, Any]]:
        ranked_dossier = []
        for pass_idx in range(1, passes + 1):
            current_pass = []
            for doc, b_score in bm25_results:
                if b_score <= 0.0:
                    continue
                payload = {"query": query, "doc_id": doc["id"], "pass": pass_idx, "b_score": b_score}
                result, from_cache = self.cache.get_or_compute(
                    "tiny_rerank", payload, lambda d=doc, s=b_score: self._tiny_inference_step(query, d, s)
                )
                result["cached_pathway"] = from_cache
                result["pass"] = pass_idx
                current_pass.append(result)
            ranked_dossier = sorted(current_pass, key=lambda x: x["final_rank_score"], reverse=True)
        return ranked_dossier

def main():
    sample_dossier_corpus = [
        {"id": "NODE-001", "title": "AgapeNet Synergetic Scaling & Node Mesh", "content": "Decentralized node mesh utilizing agape synergetic calculus to compute compounding intelligence multipliers across offline local nodes."},
        {"id": "NODE-002", "title": "Turing Tidbit Deterministic State Gates", "content": "Modular turing tidbits enforce strict state transitions and cryptographic hash validation inside sandboxed execution loops."},
        {"id": "NODE-003", "title": "Low-RAM Quantized Inference Loop", "content": "Running tiny quantized models in a zero-dependency local sandbox with cached pathways for rapid lexical reranking."},
        {"id": "NODE-004", "title": "Permaculture Guild Water Retention", "content": "Swale topography and biomass mulching maximize soil hydration across terraced microclimates."},
    ]
    print("=== INITIALIZING AUTODOSSIER PIPELINE ===")
    cache = PathwayCache()
    retriever = BM25Retriever(sample_dossier_corpus)
    tidbits = build_turing_tidbits()
    calculus = AgapeSynergeticCalculus(alpha=0.45)
    tiny_loop = TinyModelLoop(cache, tidbits, calculus)

    test_queries = [
        "agape synergetic calculus modular turing tidbits cached pathways",
        "agape synergetic calculus modular turing tidbits cached pathways",
    ]

    for idx, q in enumerate(test_queries, 1):
        print(f"\n--- RUN {idx} | QUERY: '{q}' ---")
        t0 = time.perf_counter()
        bm25_hits = retriever.score(q)
        reranked = tiny_loop.run_loop(q, bm25_hits, passes=2)
        elapsed_ms = (time.perf_counter() - t0) * 1000

        for rank, item in enumerate(reranked, 1):
            print(f"  #{rank} [{item['doc_id']}] {item['title']}\n"
                  f"      Final Score: {item['final_rank_score']} | "
                  f"BM25: {item['calculus']['base_bm25']} | "
                  f"Synergy Mult: {item['calculus']['synergy_multiplier']}x | "
                  f"Coherence: {item['calculus']['coherence_index']} | "
                  f"Cache Hit: {item['cached_pathway']}")
        print(f"  Elapsed: {elapsed_ms:.2f} ms | Cache Stats (Hits: {cache.hits}, Misses: {cache.misses})")

if __name__ == "__main__":
    main()
