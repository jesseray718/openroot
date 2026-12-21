# Auditing Ollama + RAPL Inference Receipts on a Phone Without Model Weights

Most local-AI logs assume the reader trusts a mutable file or can afford to rerun inference. In `openroot` (`jesseray718/openroot`), we split generation and auditing across two machines:

- **Hub:** Headless Dell OptiPlex 3060 (CPU/Ollama, SQLite pods, RAPL energy accounting).
- **Edge:** Samsung Galaxy A15 in Termux over Tailscale SSH (zero Ollama daemon, zero GGUF weights).

## Baseline Trade-Offs (2026-12-20)
- `qwen2.5:3b`: `47.3s`, `1708 J` (generic output, ignored retrieved cells).
- `qwen3.5:9b`: `252.1s`, `8675 J` (~5.1x energy, attempted context grounding with `<think>` markup).

## What Actually Broke During Engineering
1. Assumed `answer_hash` was SHA-256; `query_pipeline.py` uses `blake2b-256` (`b3`).
2. Mutating a live sample's `prev` field invalidated its `ph` seal; fixed with a deterministic 2-row fixture.
3. Secondary ledgers use different seal schemas (`newton_chain.jsonl` uses `sha256` + `previous_hash`; `popw_thermal.jsonl` tracks `prev` links with schema-specific digests).

## Reproduction
```bash
cd /home/jesse/github/openroot && python3 -m unittest tests.test_pathway_verifier -v
python3 bin/verify_pathway_ledger.py tests/fixtures/sample_pathways.jsonl
```
