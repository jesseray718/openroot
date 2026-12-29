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

---

## Layer 4: Sovereign Instance Infrastructure (Added Session Cycle Dec-29)

Beyond the three original layers, a fourth operational layer enables zero-dependency participation without maintainer trust requirements:

### Bootstrap & Sealing Tools (`tools/`)
| Tool | Purpose | Key Property |
|------|---------|--------------|
| `independent_instance_bootstrap_pure.py` | Initialize local chain, ask questions, create forks, verify integrity | Pure Python stdlib only — works on Android Termux without pip installs |
| `invariant_validator.py` | Schema-aware contract enforcement (fork/query/seed schemas) | Distinguishes field allowance sets per schema type; rejects violations citing specific invariant IDs |
| `mesh_publisher_v0.py` | Package validated chains for voluntary contribution | Canonical serialization PINNED in module docstring; validates before packaging |
| `receipt_filter.py` | Three-layer defense against processing unvalidated templates | Filename pattern + status field + null measurement checks |
| `benefit_extractor_v0.py` | Extract step-by-step build kits from guide data files | Reads external JSON specs — no inline literals |
| `audio_guide_player_v0.py` | TTS-guided instructions with visual fallback | Backend chain: termux-tts-speak → espeak-ng → pyttsx3 → visual-only |
| `fork_manager_v0.py` | Fork lifecycle management (list/import/export/diff/verify) | Diff shows shared ancestry confirmation + convergence assessment heuristic |
| `offline_bundle_packer_v0.py` | Package portal + guides into <50MB tar.gz | SHA256 checksum sidecar generation for post-extraction integrity verification |

### Canonical Serialization Convention (Critical)
All writers and verifiers MUST use exactly this form:
```python
def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
```
Hash computation follows strict order: build body WITHOUT `record_sha256` key → serialize canonically → SHA256 → add hash as new key → write final record. Verifier strips `record_sha256` before recomputation ensuring stored value matches recomputed exactly. Documented in `docs/DESIGN_DECISIONS.md` Decision #001.

### Guide Data Architecture
Guide content lives in external JSON files (`docs/visual_guides/*.json`) not inline string literals:
- `catalog.json` — Registry mapping guide IDs to filenames
- Per-guide specs contain steps[], materials[], equipment_log_template fields
- Benefit extractor reads catalog → resolves file path → parses JSON → formats plain-text output
- Audio player re-reads same specs for spoken delivery with graceful degradation when no TTS backend available

Current catalog includes four guides: shelter-f1 (emergency shelter), water-harvesting-basic (rainwater collection), aerocement-opencell-p1 (neat 2:1 variant), aerocement-sand-extended-p1 (sand 4:2:1 variant).

### Fork Divergence Mechanism
Two competing interpretations descend from identical parent record preserving common origin point visibility via shared `parent_record_sha256` field. Fork manager diff command compares stated reasoning alignment heuristically suggesting whether divergence indicates agreement-despite-different-expression versus genuine epistemic disagreement worth investigation. Disagreement becomes visible signal rather than noise requiring suppression.

### Offline Deployment Pattern
Bundle packer creates self-contained tar.gz containing HTML portal + SVG diagrams + audio player script + README metadata. Target deployment: pre-loaded SD cards for zero-connectivity environments. Web Speech API integration provides native TTS capabilities on modern browsers including Android Chrome/Firefox/Kiwi without separate package installations. SHA256 checksum sidecar enables post-extraction integrity verification by anyone receiving the archive independently of distribution channel.

---

## Ecosystem Integration Points

| External System | Integration Method | Direction | Notes |
|----------------|--------------------|-----------|-------|
| NightHawkInLight YouTube channel | Direct outreach message + GitHub Issue #278 link | Outbound | Seeking external participant engagement for P1 physical validation testing |
| wisdom-scaffold repository | Cross-project citation reciprocity commitment protocol | Bidirectional | Knowledge derivation acknowledgment without forcing monolithic integration |
| agapenet cooperative benchmark | Decentralized cooperative network benchmark active PR #5 | Parallel development | Separate project maintaining sovereignty while sharing architectural principles |
| OptiPlex 3060 primary node | RAPL metering, local models, cron schedulers | Source compute hub | Generates sealed dossiers, OTS proofs, energy telemetry chains |
| Galaxy A15 edge node | Offline tidbit verification via Tailscale SSH | Consumer device | Demonstrates asymmetric verification ~7 KB transfer zero-inference cost capability |

Each supports central thesis: make knowledge countable, tamper-evident, reproducible, free from cloud lock-in while designing interoperability contracts enabling mutual benefit acknowledgment without forcing centralization dependency.

---

## Future Enhancement Paths

### Near-Term (Low Effort High Value)
1. **Automated receipt-scanning workflow** — Scheduled timer detecting new filled receipts → triggers automated hash recomputation + chain linkage verification → opens PR against main branch with mathematical consistency checks only
2. **Mermaid syntax visualization** — Component interaction diagrams rendering inline Markdown viewer compatible with GitHub interface
3. **Cross-platform TTS testing matrix** — Document tested backend combinations (Android Termux / iOS a-Shell / macOS / Linux / Windows PowerShell) expected behavior variants

### Medium-Term (Moderate Effort Strategic Value)
4. **IPFS pinning activation** — True decentralized distribution eliminating GitHub technically-central mitigation path currently interim solution
5. **Multi-language guide translations** — Community volunteer recording sessions expanding reach beyond English-speaking participants
6. **Reputation weighting system design** — Nodes accumulate contribution score based on verified correctness; phased approach from benevolent dictatorship toward reputation-weighted governance

### Long-Term (High Effort Transformational Impact)
7. **Physical-digital feedback loop closure** — P1 experiment raw measurement data enters sealed query chain as new record type; evolution proposer notices contradictions between modeled assumptions and empirical evidence; proposes BLUEPRINT_REVISION proposal linking empirical finding to specific doc update; human reviewer confirms revision; updated blueprint gets new seal hash; old version preserved via supersedes field
8. **Governance mechanism implementation** — Who decides which forks gain recognition as authoritative vs remain speculative? Options ranging from pure meritocracy via replication count to stakes-based governance transition phases scaled to community size; documented in ASPIRATIONS.md Tier 4 preventing future confusion about whether absence implies oversight or deliberate deferral
