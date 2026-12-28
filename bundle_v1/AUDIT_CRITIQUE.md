# Deep-Dive Audit Critique — lexicon_v1 / bundle_v1 / packets (window-local artifacts)

Auditor posture: adversarial self-review. Every finding below was re-verified with
tool output in this window (probe script run 2026-12-28), not recalled. Severity:
F = fatal-if-shipped, H = high, M = medium, L = low/cosmetic. Tier labels on
findings follow the same discipline as the artifacts themselves.

## A. Confirmed defects (tool-verified this probe)

### A1 [H] QR alphanumeric-mode claim is wrong
`bootstrap_qr.json` (567 B) contains 398 characters outside the QR alphanumeric
charset (no lowercase, no quotes/braces). The builder's `fits_alnum_mode` check
compares LENGTH only (len(blob) <= 4296) and reports True — misleading. Byte-mode
fits fine (567 <= 2953), so the artifact is scannable, but the capacity verifier
encodes a false capability. Fix: charset-test before claiming alnum mode.
Provenance of finding: DETERMINISTIC (recomputed from bytes).

### A2 [H] Wire-frame chain-id short code collides by construction
`chain_id[:8]` of "openroot-pathway-sample-001" is literally "openroot". ANY
future chain named openroot-* emits the same 8-char tag — the Reticulum/LoRa
frame cannot disambiguate chains on a shared channel. Fix: derive short code from
hash(chain_id)[:6] or assign registry codes, not string prefix.
Provenance: DETERMINISTIC.

### A3 [M] `pods/manifest.sha256` is misnamed and tool-incompatible
File contains JSONL rows (`{"pod_sha256":...}`), not `sha256sum`-format lines.
`sha256sum -c` cannot consume it; the name promises POSIX interop it doesn't have.
Fix: rename to pods_manifest.jsonl (already duplicated there) or emit dual format.
Provenance: DETERMINISTIC.

### A4 [M] Provenance tier conflates record-integrity with content-provenance
Chain heads for kingdoms/chords are labeled DETERMINISTIC — true for the BYTE
CLAIM (hash verified) but the underlying kingdom proposals are MODEL-INFERRED
and drift_log head inherits MODEL-INFERRED while its bytes are equally verifiable.
One field is doing two jobs; a reader may mistake DETERMINISTIC-tier heads for
endorsed semantics. Fix: split `record_provenance` (bytes) from `content_tier`
(meaning). Until then: treat all four heads' semantic content as UNENDORSED.
Provenance: ANALYTICAL (schema reasoning, no runtime ambiguity possible).

### A5 [M] Anchor trust is single-point until OTS lands
ots_status="U" on every node; the batch-head payload written by HOST_RUNBOOK
step 3 (batch_head.ts) is a placeholder awaiting external anchoring. Until an
.ots exists, the QR proves nothing beyond "scanner trusts whoever emitted this
QR." This is BY DESIGN per rule 5 (hashes prove integrity, not truth) but the
bundle currently carries ZERO external existence bounds — the weakest link in
the whole chain-of-custody story.
Provenance: DETERMINISTIC (absence of .ots files verified: ots/ empty).

### A6 [M] excluded_set_sha256 is reproducible but the exclusion LIST is unpublished
The digest matches sha256 of the policy string (verified True), yet no artifact
publishes the member list, so a constrained node cannot check "is pod X excluded?"
without trusting the string out-of-band. Fix: publish the exclusion policy text
beside the bundle (it contains no secrets — names of categories only) or commit
to a canonical policy doc hash.
Provenance: DETERMINISTIC (both sides recomputed).

## B. Structural weaknesses (analytical)

### B1 [H] Nothing survives container death
All artifacts live under /root inside Docker d14f0e222716. One container rebuild
and kingdoms/chords/drift/chain/QR/wireframe/runbook are gone, with no host copy
and no relay transfer performed. Given the backend switch keeps failing, this is
currently the highest-probability total-loss event for this stage's work.
Mitigation available now: paste-back of the 4 sha256 receipts + 3 small JSONL
files (total < 15 KB) into any channel that reaches your machine.

### B2 [M] Sample chain is synthetic breadth, not real depth
4 heads, all from THIS window's own outputs; zero heads reference the actual
hub, the T01–T16 canon, or any phone-side pod (golden_sealed_precompiled_packets
et al.). The chain verifies plumbing, not corpus. Expect the first REAL chain
(built host-side from hub recalls) to expose schema gaps this sample couldn't:
locator formats across heterogeneous FTS tables, multi-pod dedupe collisions,
excerpt-trim boundary cases.

