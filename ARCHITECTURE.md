# OpenRoot Architecture

## System Overview

OpenRoot is a **local-first verification infrastructure** built on three layers:

### Layer 1: Hash-Chained Append-Only Ledgers
JSONL ledgers (`query_pathways.jsonl`, `newton_chain.jsonl`, `popw_thermal.jsonl`) sealed with compact-JSON sha256 digests. Each row contains:
```json
{"prev_hash": "...", "payload_sha256": "***", "timestamp_utc": "...", "ots_receipt": "..."}
```
Verification loads read-only via SQLite URI (`mode=ro&immutable=1`), recomputes digests, walks chain backward checking parent-child linkage. No database server, no API layer—just files, hashes, and Python stdlib.

### Layer 2: FTS5 Knowledge Pods
SQLite databases with FTS5 virtual tables indexing payload content for keyword queries without full-text scan. Registered in `pod_registry_all.jsonl` (1,810+ entries). Hub rebuild via `fts_hub_v2.py` scans registered pods, indexes FTS5 content into federated `global_fts_docs` table. Queryable through unified interface across all pods.

Current state: **68,216 documents indexed**, 914 entrypoints verified ok, cross-system bridging pods enabling domain connection queries (6/6 test passing as of commit 51ec7df7).

### Layer 3: OTS Timestamp Anchoring
Sidecar `.ots` files attach Bitcoin block-header attestations to ledger snapshots. Epoch-specific SHA256SUMS manifests track pending vs confirmed state. `openroot-ots-upgrade.timer` polls calendars, upgrades proofs when blocks mature, opens PR only after confirmation—no silent main mutations.

Epoch `20261221T004432Z`: Detached OTS proofs exist for newton_chain, popw_thermal, query_pathways. Status tracked as `pending` until timer confirms.

---

## Component Interaction Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    OPTIPLEX 3060 HUB                         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │ JSONL        │    │ FTS5 Pods    │    │ OTS Timer    │  │
│  │ Ledgers      │───▶│ (Registry)   │───▶│ (Anchor)     │  │
│  │ (append-only)│    │ (68K docs)   │    │ (Bitcoin)    │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                   │                   │           │
│         ▼                   ▼                   ▼           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           bin/query_pipeline.py                      │  │
│  │     (unified query interface, zero-recompute)        │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
                           │ Tailscale SSH / Syncthing / sneakernet
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                 GALAXY A15 EDGE NODE                        │
│  ┌──────────────┐    ┌──────────────┐                     │
│  │ Tidbit       │    │ Offline      │                     │
│  │ Verification │    │ FTS Queries  │                     │
│  │ (~7KB tx)    │    │ (read-only)  │                     │
│  └──────────────┘    └──────────────┘                     │
│                                                              │
│  Zero inference cost — hash checks + SQLite lookups only    │
└─────────────────────────────────────────────────────────────┘
```

---

## Data Flow Patterns

### Pattern 1: Receipt Sealing
1. AI generates response on hub
2. Response hashed → sealed as tidbit `t:<blake3>`
3. Appended to relevant JSONL ledger with prev_hash link
4. OTS submission queued for next epoch anchor

### Pattern 2: Cross-Device Verification
1. Edge node syncs ledger subset via Tailscale/Syncthing (~7 KB typical)
2. Reads ledger read-only, recomputes hashes
3. Walks chain backward verifying parent-child linkage
4. Reports integrity status without loading model weights

### Pattern 3: Knowledge Retrieval
1. User query hits `bin/query_pipeline.py ask`
2. Pipeline routes to appropriate FTS5 pod(s) based on POD env var or routing logic
3. Results returned with source citations (pod_path, locator)
4. Optionally seals result as reusable precompiled packet

---

## Design Constraints Honored

- **Zero-recompute doctrine**: Once sealed/computed, never recalculated unless invalidated by contradiction
- **Quarantine-not-delete**: Corrections append superseding records; originals preserved
- **Aperture mesh significance**: Multi-functional components serving multiple principles simultaneously
- **Superlinear triad**: Cache (sealed packets) + Chain (hash links) + Router (FTS5 federation)
- **Epistemic honesty**: Measured claims separated from hypothesized ones in all documentation

---

## Current Operational State (Point-in-Time)

| Component | Status | Evidence |
|-----------|--------|----------|
| Hash chains intact | ✓ Verified | 94+ rows checked, payloads_verified=74 |
| Cross-device replay | ✓ Confirmed | A15 verification with ~7 KB transfer |
| FTS5 hub | ✓ Operational | 68,216 docs, 914 entrypoints |
| Cross-domain queries | ✓ Fixed | 6/6 bridge tests passing (commit 51ec7df7) |
| OTS anchoring | ⏳ Pending | Epoch 20261221 proofs submitted, awaiting confirmation |
| Physical aerocement | ❓ Hypothesis | P1-P5 measurements needed (not yet run) |

This architecture supports the core capability claim: **asymmetric receipt verification on low-resource hardware without re-running inference.** Everything else (physical systems, economic models) builds on this foundation but requires independent validation.
