# OpenRoot — Asymmetric Receipt Verification for Local AI & Edge Telemetry

Verify inference receipts, retrieval evidence, and energy chains on low-power devices in milliseconds—without model weights, GPUs, or re-running inference.

**Status:** Operational. Hash chains verified across 94+ rows. Cross-device replay confirmed with ~7 KB transferred and zero inference cost on Samsung Galaxy A15 via Termux.

---

## What It Does (In 30 Seconds)

A constrained device (phone, edge node) receives a sealed receipt from a compute hub. It verifies:
- Hash linkage integrity (no silent post-seal edits)
- Answer-hash bindings match claimed inference outputs  
- Energy chain continuity (RAPL joules traced from source)
- OTS timestamp proof status (pending vs confirmed Bitcoin anchoring)

All checks run in microseconds using blake3/sha256 + SQLite FTS5 lookups. No GGUF weights loaded. No GPU required. No cloud connectivity needed after initial sync.

## Quick Verify (Works Right Now)

```bash
# Verify vault session hash chains + payloads
python3 ~/openroot-vault/bin/verify_sessions_v1.py --check-payloads

# Run bot-harvest recurrence detector (dry-run, zero model calls)
MODE=dry bash bin/bot_harvest_v1.sh

# Query sealed FTS5 pods via evidence-backed pipeline
POD=~/pods/cheatsheets-*.pod.sqlite3 QPIPE_QUESTION="how do I structure bash install scripts" python3 bin/query_pipeline.py ask

# Check tracked chain invariants
python3 scripts/check_tracked_chains.py
PYTHONPATH=. python3 -m unittest discover -s tests -p "test_pathway_verifier.py" -v
```

Expected output: all checks pass, hashes verify, FTS5 queries return results. If any fail, open an Issue with the exact error.

---

## Independent Verification via GitHub Release

This repository publishes verifiable release artifacts through GitHub Releases with SHA256 checksum manifests. Third parties can independently confirm artifact integrity without trusting any specific host or relying on continuous availability of the maintainer's infrastructure.

### How to Verify a Release Independently

```bash
# 1. Download release assets from GitHub Releases page
#    (https://github.com/jesseray718/openroot/releases/tag/v0.1.0-bundle-distribution)

# 2. Verify checksums match published manifest
sha256sum -c BUNDLE_SHA256SUMS.txt

# Expected output: All files report OK

# 3. Cross-reference head hash against local ledger
grep "cb4b84540f881e15" ~/your-local-ledger/*.jsonl

# 4. Walk chain backward verifying parent-child linkage
python3 scripts/check_tracked_chains.py --verbose
```

### What This Proves

| Claim | Verification Method | Status |
|-------|---------------------|--------|
| Artifact integrity | SHA256 checksum match | ✓ Measurable today |
| Chain causality | prev_hash traversal | ✓ Scriptable check |
| Temporal anchoring | OTS .ots proof upgrade | ⏳ Pending Bitcoin confirmation |
| Cross-device replay | ~7 KB transfer test on A15 | ✓ Confirmed (maintainer hardware only) |

### Limitations (Honest Boundaries)

- **GitHub is technically central**: Mitigated by forkability/mirroring but not true P2P yet
- **OTS pending**: Timestamp proofs submitted but awaiting Bitcoin block maturity
- **No independent replication yet**: Only maintainer devices have verified cross-device replay
- **IPFS integration designed but not activated**: Future enhancement for true decentralized distribution

The architecture supports unlimited-node reverifiability. Current implementation uses GitHub Releases as interim content-addressed distribution while evaluating additional redundancy paths.


## The Evidence Boundary (Read This First)

| Layer | Status | Basis |
|-------|--------|-------|
| Digital verification stack | **Operational (measured)** | Hash chains, Merkle tidbits, OTS anchoring, cross-device replay all tested |
| Physical aerocement performance | **Hypothesis pending bench** | All thermal/energy figures are model-derived, awaiting P1-P5 measurements |
| Wealth regeneration economics | **Operator-asserted hypotheses** | Cost estimates based on public data, not validated procurement |
| Thermal vehicle designs | **Engineering sketches** | Parametric CAD exists; physical prototypes not yet built |

Hashes prove integrity and provenance—they never establish physical truth or producer honesty. This separation is intentional and enforced by design.

---

## Why This Matters for Low-Resource Contexts

Most local-AI and telemetry stacks force consumers to either:
1. Trust a mutable file (risking silent corruption/editing), or
2. Pay hub-class compute to re-check work (prohibitive for air-gapped/mesh nodes)

