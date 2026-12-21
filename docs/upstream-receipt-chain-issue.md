### Summary
Add an opt-in, zero-dependency receipt hash-chaining hook to local inference runs so edge nodes can verify ledger integrity without model weights or re-computation.

### Problem
Append-only inference and telemetry logs can be silently altered during sync, archival, or mesh/sneakernet transfer.

### Proposed Design (Opt-In, Off by Default)
- Disabled by default (`--receipt-ledger <path>` or env flag).
- Append-only JSONL receipts with `prev`, `answer_hash`, optional evidence/energy binding, and canonical `ph`/`hash`.
- Stdlib-only verifier exiting `0` on intact chains and non-zero on tamper.

### Explicit Trust Boundary
- Proves: post-seal receipt integrity, ordering, and evidence binding.
- Does not prove: factual truth, retrieval cleanliness, or producer honesty prior to signing or external anchoring (e.g., OpenTimestamps).

### Reference
`jesseray718/openroot` (`bin/verify_pathway_ledger.py`, `docs/spec/receipt-verification-v0.1.md`).