### B3 [M] Validator PASS ≠ content endorsement (kingdoms specifically)
validate_lexicon_v1.py checks format invariants only. 36 unique codes, valid
tiers, acyclic supersede chains — all true while 29 of 36 kingdoms are TBD_SLOT
and the 7 proposed ones are unratified MODEL-INFERRED guesses mapped to letters
with no operator sign-off. The green PASS can be misread downstream as approval.
Fix (proposed): add an `operator_ratified` boolean field, default false; validator
warns when a chord cites an unratified endpoint.

### B4 [L] Timestamps carry container clock without uncertainty bound
physics_frame.clock_source="container-system-clock", energy_j_est=null, and no
clock_uncertainty_s field despite the packet-directive schema allowing it. On a
host with drifting RTC this matters more than it looks for OTS causal-order claims.
Fix: record `date -u +%Y-%m-%dT%H:%M:%SZ` plus NTP offset when host-side.

### B5 [L] Packet compiler excerpt trim is fixed-width (400 chars)
Trim preserves locator + excerpt_sha256 (zero-knowledge-loss holds via replay),
but mid-word cuts at 400 chars degrade human triage of packets. Cosmetic;
locator replay is the contract.

## C. What held up under scrutiny (for the record)

- Tamper suite: 5/5 forgery classes detected (prev-break, witness-strip, seal
  forgery, float injection, hollow citation) — verifier gates demonstrated.
- Append-only discipline: no artifact in this window overwrote prior sealed
  content; drift corrections chain via real entry_sha256 links; CORPUS_GAP flags
  surfaced instead of being papered over (stirling, intersection, canonical hub).
- Canonical-JSON sealing: sorted keys + fixed separators + float rejection;
  reseal-on-forge check works because canon() is deterministic (verified by A-suite).
- Lexicon lane separation: MEASURED never assignable to human-meaning lanes
  (validator guard tested implicitly by chord tier rules); pending_pin CIDs
  refused fabrication even though a fake CID would have been easy.

## D. Artifact graph (as-is topology)

    [container d14f0e222716 — SINGLE POINT OF FAILURE]

    relayed evidence (state.db snippets, tidbits tags)          <- operator paste
        |                                                          |
        v                                                          v
    kingdoms_36.jsonl (36)         chord_edges_v1.jsonl (5)   drift_log_v1.jsonl (4)
    7 PROPOSAL + 29 TBD            5 opposite-side chords     2 hashed chains
    PENDING_SEAL dossiers          falsifiers non-empty       agape: orig->correct
        |                              |                     fanpower: withheld->demo
        +--------------+---------------+------------------------+
                       v                                  v
               validate_lexicon_v1.py  ->  PASS      pathway_chain.sample.jsonl (4)
               (format only, not truth)              seq0..3, GENESIS->head sealed
                       |                                  |
                       |            qr_ipfs_pack_v1.py <--+
                       |            (continuity+witness+seal+capacity verify)
                       |                  |          |            |
                       |                  v          v            v
                       |         bootstrap_qr.json  wire_frame  pods/manifest
                       |         567 B, byte-mode   OR1|openroot|3|  sha256+pending_pin
                       |         fits single QR     3ddb54c0..|1|U  (A2: id collides)
                       v                  |
                  MANIFEST.sha256         v (BLOCKED: no network/cli in container)
                  (A3: JSONL, misnamed)  OTS anchor ......... ots_status U (A5)
                                         IPFS pin .......... pending_pin (B1 risk)
                                         hub registration .. STOPPED at gate

    Host-bound remainder: HOST_RUNBOOK.sh steps 3-6 (ots, ipfs, hub chain, qrencode)
    require optiplex; backend switch still unresolved => everything above is
    container-local until relayed or natively accessed.

## E. Recommended next moves (ranked)

1. [B1] Relay-transfer the stage outputs NOW (receipts + 3 JSONL + runbook < 15 KB
   paste) — cheapest insurance against container loss.
2. [A2+A3+A1] Patch qr_ipfs_pack_v1.py: hash-based chain short-code, dual-format
   manifest, charset-aware capacity check. Small diff, re-run tamper suite after.
3. [A4/B3] Schema amendment: split record/content provenance; add
   operator_ratified flag; regenerate chain BEFORE first real hub wiring so the
   sample never masquerades as canonical.