Asymmetric verification turns receipts into portable, auditable artifacts across sneakernet, Tailscale SSH, or offline sync. A $150 Android phone can audit work done on a $300 OptiPlex without loading models.

This enables:
- Labs verifying AI-generated data without trusting one host
- Co-ops auditing shared resources without cloud dependencies
- Off-grid nodes participating in verification networks
- Researchers reproducing results without expensive compute

---

## Current Verified State (Point-in-Time Receipts)

- **Hash chains intact:** query_pathways (54 rows), newton_chain (2,601 rows), popw_thermal (170 prev links), ads_sealed_chain, vault sessions (94+ rows, payloads_verified=74)
- **Cross-device zero-recompute proof:** Dossier generated on optiplex3060, sealed as tidbit `t:de7a7c53...`, OTS-stamped, independently verified on A15 with ~7 KB transferred
- **OTS anchoring:** Epoch `20261221T004432Z` snapshots exist; Bitcoin confirmation tracked as `pending` until `openroot-ots-upgrade.timer` confirms
- **PR-gated sovereignty:** Timer polls calendars, opens PR only after confirmation—no silent main mutations

See `docs/ots-snapshots/` for epoch-specific SHA256SUMS manifests and `.ots` proof files.

---

## Architecture (One Paragraph)

OpenRoot uses append-only JSONL ledgers sealed with compact-JSON sha256 digests. Each row contains: `prev_hash`, `payload_sha256`, `timestamp_utc`, optional `ots_receipt`. Verification loads the ledger read-only via SQLite URI (`mode=ro&immutable=1`), recomputes digests, and walks the chain backward checking parent-child linkage. FTS5 virtual tables index payload content for keyword queries without full-text scan. OTS proofs attach as sidecar `.ots` files; upgrade timer upgrades pending→confirmed when Bitcoin blocks mature. No database server, no API layer—just files, hashes, and Python stdlib.

For detailed component interaction diagrams, see `ARCHITECTURE.md` (to be populated from existing code analysis).

---

## What's Blocked / Waiting

