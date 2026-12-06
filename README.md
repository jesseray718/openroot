# OpenRoot

[![Whitepaper](https://img.shields.io/badge/whitepaper-v0.1%20draft-b8ed91)](docs/AEROCEMENT_COMMONS.md)
[![Status](https://img.shields.io/badge/status-experimental%20%C2%B7%20evidence%20before%20assertion-orange)](#current-evidence-boundary)
[![CI](https://github.com/jesseray718/openroot/actions/workflows/main.yml/badge.svg)](https://github.com/jesseray718/openroot/actions/workflows/main.yml)
[![Markdown links](https://github.com/jesseray718/openroot/actions/workflows/markdown-links.yml/badge.svg)](https://github.com/jesseray718/openroot/actions/workflows/markdown-links.yml)
[![Newton chain validate](https://github.com/jesseray718/openroot/actions/workflows/newton-chain-validate.yml/badge.svg)](https://github.com/jesseray718/openroot/actions/workflows/newton-chain-validate.yml)
[![Code license: GPL-3.0](https://img.shields.io/badge/code-GPL--3.0-blue)](LICENSE)
[![Docs license: CC BY-SA 4.0](https://img.shields.io/badge/docs-CC%20BY--SA%204.0-lightgrey)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/jesseray718/openroot?display_name=tag)](https://github.com/jesseray718/openroot/releases)
[![Open issues](https://img.shields.io/github/issues/jesseray718/openroot)](https://github.com/jesseray718/openroot/issues)
[![Last commit](https://img.shields.io/github/last-commit/jesseray718/openroot)](https://github.com/jesseray718/openroot/commits/main)
[![Landing page](https://img.shields.io/website?url=https%3A%2F%2Fjesseray718.github.io%2Fopenroot%2F&label=landing%20page)](https://jesseray718.github.io/openroot/)
[![Discussions](https://img.shields.io/badge/discussions-open-blue)](https://github.com/jesseray718/openroot/discussions)

<!-- AEROCEMENT-COMMONS-CORE-2026-11-28 -->
## The goal: AeroCement Commons

**Geometry replaces machinery. Cryptography replaces custody.**

OpenRoot exists to build **AeroCement Commons**: an open fabrication platform that turns shelter, water, cooling, energy conversion, and manufacture into local operations on local minerals, plus a permanent, verifiable registry of the open designs that run on it. Everything else in this repository, including the knowledge pods, retrieval, sealed ledgers, receipts, tidbits, sync mesh, and energy accounting, is infrastructure that serves that goal. None of it is the goal.

## What This Is

OpenRoot is an offline-first system for making knowledge **measurable, verifiable, and reusable without recomputation**. Knowledge is decomposed into sealed "tidbits" — small units (a fact, a procedure, a parameter, a piece of code, a correction) with deterministic IDs (`t:<blake3_hex>`), stored in per-file SQLite cells carrying BLAKE3/SHA-256 hashes, mtime, and metadata, and indexed by a full-word FTS5 index so retrieval happens in milliseconds with no AI in the loop.

Everything answers to one rule: **a claim is either measured or it is a design claim.** Measured results carry receipts — timestamps, hashes, and energy figures — that another node can independently verify. Design claims are labeled as such until proven.

## What It Can Do Today (measured, basis=receipts)

- **Millisecond retrieval over ~67 pods**: flood queries BM25-rank unique cells across the pod corpus and assemble an evidence dossier in seconds (`bin/flood_harvest_v1.sh`, `bin/fts5_bm25_dossier_v2.py`).
- **Sealed pathway chains**: every retrieve-generate-critique-revise cycle is hash-chained into a JSONL ledger; a verifier replays the chain and attests RECOMPUTE_MATCH with zero mismatches (`bin/verify_pathway_chain_v2.py`, `bin/recompute_pathway_attest.py`).
- **Cross-node verification**: two nodes over Tailscale reached 29/29 verified chain entries (chain head `ec86a92b...`, 2026-12-03). A phone (a15) has verified a sealed dossier from a server with zero recompute and no generator contact.
- **One pinned hash rule everywhere**: all six dossier-hash sites converge on blake2b-256 over canonical JSON (PR #181, 2026-12-04). Pre-fix artifacts mismatch by design — a documented epoch boundary.
- **Energy-accounted work**: RAPL counters measure real Joules per pipeline step and are sealed into the receipt; OpenTimestamps anchors records to Bitcoin for externally verifiable proof.
- **Governance in-band**: every merge, push, and recovery leaves a receipt in WORK_LOG.md; a green-checks-then-squash-merge toolchain now runs the release process itself (PR #183).

## The Vision

The end state is a **worldwide cooperative workflow where everyone builds one thing together**: an immutable, distributed registry of proven knowledge anchored to physical open hardware — shelter, heat, water, and compute as local operations on local minerals. Sealed pathways mean the work anyone verifies anywhere is trusted everywhere, so no participant ever recomputes what another has already proven. Energy-accounted receipts make the cost of knowledge honest. And the same sealed-packet primitive that crosses a laptop-to-phone link today is designed to cross a mesh network tomorrow, reaching nodes with no cloud, no internet, and no model — only proof.

We are not there yet. What exists today is the substrate: sealed tidbits, verified chains, cross-node receipts, and the toolchain that ships them. Each capability above is a banked step toward the whole.

[Read the whitepaper (v0.1 draft)](docs/AEROCEMENT_COMMONS.md) · [AeroCement material research](https://github.com/jesseray718/aerocement) · [Ledger and receipts](https://github.com/jesseray718/openroot-dossier)

### Two systems, one purpose

**1. The Material Platform.** One feedstock (cement, alkali-resistant glass fiber, thixotropic surfactant gel, water), one machine (a rotor-stator high-shear mixer), one control method (a fill line marked on the mixing vessel), delivered by casting or 3D printing with spatially graded porosity. The design inventory covers about fifty engineering functions now served by manufactured plastics, purchased foam, powered HVAC equipment, and multi-part assemblies, most of them passive, with no moving parts and no supplied energy. The highest-leverage function is a complete passive shelter shell.

**2. The Design Ledger.** A hash-linked registry of appropriate open-source hardware. The chain holds content hashes, authorship seals, version lineage, and verification receipts, never the files themselves. Files replicate over peer-to-peer networks, are checked against their anchored hashes, and are curated by people and tools above the chain. Entries must be parametric code, not drawings, so every improvement is a diff that can be attributed, tested, and forked.

Each system covers the other's weakness. The platform gives the ledger useful, testable content. The ledger keeps the platform's knowledge permanent, verifiable, and owned by no one. Improvements to what gets built return to the registry as diffs and receipts, and the registry improves what gets built next.

**Evidence boundary.** The whitepaper asserts mechanisms, not magnitudes. This repository claims no performance figure for AeroCement. A claim moves from reasoned to measured by coupon test and sealed receipt, never by publication. Depth-rated, pressure, fire, and structural claims stay hypotheses until tested. The whitepaper is an unsealed working draft: its document hash has not been computed.

### How each system in this repository serves it

| Built here | Its job in AeroCement Commons | State |
|---|---|---|
| Knowledge pods and evidence retrieval | Let a builder find checked source material for a mix, a geometry, or a repair offline, on a phone or used computer, with the source attached. | Working locally; results are operator-reported (see status below). |
| Sealed pathways and replay | Reuse a verified answer or procedure without re-deriving it, and refuse it once a correction blocks it. | Working locally; end-to-end acceptance is open. |
| Hash-linked ledgers and OpenTimestamps receipts | Layer 1 of the Design Ledger: tamper-evident, timestamped records of who produced what and when. | Operating on this project's own records; 233 Bitcoin-confirmed proofs were added to the ledger repository on 2026-11-28. No registry design entry has been anchored yet. |
| Corrections gate | The curation layer's rule: gate first, receipts after. A recorded block stops a flawed result from being served. | One correction recorded 2026-11-28. |
| Tidbits | Design as code: the smallest sealed unit that does one thing, with its needs declared. | In design. Not yet published. |
| Sync mesh and phone nodes | The payload swarm: the same files on many devices, so no single host can remove them. | Runs between the maintainer's own devices. Not yet carrying registry payloads. |
| Energy accounting | Receipts that separate measured from estimated energy. | Measured for local computing only. Physical energy accounting needs the material receipts below. |
| Thermal-cascade and rocket-mass-heater research | Candidate first registry entries and the physical systems the platform is meant to build. | Research stage. |
| ACRE | Experimental contribution and exchange concept. Not required to use or contribute. | No value or backing is claimed. |

### Roadmap

| Phase | Scope | Exit criterion |
|---|---|---|
| 0. Receipts | Coupon tests: three mixing regimes compared, closed and open cell validated, GFRC skin bond, thermal-cycle survival | Core material claims measured and sealed |
| 1. One artifact | Thermal-cascade flywheel as parametric code, timestamp-anchored, printable, tested | First registry entry with full lineage |
| 2. Shelter proof | One passive shelter shell built from platform functions | An occupied structure with no supplied energy for thermal and water functions |
| 3. Registry | Curation layer, admission gates, fork navigation | Third-party contributions accepted and verified |
| 4. Scale | Independent regional replication | A takedown attempt that loses no knowledge |

---
<!-- /AEROCEMENT-COMMONS-CORE-2026-11-28 -->

<!-- OPENROOT-STATUS-2026-11-23 -->
## November 23, 2026: working pods, correction retrieval passed, end-to-end acceptance next

OpenRoot is building local-first knowledge pods and correction-aware, sealed answer pathways: preserve evidence, retrieve before generating, and replay valid results without another generation request.

Latest operator-reported local results: tree-to-pod tooling passed a 249-cell sanity run and an 18-cell docs-pod run; G22 retrieval-only acceptance passed all six assertions, including corrective facts present in the packet and zero model requests. An earlier instrumented integration receipt records generation, exact zero-generation replay, and operator-blocked replay. These are different test scopes, not a claim of complete production integration.

Next gates: one metered G22 answer-content test, its pathway/replay/block verification, then AeroCement exhaustive-selection and quality acceptance on its separate lane. Legacy `b3` means BLAKE2b-256, not BLAKE3. Payload stays out of Git; pinned identity-bearing files and existing seals stay unchanged.

[Current status, evidence boundaries, and remaining build list](docs/STATUS-2026-11-23.md) · [Specific questions to resolve through the system](docs/SYSTEM-QUESTIONS-2026-11-23.md)

This is a documentation publication of reviewed receipts and the operator's latest handoff. Newer local-only tooling and receipts have not been independently retrieved or executed by this publication agent. Publishing this page does not deploy them.
<!-- /OPENROOT-STATUS-2026-11-23 -->

### Local capability. Shared knowledge. A distributed commons.

OpenRoot is an open-source appropriate-technology project connecting physical infrastructure, local computing, evidence, and shared contribution. Its ambition is a worldwide web of locally useful clusters: communities able to build, measure, repair, and improve essential systems while sharing what works.

The computer serves the physical outcome—not the other way around. Useful heat, cooling, shelter, water, food, repair, and access to knowledge are the intended benefits.

[Project overview](https://jesseray718.github.io/openroot/) · [Contribute](CONTRIBUTING.md) · [Concrete work](https://github.com/jesseray718/openroot/issues) · [Design-packet template](https://github.com/jesseray718/openroot-design-packet-template)

**The bigger picture:** [OpenRoot as a regenerative commons of energy and knowledge](docs/REGENERATIVE-COMMONS.md) connects AeroCement, the aperture mesh, recursively composable tidbits, reusable pathways, and Agape-centered resilience. It also summarizes the November 27 operator-shared local pod results and their limits.

## The connected architecture

| Layer | Purpose |
|---|---|
| Physical systems | Open designs for locally maintainable appropriate technology, including AeroCement and thermal-cascade research. |
| Local intelligence | Searchable source material, lightweight local computing, and reusable procedures for ordinary phones and used computers. |
| Distributed mesh | Nodes and clusters that exchange designs, evidence, corrections, and useful results, with offline operation as a design priority. |
| Evidence and telemetry | Traceable measurements, assumptions, source identities, calibration records, and independent replication. |
| Contribution ledger | Cryptographic attribution and linked histories of work, review, reuse, and correction; blockchain anchoring or settlement where justified. |
| ACRE | An experimental contribution and exchange concept whose issuance, governance, backing, and redemption rules require explicit verification. |

These layers describe the intended system. They are not a claim that a worldwide deployment or complete integration already exists.

Agape, permaculture, and shared credit guide the design: integrate compatible functions, preserve useful yield, accept feedback, reduce waste, and serve people with the fewest resources first.

## Physical technology is central

[AeroCement](https://github.com/jesseray718/aerocement) is a material-family research program, not one universal recipe. Material architecture, formulation, curing, geometry, and test conditions must accompany results.

The thermal-cascade design thesis includes carbon-infused open-cell AeroCement absorber concepts, desiccant-preconditioned incoming air, wet porous heat-and-mass exchange, and separate hot and cold reservoirs. The documented breathing arrangement is open and one-pass: air is exhausted after useful exchange, rather than assumed to recirculate through the desiccant. Blackbody language describes an absorber design aim, not a certified absorptance or system efficiency.

Related work includes [Black Locust / rocket-mass-heater research](https://github.com/jesseray718/black-locust-rmh), thermal storage, repairable hardware, and community-scale infrastructure. Each subsystem needs its own evidence; combining proposed functions does not establish combined performance.

Physical records should distinguish design thesis, calculation, simulation, instrumented measurement, and independent replication. Energy accounting must include environmental inputs, parasitic loads, losses, storage changes, and uncertainty. Nothing here is structural, combustion, pressure-vessel, potable-water, or electrical safety certification.

## Preserve work instead of paying for rediscovery

The zero-cost-recompute ambition is to make useful work reusable at the lowest practical marginal cost—not to claim literally free computation or energy.

The intended workflow is:

1. Identify a local need and retrieve relevant source evidence.
2. Reuse a checked method or result when its conditions apply.
3. Recompute or experiment when inputs, dependencies, or confidence require it.
4. Preserve the method, inputs, evidence, limits, and attribution.
5. Share a portable packet that another node can inspect and use.
6. Propagate corrections without erasing the original record or its credit.

A cache hit is useful only when the result remains applicable. A valid ledger hash is not proof that external evidence is fresh.

## Contribution ledger, telemetry, and blockchain

The proposed contribution record links an artifact and license to its authors, dependencies, tests, measurements, reviewers, replications, and corrections. The Joule Tracking Ledger is the physical-accounting side: distinguish measured from estimated energy, record methods and uncertainty, and connect inputs to useful outputs.

Cryptographic signatures and hashes can support attribution and tamper detection under their verification assumptions. They do not establish sensor accuracy, scientific truth, useful yield, or financial value. A recorded claim can still be wrong.

A blockchain may support shared settlement or external anchoring when participants need it. It is not a substitute for calibration, independent checks, correction handling, or access to the underlying evidence. Local evidence access and useful participation should not require buying a token.

## ACRE: keep recognition, measurement, and exchange distinct

ACRE belongs in the broader architecture, but contribution recognition, physical energy accounting, and transferable exchange claims are different things.

Historical repository material discusses token experiments and anchoring. This README does not verify current contracts, balances, issuance, backing, redemption, regulatory status, or economic sustainability. Any operational proposal needs published rules, audit evidence, dispute handling, and safeguards against duplicate or fabricated claims. No token value or return is promised.

## Start with a reproducible component

From a checkout containing the example, with Python 3.10 or newer:

```bash
python3 examples/pathway-cache-behavior/demo.py
python3 examples/pathway-cache-behavior/demo.py --self-test
```

[Source, instructions, observations, and limitations](examples/pathway-cache-behavior/README.md). The published example documents four cases and seven tests using disposable fixtures. Once the source is present, it needs no network, model server, API key, or private database. It does not execute recorded workflow steps.

It characterizes ledger-integrity behavior and its distinction from external evidence freshness. It is a component demonstration, not proof of the complete distributed system.

## Current evidence boundary

| Area | Current public-entry claim |
|---|---|
| Component behavior | Published executable example with documented observations and limitations. |
| Correction-aware retrieval and reuse | G22 retrieval acceptance reported locally; earlier instrumented generation/replay/block receipt reviewed. Current metered content test and actual-route acceptance remain open; see the dated status above. |
| Cross-device offline pathway | Transfer and component work do not establish complete disconnected reuse. |
| Physical systems | Preserve the documented designs; require configuration-specific measurement and replication for performance claims. |
| Independent clusters | Intended adoption model, not an established worldwide network. |
| ACRE economics | Experimental concept; this page establishes no financial backing or value. |

A useful next demonstration joins the layers: one bounded experiment, a source-linked signed evidence packet, independent reuse on a second node, and a correction that reaches that node without losing attribution. Any experimental contribution credit should reference that evidence without implying unverified monetary or physical backing.

## Find the existing work

- [Dated implementation status and remaining build list](docs/STATUS-2026-11-23.md).
- [Questions to resolve through source retrieval and receipted acceptance](docs/SYSTEM-QUESTIONS-2026-11-23.md).
- [Start here](STARTHERE.md) and [contribution guide](CONTRIBUTING.md).
- [Recovered dossier compiler: usage, dependencies, and limitations](docs/recovery/COMPILED_DOSSIER_V2.md).
- [Pathway-cache component example](examples/pathway-cache-behavior/README.md).
- [Project vision](docs/REGENERATIVE-COMMONS.md): design arguments require their own evidence review.
- [Previous README and detailed historical rollout notes](https://github.com/jesseray718/openroot/blob/2563eae80a885973740615b0a680bad19a6378c3/README.md): retained in Git history, not promoted to current verified results.

## Bring one useful improvement

Reproduce a test, report a retrieval miss, document a failed mix, calibrate a sensor, review an energy balance, repair an instruction, or independently replicate a bounded experiment. Include sources, conditions, licensing, limitations, and a clear account of what changed. Keep credentials, private corpora, and sensitive raw telemetry out of public contributions.

[Open an issue](https://github.com/jesseray718/openroot/issues) · [Contribution guide](CONTRIBUTING.md) · [Community standards](CODE_OF_CONDUCT.md)

## Licensing and credit

OpenRoot's documented model is GPL-3.0-only for software and CC BY-SA 4.0 for non-code material. Follow the actual [license](LICENSE), individual file headers, and applicable third-party terms. Preserve contributor attribution. This documentation update changes no license and introduces no token entitlement.

*Engineering as an act of unconditional integration.*

## Recent Milestones
### 2026-12-06
- PoPW release v2026.12.06-popw: QR bootstrap v1, offline manual v1, whitepaper Part IX (Joules a Joule). 5 verifiable chains; 412+ OTS tips; dual-node oscillators live. basis=measured.

### 2026-12-04 — Ship tooling captured in git (PR #183, `568df0f`)
### 2026-12-04 — Dossier hash canonicalization converged (PR #181, `895a39d`)

All six dossier-hash sites sealed to one pinned form: blake2b-256 over canonical JSON (sort_keys, compact separators, ensure_ascii=False, self-excluding). Fresh v1/v2 flood runs attest VERDICT=MATCH; pre-fix artifacts mismatch by design (epoch boundary). Basis: measured.

### 2026-12-03 — Cross-node verified knowledge chain
- Query-pathway ledger verified 29/29 on two independent nodes (server + phone over Tailscale),
  identical chain head `ec86a92b…` — zero-recompute verification with no trust in the producer.
- Attestation chain green: `ah 464661a0…`, `RECOMPUTE_MATCH`, mismatch_count 0.
- Canonical-form tolerance: verifiers accept both compact and spaced JSON serializations
  (root-caused a 25/25 PH digest drift, resolved without rewriting any ledger history).

### 2026-12-03 — Chain tool suite published (PR #179, `da9cb67b`)
- Shipped six payload-free tools: FTS5/BM25 dossier builder, zero-LLM-gated llama.cpp runner,
  hash-chained ledger sync, tolerant v2 verifier, attestation recompute, cross-node verify.
- All 16 CI checks green (ShellCheck, CodeQL, Node CI).
- Hygiene doctrine enforced: machine paths scrubbed to `$HOME`, SSH targets parameterized,
  a large payload-heavy branch rejected at the gate before merge.

### Capability highlights
- Deterministic retrieval dossiers grounded in sealed evidence snippets (BM25 + path priors).
- Hard zero-LLM gate: the runner abstains (`ABSTAIN_NO_PRUNED_EVIDENCE`) unless retrieval
  clears the evidence threshold — no hallucinated answers from thin evidence.
- Energy-aware receipts: RAPL-metered Joules recorded alongside every sealed cycle.
- Federated direction: N nodes can contribute chained records without a central authority;
  drift is detectable by verification, not trust.
