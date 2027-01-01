# SEMANTIC CHAIN SPEC v1 — Zero-Recompute Verification Across Nodes, Agents, Sessions

Status: PROPOSAL/spec (design document, not implemented code). Hash values in the worked
example are REAL blake2b-256 digests computed this session (stdlib hashlib; canonical JSON per
PR #181 pinning: sort_keys=True, separators=(',',':'), ensure_ascii=False, self-excluding).

## 1. Row anatomy

Every chain row (session event, dossier cell, model answer, physical measurement) carries:

| field | type | meaning |
|---|---|---|
| seq | int | monotonic within chain |
| ts | iso8601 | wall clock (NON-semantic: excluded from semantic_hash) |
| agent_id | enum | human \| local-seat \| planner \| verifier \| lumo \| grok \| perplexity-intake |
| prev_head | hex64 | head of predecessor row (= its row_hash); GENESIS = 64 zeros |
| payload_sha | hex64 | sha256 of the raw payload/blob referenced elsewhere (payload never in git) |
| row_hash | hex64 | blake2b-256( canonical_json(row \ {row_hash}) ) — covers ALL fields incl. prev_head |
| merkle_root | hex | BLAKE3 Merkle root over per-cell BLAKE3 leaves of the payload's cells (see §5 dep note) |
| basis | enum | measured \| model-prior \| design_claim \| reconstructed (never blurred) |
| claims | array | extracted claim tuples {subject, predicate, value, unit, basis, provenance} |
| semantic_hash | hex64 | blake2b-256( canonical_json({claims: sorted-canonical claim list}) ) — hashes the CLAIM SET, not prose |

Canonicalization rules (frozen): keys sorted; compact separators; UTF-8 no-ascii-escape;
value fields STRINGIFIED (numbers as decimal strings — avoids float repr drift across languages);
claim list sorted by (subject,predicate,value); provenance MUST use the controlled vocabulary
`pod:<relpath>#<locator>` or `derived:<artifact-sha-prefix>` — free-text provenance breaks
cross-agent equality (measured: paraphrasing provenance changed the semantic hash, see §6 demo).

## 2. SQL schema (SQLite, one file per chain shard)

```sql
CREATE TABLE chain_rows (
  seq INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,
  agent_id TEXT NOT NULL,
  prev_head TEXT NOT NULL,
  payload_sha TEXT,
  row_hash TEXT NOT NULL UNIQUE,
  merkle_root TEXT,
  basis TEXT NOT NULL,
  claims_json TEXT NOT NULL,          -- canonical claim list, exactly as hashed
  semantic_hash TEXT NOT NULL,
  payload_ref TEXT                    -- path/URI to blob OUTSIDE git (vault or pods)
);
CREATE INDEX ix_chain_prev ON chain_rows(prev_head);

CREATE VIRTUAL TABLE claims_fts USING fts5(
  subject, predicate, value, unit, provenance,
  rowid UNINDEXED,            -- stores seq
  content=''                  -- external content: claims live in chain_rows.claims_json
);
-- seal hook (pseudocode, mirrors seal_session_v1.py conventions):
--   row_hash   = blake2b(canon(row_minus_rowhash))
--   semantic   = blake2b(canon({"claims": claims}))
--   INSERT chain_rows; UPDATE claims_fts(rowid=seq) via trigger on claims_json change
--   chain head := latest row_hash; verifier walks prev_head links to GENESIS
```

## 3. Verify-without-recompute protocol (the zero-J property)

A verifier node — possibly air-gapped, model-less, internet-less — holds ONLY:
prev_head, row_hash, payload_sha, semantic_hash, claims_json (public or replicated).
It recomputes NOTHING from the world; it recomputes only digests:

1. structural: blake2b(canon(row \ row_hash)) == row_hash  (row integrity)
2. linkage: row.prev_head == predecessor.row_hash  (chain continuity to GENESIS)
3. semantic: blake2b(canon({"claims": claims_from_row})) == semantic_hash
   (claims were not edited post-seal)
4. payload presence (optional): sha256(blob at payload_ref) == payload_sha

No model call, no re-derivation, no network. Steps 1–3 are pure stdlib hashlib+json — runs on
any constrained node. Cost: microseconds per row, 0 J inference (contrast: content-hash chains
require re-running extraction models to compare meaning — that is the recompute we eliminate).

## 4. Cross-agent handoff semantics

Every AI session writes rows tagged agent_id. The chain becomes the inter-AI ledger:
- Hermes-local (planner/orchestrator), Hermes-seat (local abliterated, grounding=corpus enforced),
  Lumo, Grok (untrusted-node protocol deliveries), Perplexity-intake rows.
- semantic ≠ content: prose may be freely rephrased between agents WITHOUT changing semantic_hash
  (the claim set is what's hashed). A mismatch flags AGENT DRIFT — the receiving agent altered,
  dropped, or upgraded a claim. Drift detection is the handoff audit: planner synthesizes from
  seat's claims; if downstream semantic_hash of the same claim tuple differs, someone edited a
  value/unit/provenance → FAIL-OPEN to human review.
- Escalation rows carry parent pointers implicitly through prev_head ordering; a planner row
  answering a seat row cites the seat's row_hash in its provenance field (controlled vocab).

## 5. Merkle roots over cells (dependency note)

Payload cells (dossier rows, pod cells) each get leaf = BLAKE3(cell_canonical_bytes); merkle_root
= BLAKE3 pairwise tree root. BASIS=GAP [measured]: python `blake3` module NOT installed on this
host (import fails). Two sanctioned resolutions: (a) `pip install --user blake3` in an isolated
venv (never --break-system-packages), or (b) interim fallback: merkle over blake2b-256 leaves with
spec version bump `MERKLE-KDF=v1-b2b` recorded per row so verifiers know which digest family to
expect. Never silently mix families.

## 6. Worked example (REAL digests, computed 2026-12-31)

Three-row chain: human question → local-seat answer → planner synthesis.

ROW 1 (human):
```json
{"seq":1,"agent_id":"human","basis":"measured","prev_head":"0000000000000000000000000000000000000000000000000000000000000000",
 "questions":["Can the cascade deliver >=12.7 kW sustained at >=800 W/m2 plane flux?"]}
row_hash = 40106b3da5cfa63fbd7fb34f4669e7894a9cf2575147562559a51bf92e5742a1
```
ROW 2 (local-seat, corpus-only answer from dossier):
```json
{"seq":2,"agent_id":"local-seat","basis":"model-prior",
 "prev_head":"40106b3da5cfa63fbd7fb34f4669e7894a9cf2575147562559a51bf92e5742a1",
 "claims":[
  {"subject":"q_water_W","predicate":"delivers_sustained","unit":"W","value":"15844",
   "provenance":"pod:/thermal_frontier_v2_water.json#top1"},
  {"subject":"air_exit_C","predicate":"band","unit":"C","value":"83-86",
   "provenance":"pod:ingested.sqlite#msgs_fts.r17"}]}
row_hash       = a56282771131ebdc562249d14b9985c9c23ccefe96e252001f1e0a0cdf2c3c9c
semantic_hash  = 525c8299c4c3885b6cf603950602dcb8a90408f5fe415b39b4a9f368a291fe81
```
ROW 3 (planner synthesis, escalates because seat cannot measure):
```json
{"seq":3,"agent_id":"planner","basis":"model-prior",
 "prev_head":"a56282771131ebdc562249d14b9985c9c23ccefe96e252001f1e0a0cdf2c3c9c",
 "claims":[{"subject":"F2_verdict","predicate":"status","unit":"enum",
   "value":"SIM-CONSISTENT-pending-arm-A",
   "provenance":"derived:harness-s2-green+frontier-reconcile"}]}
row_hash       = 63848c7d675a39c7c8e6b1f2199a03fe3cc447a9a690181d3da05c4460488d67
semantic_hash  = 88031341459ff449798ed02b6a7eeca88dcf5d730228f1b0f20441b3859effc4
```

Verification of ROW 2 by a constrained node (pseudocode, zero model calls):
```python
import json, hashlib
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',',':'), ensure_ascii=False)
b2b   = lambda o: hashlib.blake2b(canon(o).encode(), digest_size=32).hexdigest()
row = fetch_row(2)                      # from replicated shard or public mirror
stored_rh, stored_sem = row.pop('row_hash'), None
assert b2b(row) == stored_rh            # structural  ✓
assert b2b({"claims": row["claims"]}) == stored_sem   # semantic ✓
assert row["prev_head"] == fetch_row(1)["row_hash"]   # linkage ✓
```

DRIFT DEMO [measured]: re-hashing ROW 2's claims with only the provenance STRINGS reformatted
(`pod:x#y` → `pod:x/y`) yields semantic 854d22e5… ≠ 525c8299…. Conclusion baked into §1:
provenance belongs to the controlled vocabulary precisely because it participates in claim
identity; formatting drift would otherwise masquerade as semantic drift. Value/unit changes
(e.g. 15844→15845) likewise change semantic_hash — intended: a changed number IS a changed claim.

## 7. Coupling to FTS5 (search → verify → answer, no model)

claims_fts indexes (subject, predicate, value, unit, provenance). Query path:
1. FTS MATCH on claim columns → candidate seq list (milliseconds, 0 J).
2. For each hit: run §3 verification against the local shard replica.
3. Answer composed ONLY from verified claim text + citations; unverified hits are dropped
   (fail-open to cheater-pod directive, never guessed).
Result: the answered pod grows on every verified reuse; the oscillator's coverage re-score reads
claims_fts density per subject — the same metric kw_golden_v1 already computes (bm25,
density_score columns), so scoring code is reusable, not new.

## 8. Idempotency & sealing interop

- Duplicate row (same row_hash) → REFUSED (mirror seal_session_v1.py semantics; measured: it
  exits 'REFUSED: payload already sealed' and treats it as success-signal).
- sessions.jsonl keeps window/payload_ref/note rows (operational ledger); chain_rows keeps
  semantic rows. Bridge: payload_ref of a sessions row MAY be a chain shard path — cross-link
  without duplicating claims.
- Git rule honored: digests + claim tuples in git; blobs/payloads NEVER in git (vault/pods only).
