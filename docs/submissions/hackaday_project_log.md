# Auditing Ollama + RAPL Receipts on a Phone Without Model Weights

Source repo: `jesseray718/openroot` (`main` @ `b383755`)

## Summary
Split inference receipt generation and verification across a headless Dell OptiPlex 3060 (CPU/Ollama + RAPL) and a Samsung Galaxy A15 (Termux over Tailscale SSH). The phone audits `blake2b-256` receipt chains, `answer_hash` bindings, and evidence snapshots in milliseconds without loading model weights or rerunning inference.

## Key Evidence & Failure Modes
- **Energy trade-off (2026-12-20):** `qwen2.5:3b` took `47.3s` (`1708 J`, ignored pod cells); `qwen3.5:9b` took `252.1s` (`8675 J`, ~5.1x energy, `<think>` markup).
- **Audit baseline:** `query_pathways.jsonl` (54 rows, `blake2b+prev`), `newton_chain.jsonl` (2,601 rows, `sha256+previous_hash`), `popw_thermal.jsonl` (170 rows, 170/170 `prev` intact; rows 0-4 compact-JSON `sha256`, rows 5-169 spaced-JSON `sha256`).
- **Trust boundary:** Hash chains prove post-seal integrity, not factual accuracy or producer honesty prior to signing or external anchoring (e.g., OpenTimestamps).

## Reproduction
```bash
cd /home/jesse/github/openroot && python3 -m unittest tests.test_pathway_verifier -v
python3 bin/verify_pathway_ledger.py tests/fixtures/sample_pathways.jsonl
```
