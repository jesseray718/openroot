# Asymmetric Receipt Verification Spec (v0.1)

## Purpose
Allow low-power edge nodes (e.g., a Samsung Galaxy A15 in Termux) to verify the integrity of inference and telemetry receipts generated on a hub (e.g., a headless Dell OptiPlex 3060 running Ollama + RAPL) without model weights, GPUs, or re-computation.

## Receipt Invariants (`query_pathways.jsonl`)
- `prev`: equals previous row's `ph` (`null` on genesis/fixture head).
- `ph`: `blake2b-256` hex digest of canonical JSON (`sort_keys=True`) over all keys except `ph`.
- `answer_hash`: `blake2b-256` hex digest of `answer` UTF-8 bytes when both are present.
- `evidence_snapshot`: optional binding to `resolver_sha256` and retrieved `cells` (`tid`, `body_sha256`, `body_bytes`).

## Multi-Ledger Audit Matrix (Hub Snapshot)
- `query_pathways.jsonl`: `blake2b-256` (`ph`) + `prev` linkage.
- `newton_chain.jsonl`: `sha256` (`hash`) + `previous_hash` linkage.
- `popw_thermal.jsonl`: 170/170 `prev` intact; rows 0-4 compact-JSON `sha256` (`id, ts, type, prev, payload`), rows 5-169 spaced-JSON `sha256` (all keys minus `hash`).

## Explicit Trust Boundary
- **Proved:** Post-seal mutation or dropped/reordered rows in audited chains.
- **Not proved:** Factual accuracy, absence of retrieval noise, or honest producer behavior prior to external signing/anchoring (e.g., OpenTimestamps).
