# OpenRoot

**Asymmetric receipt verification for local AI and edge telemetry on low-power devices.**

Verify inference receipts, retrieval evidence, and energy chains in milliseconds — without model weights, GPUs, or re-running inference. A $150 Android phone audits work done on a $300 desktop by transferring ~7 KB.

---

## Quick Start (2 minutes)

```bash
git clone https://github.com/jesseray718/openroot.git
cd openroot

# 1. Verify the toolchain is intact
python3 tests/test_meta_mesh_e2e.py

# 2. List available build kits (shelter, water harvesting, aerocement P1 protocol)
python3 tools/benefit_extractor_v0.py --list

# 3. Read the full P1 validation protocol aloud (or visually)
python3 tools/audio_guide_player_v0.py aerocement-opencell-p1

# 4. Initialize your own sovereign instance (optional, zero dependency)
python3 tools/independent_instance_bootstrap_pure.py init
```

Everything runs offline after clone. No accounts, no cloud, no API keys. Python 3.8+ standard library only.

---

## What This Is

OpenRoot is a verification substrate where:

- **Receipts are sealed, not trusted.** Every claim carries `prev_hash` linkage so any recipient can walk the chain backward to genesis without trusting intermediate parties.
- **Disagreement is architecture.** Opposing interpretations fork from shared roots and remain visibly traceable — divergence becomes signal worth investigating, not noise requiring suppression.
- **Participation compounds.** Anyone can initialize an independent instance, seal their own findings, and publish them back voluntarily. Verified contribution history builds capability naturally. Nobody is obligated to participate; those who do gain accumulated verifiable provenance.

### The Evidence Boundary (Read This First)

| Layer | Status | Basis |
|-------|--------|-------|
| Digital verification stack | **Operational (measured)** | Hash chains, OTS anchoring, cross-device replay all tested |
| Physical aerocement performance | **Hypothesis pending bench** | Thermal/energy figures model-derived, awaiting P1–P5 measurements |
| Wealth regeneration economics | **Operator-asserted hypotheses** | Cost estimates from public data, not validated procurement |
| Thermal vehicle designs | **Engineering sketches** | Parametric CAD exists; physical prototypes not built |

Hashes prove integrity and provenance. They never establish physical truth or producer honesty. This separation is intentional and enforced by design.

---

## Repository Map

```
tools/                      All operational scripts (Python stdlib only)
  benefit_extractor_v0.py     Extract step-by-step build kits from guide data
  audio_guide_player_v0.py    Speak instructions aloud (TTS w/ visual fallback)
  independent_instance_bootstrap_pure.py   Sovereign instance toolkit
  invariant_validator.py      Schema-aware contract enforcement
  fork_manager_v0.py          Fork lifecycle management
  mesh_publisher_v0.py        Voluntary contribution packaging
  receipt_filter.py           Guard against processing unvalidated templates
  receipt_scanner_cronjob.py  Automated periodic integrity scan for new receipts
  offline_bundle_packer_v0.py Package portal + guides for offline deployment
  classify_tiers.py           Knowledge tier classification utility
  context_injector.py         Context injection helper for query pipelines
  fts5_optimized_v1.py        Optimized FTS5 federated hub interface
  observer_infer.py           Inference observation/recording tool
  sync_back_exporter.py       Sync-back export preparation for contributions
  task-loop.py                Task loop orchestration scaffold

docs/visual_guides/          Guide data files (JSON specs + SVG diagrams)
  catalog.json                  Kit registry
  aerocement_opencell_p1_guide.json   P1 physical validation protocol (neat 2:1)
  aerocement_sand_extended_p1_guide.json   P1 sand-extended variant (4:2:1)
  shelter_f1_guide.json         Emergency shelter assembly
  water_harvesting_guide.json   Rainwater collection starter

receipts/                   Measurement templates and sealed results
sealed_query_chain/         Append-only query sealing prototype
fork_examples/              Divergence demonstration (same root, different conclusions)
lexicon/v1/                 36-kingdom namespace registry
systemd/                    Timer/service units for automated receipt scanning
tests/                      End-to-end validation suite (all passing)
```

---

## P1 Physical Validation (Active Recruitment)

The single most valuable next step is **one external person running the P1 experiment** and publishing raw data — positive or negative. See [Issue #278](https://github.com/jesseray718/openroot/issues/278) and [`docs/P1_OUTREACH.md`](docs/P1_OUTREACH.md).

Every physical claim below is testable with consumer instruments under $500:

| ID | Prediction | Instruments |
|----|------------|-------------|
| P1 | Wetted open-cell aerocement labyrinth delivers ≥30 kWh chilled air over 24h at ≤20°C outlet | Thermocouples, flow meter, scale |
| P2 | Matrix discharges ≥15 kWh stored heat into night airflow after fire shutdown | Thermocouples + flow log |
| P3 | Bed pressure drop at 0.05 kg/s is ≤8 Pa | Manometer |
| P4 | 50 m² coated radiator freezes ≥150 kg ice on clear desert night | Mass + temperature |
| P5 | Collector thermal efficiency at 77°C outlet lies in 40–50% band | Pyranometer, ΔT, mass flow |

Negative results published identically to positive ones. Disproving a weak assumption moves the commons forward just as fast as confirming a strong one.

**Template protection:** All automated scanning must pass `tools/receipt_filter.py` before processing receipts — provisional drafts and null-measurement templates are excluded by filename pattern, status field markers, and empty-value checks.

---

## Architecture (One Paragraph)

Append-only JSONL ledgers sealed with compact-JSON SHA256 digests (`sort_keys=True, separators=(",",":")` pinned as canonical form across all writers and verifiers). Each row carries `prev_hash`, payload hash, timestamp, optional OTS receipt. Verification loads read-only via SQLite URI (`mode=ro&immutable=1`), recomputes digests, walks parent-child linkage backward. FTS5 indexes payload content for keyword queries without full-text scan. OTS proofs attach as sidecar `.ots` files; an upgrade timer promotes pending→confirmed when Bitcoin blocks mature. No database server, no API layer — just files, hashes, and Python stdlib.

---

## Ecosystem Components

| Component | Role | Status |
|-----------|------|--------|
| openroot-dossier | Sealed dossier generation + OTS proof logs | Operational |
| wisdom-scaffold | Sovereign Wisdom Node engine | Active |
| agapenet | Decentralized cooperative network benchmark | Active |
| OptiPlex 3060 Hub | RAPL metering, local models, cron schedulers | Live |
| Galaxy A15 Edge Node | Offline tidbit verification via Tailscale SSH | Live |

---

## Honest Limitations

This repo does **not** currently demonstrate:

- Adoption beyond the maintainer's own devices
- Independent reproduction by third parties
- Validated physical aerocement performance
- Proven wealth-regeneration economic models

What it **does** demonstrate: working asymmetric verification on cheap hardware, measurable hash-chain integrity, and honest epistemic boundaries between measured and hypothesized claims.

That's a real capability. It's narrower than the full vision. The next step isn't more code — it's getting someone else to run P1 and publish raw data.

---

## Licensing & Contribution

Software: GPL-3.0. Design docs moving toward CC-BY-SA-4.0 with explicit separation of code/hardware/docs/test-data.

If you find an error in the math, a flaw in verification logic, or a cleaner way to measure permeability in foamed cement — open an Issue. Reproducibility matters more than endorsement.

Maintainer: Jesse Ray McMillen ([@jesseray718](https://github.com/jesseray718)) · OptiPlex 3060 primary node