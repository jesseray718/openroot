### Feature Request
Optional `--receipt-ledger <path>` JSONL hash-chain output for `llama-server` / CLI runs (off by default).

### Why
Enables air-gapped or low-power edge auditors (e.g., Termux/Android) to detect post-seal edits, dropped entries, or reordered completion receipts without GGUF weights or re-inference.

### Minimal Contract
- Each line records `prev` (previous digest or `null`), `answer_hash` (UTF-8 digest), optional prompt/context hash + timing/energy fields, and `ph` (canonical JSON digest minus `ph`).
- Non-goals: no consensus, no external network calls, no changes to sampling or model weights.

### Reference Prototype
`jesseray718/openroot` (`bin/verify_pathway_ledger.py`, `tests/test_pathway_verifier.py`, `b383755`).