From `ASPIRATIONS.md`:
- **Item #7 (AeroCement Commons first replication):** "WAITING ON HUMANS — outreach messages not yet sent." This is the actual mission; everything else serves it. If you're a materials lab, HVAC engineer, or maker with access to thermocouples and scales, running P1 (wetted open-cell labyrinth cooling test) would move this forward faster than any additional code.
  - **UPDATE:** Three-channel recruitment campaign now active (see [P1 Physical Validation Outreach Campaign](#p1-physical-validation-outreach-campaign-active) above). GitHub Issue #278 created; direct outreach message preparedfor NightHawkInLight specifically. Awaiting external participant engagement—not engineering bottleneck but human collaboration for physicalvalidation.
- **Item #4 (a15-target class):** BLOCKED needing coder seat live + dispatch cycle proven once.
- **Items #1-3, #5-6:** SEEDED/PARKED but not blocking core verification functionality.

The bottleneck isn'tengineering—it'shuman collaborationfor physicalvalidation. Digital infrastructure ready; needsomeone withmaterial accessrun experiments.

---

## Falsifiable Predictions (Call for Collaborators)

Every physical claim is testable with consumer instruments under $500:

| ID | Prediction | Instrumentation Needed |
|----|------------|----------------------|
| P1 | Wetted open-cell aerocement labyrinth delivers ≥30 kWh chilled air over 24h at ≤20°C outlet | Two thermocouples, flow meter, scale + jug |
| P2 | Matrix discharges ≥15 kWh stored heat into night airflow after fire shutdown | Thermocouples + flow log |
| P3 | Bed pressure drop at 0.05 kg/s is ≤8 Pa | Manometer |
| P4 | 50 m² coated radiator freezes ≥150 kg ice on clear desert night | Mass + ambient/sky temperature |
| P5 | Collector instantaneous thermal efficiency at 77°C outlet lies in 40–50% band | Pyranometer, ΔT measurement, mass flow |

Negative results published identically to positive ones. Disproving a weak assumption moves the commons forward just as fast as confirming a strong one.

---

## P1 Physical Validation Outreach Campaign (Active)

**Status:** Three-channel recruitment initiated for external participant engagement. See [Issue #278](https://github.com/jesseray718/openroot/issues/278).

### Why This Matters

The entire digital verification infrastructure existsto serve **one ultimate purpose**: enablingindependent replication of physical aerocement claims by peopleoutside maintainer's controlboundary. Without third-party empirical confirmation, allthermal/energy figures remain OPERATOR-ASSERTED hypotheses regardless howsophisticated hash-chaining infrastructure supports them cryptographically.

We're specifically seeking NightHawkInLight (YouTube creator documenting thixotropic open-cell aerocement methodology) to run actual mixing/permeability testsusing our structured receipttemplate schema because:

1. His documented workmatches exactlywhat we've encoded as provenance anchor in guide catalog (`docs/visual_guides/aerocement_opencell_p1_guide.json` line 56 explicitly cites his methodology)
2. Hands-on experiencewith critical aeration point control, foam stability window determination makes him uniquely qualified eitherconfirm orfalsify reproducibilityclaims
3. Zero obligation modelmeans negative findingscarry samecryptographic weightaspositive ones—both advancecollective knowledge equallywhether throughvalidation OR refutation

### What We Provide

- Complete reproducible protocol (`benefit_extractor_v0.py aerocement-opencell-p1`) including equipment_log_template fields forrecording gel phase masses/volumes, whip RPM/paddle geometry/duration to critical yield
- Structured JSON receipt template (`receipts/p1_receipt_template.json`) capturing cure densitymeasurements at 24h/72h/7d intervals + permeabilitytest method selection + counter-case slot enforcing honest epistemic discipline
- Verification chain infrastructure: once filled receipt hashed into meta-mesh genesis root → creates sealed query record linking empiricalresult todigital provenancegraph → enables anyone(including skeptics) independently re-validate without trustingoriginal operator claimalone

### Defensive Guard Against Template Confusion

All automated processing scripts mustuse `tools/receipt_filter.py` before scanning receipts directory preventing unvalidated templatesfrom beingmistakenforempirical measurements:

```python
from receipt_filter import filter_receipts

valid_receipts = filter_receipts('receipts/')
for path in valid_receipts:
    process_receipt(path)  # Only processes files passing three-layer validation
```

Three-layerdefense: filenamepattern check(PROVISIONAL_DRAFT / TEMPLATE_ONLY), statusfield marker detection(_status contains PROVISIONAL/DRAFT/TEMPLATE tokens), nullmeasurementverification requiringfilled xanthan_gm AND permeability_test.methodfields before consideringfile validated.

### Quick Start for Potential Participants

```bash
git clone https://github.com/jesseray718/openroot.git
cd openroot
python3 tools/benefit_extractor_v0.py aerocement-opencell-p1 | tee my_experiment_notes.txt
# Follow steps literally...fill receipts/nighthawk_studio_p1_receipt_PROVISIONAL_DRAFT.json 
# with real numbers—not estimates...hash resultvia providedverifier script...submit PRagainst mainbranchunder contributions/nighthawk-validation/
```

No editorialchanges requested—onlymathematical consistencychecks duringreview process. The architectureenables participationwithout requiringpermission/approvalworkflow bottlenecksslowing organicgrowth cycles.

---

## Ecosystem Components (What Exists Beyond This Repo)

| Component | Role | Status |
|-----------|------|--------|
| openroot-dossier | Sealed dossier generation + OTS proof logs (233+ confirmed) | Operational |
| wisdom-scaffold | Sovereign Wisdom Node engine | Active (PR #30) |
| agapenet | Decentralized cooperative network benchmark | Active (PR #5) |
| OptiPlex 3060 Hub | RAPL metering, local crew (Qwen2.5-Coder-14B), cron oscillators | Live |
| Galaxy A15 Edge Node | Offline tidbit verification via Tailscale SSH | Live |

Each supports the central thesis: make knowledge countable, tamper-evident, reproducible, free from cloud lock-in.

---

## Licensing & Contribution

Software: GPL-3.0. Design docs moving toward CC-BY-SA-4.0 compatibility with explicit separation of code/hardware/docs/test-data.

If you find an error in the math, a flaw in verification logic, or a cleaner way to measure permeability in foamed cement—open an Issue. Reproducibility matters more than endorsement.

---

## Honest Limitations

This repo does NOT currently demonstrate:
- Adoption beyond the maintainer's own devices
- Independent reproduction by third parties
- Validated physical aerocement performance
- Proven wealth-regeneration economic models
- Completed ARCHITECTURE.md documentation

What it DOES demonstrate: working asymmetric verification on cheap hardware, measurable hash-chain integrity, and honest epistemic boundaries between measured and hypothesized claims.

That's a real capability. It's narrower than the full vision. The next step isn't more code—it's getting someone else to run P1 and publish raw data.
