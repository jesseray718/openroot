### Summary
Add an opt-in, zero-dependency receipt hash-chaining flag (`--receipt-ledger <path>`) to local inference runs so edge nodes can verify append-only `.jsonl` logs without model weights or re-computation.

### Motivation
Append-only inference and telemetry logs can be silently altered during sync, archival, or offline/mesh transfer. Verifying linkage and output digests offline avoids trusting transport or re-running inference.

### Proposed Scope (Opt-In, Off by Default)
- Disabled by default; zero overhead on standard runs.
- Per-record `prev` pointer, output digest (`blake2b-256` or `sha256`), optional context/energy metadata, and canonical chain digest excluding the digest field.
- Standalone stdlib verifier returning `0` on intact chains and non-zero on tamper.

### Trust Boundary
- **Proves:** Post-seal receipt integrity, ordering, and evidence binding.
- **Does not prove:** Factual truth, retrieval cleanliness, or producer honesty prior to signing/anchoring (e.g., OpenTimestamps).

### Reference
`jesseray718/openroot` (`bin/verify_pathway_ledger.py`, `docs/spec/receipt-verification-v0.1.md`, `b383755`).
