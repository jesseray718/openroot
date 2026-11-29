> **Status: working draft, committed 2026-11-28.** The version line below calls this a sealed draft; it is not sealed yet. The hash line is a placeholder, and no performance figure in this text has been measured.

# AEROCEMENT COMMONS
## A Whitepaper on the Open Fabrication Platform and the Distributed Design Ledger

**Version 0.1 — Sealed Draft**
*Hash of this document: [to be computed at seal time]*

---

## 1. Abstract

Aerocement Commons defines two interlocking systems:

1. **The Material Platform** — a fabrication technology built from one feedstock (cement, alkali-resistant glass fiber, thixotropic surfactant gel, water) processed by one machine (a rotor-stator high-shear mixer) under one control method (fill-line gauging), deliverable by casting or 3D printing with spatially graded porosity. The platform performs approximately fifty distinct engineering functions currently served by manufactured plastics, purchased foam, powered HVAC equipment, and multi-part assemblies — the majority of them passively, with no moving parts and no supplied energy.

2. **The Design Ledger** — an immutable, uncensorable, distributed registry of appropriate open-source hardware, holding content hashes, authorship seals, version lineages, and verification receipts rather than hosted files, with payloads replicated over peer-to-peer networks and quality governed by a social curation layer.

The thesis of this paper: **geometry replaces machinery, and cryptography replaces custody.** Shelter, water, energy conversion, and manufacture become local, verifiable operations on local minerals; the knowledge that enables them becomes permanent, forkable, and owned by no one.

---

## 2. Problem Statement

### 2.1 The Dependency Problem
Modern infrastructure is insulin-dependent: buildings die when power stops, water systems die when chemicals stop, manufacture dies when supply chains stop. Approximately a billion people live in inadequate shelter and billions more lack safely managed water, cooling, or sanitation. Every one of these deficits is currently addressed by *products and utilities* — things that must be purchased continuously — rather than by *systems* that operate from local inputs.

### 2.2 The Custody Problem
Appropriate-technology knowledge — designs for windmills, pumps, filters, thermal systems, printers, appliances — is currently trapped in custodial platforms: video hosts that delist, design sites that erase, journals that paywall, repositories that vanish. Knowledge required for survival is hosted under terms that permit its removal. There is no permanent, verifiable, community-owned registry for the engineering inheritance of humanity.

### 2.3 The Reproducibility Problem
Even where hardware designs are published, they are published as artifacts (drawings, STL files, PDFs) rather than as *code*. Artifacts cannot be diffed, tested, forked, or verified. Hardware has never acquired software's core superpower: convergent, verifiable, attributable evolution.

---

## 3. The Material Platform

### 3.1 Process Fundamentals

**Mixing.** A rotor-stator high-shear mixer disperses a gaseous phase into a thixotropic surfactant gel carrier. While sheared, the gel is fluid and cell formation proceeds; when shear stops, the structure freezes. The result is a near-monodisperse population of stabilized voids approaching the random close packing limit (~64% volume fraction) — a controlled lattice rather than incidental porosity. Traditional hand-mixing and paddle-mixing produce wide, chaotic pore distributions with coalesced macro-voids; the stator regime produces packing-theoretical density and uniformity. This is the single most decisive process variable in the system.

**Expansion as instrumentation.** The batch expands as voids are generated. Cell-wall rupture — the transition from closed-cell to open-cell topology — is a percolation transition, and percolation transitions are sharp. Therefore, for a consistent batch size, **a line marked on the mixing container is a complete and sufficient process controller**: stopping the mix before the line yields closed-cell material; continuing past it yields open-cell material. CPF (cell packing fraction) is tunable by placement of the stop line. No laboratory instruments, no sampling, no cure-time delays. The metrology is inherent in the vessel.

**Morphology = function.**
- **Closed cell** (walls intact): buoyant, insulating, crushing-energy-absorbing. Sealed micro-cells mean no convection, no gas migration, and progressive rather than catastrophic failure. This is syntactic-foam logic in a mineral matrix.
- **Open cell** (walls ruptured, capillary-interconnected): wicking, breathable, heat-exchanging, filtering. The capillary network transports fluids without pumps and presents enormous internal surface area for thermal exchange.
- **Transition band** (partially percolated): a graded interface material that bonds dissimilar porosities without a delamination plane.

**Reinforcement.** Thin-section structural skins use glass-fiber reinforcement with **minimum 20% zirconia (ZrO₂) alkali-resistant glass**. Ordinary E-glass dissolves in cement's alkaline pore solution (pH ~12.5–13.5); high-zirconia AR-glass resists that attack, converting a 5-year material into a 50-year material. GFRC thin shells (10–20 mm) carry tension and impact, arresting the cracking that plain cement cannot survive. Crack-arrest thus operates at two length scales: fiber at the millimeter scale, cell geometry at the micro scale.

### 3.2 The Printing Extension

The 3D printer adds the one capability casting cannot provide: **spatially graded porosity within a single object**. By varying shear, surfactant dosing, and stop-line behavior per deposited voxel or layer, a printed artifact can be:

- dense where load-bearing,
- closed-cell where insulation or flotation is required,
- open-cell capillary where fluid transport or heat exchange is required,
- transition-graded between zones, with no bonded interface anywhere.

Functionally graded single-pour artifacts — bone logic at building scale. Every other composite in industry is assembled and fails at its joints; printed graded aerocement has no joints.

### 3.3 Function Inventory (Condensed)

| Domain | Functions |
|---|---|
| Structural | walls, thin-shell vaults, foam-sandwich panels, graded beams, impact/blast attenuation, seismic hysteresis, floating foundations, interlocking blocks |
| Thermal (passive) | thermal mass storage, superinsulation, solar absorbers, stack-effect ventilation, night-sky radiative cooling, thermal diodes, phase-buffer walls, earth-tube preconditioning |
| Fluid/hydraulic | dew harvesting, passive irrigation, graded filtration cascades, evaporative coolers, solar stills/desalination, constructed wetlands, first-flush water handling |
| Energy conversion | boiler cores with capillary working-fluid channels, counterflow heat exchangers, Stirling regenerator housings, TEG mounting with graded flux routing, flywheel containment, venturi stacks, concentrator substrates, heat buffering |
| Habitat | complete passive shelter shells, root cellars, aquaponic tanks, cisterns with integrated filtration, greenhouses, composting sanitation, electronics trenching |
| Marine | hull sections, pontoons, buoys, deep-rated flotation (pending coupon validation), reef modules |
| Manufacturing | lost-form molds, acoustic tuning (Helmholtz arrays), tooling and jigs, repair-in-place with continuous pore structure across joints |

**Highest-leverage function:** the complete passive shelter shell — because it is the container and multiplier of all others, and because infrastructure built from local minerals cannot be sanctioned, embargoed, grid-failed, or priced out from under its occupants.

### 3.4 Known Limits (Honest Bounds)

- Tension-dominant members require GFRC skinning or post-tensioning; fiber mitigates cement's tensile weakness, does not erase it.
- Curing requires moisture control in arid climates (print-enclosure misting).
- Closed-cell structures exposed to fire require vent paths (steam pressure).
- Hard-vacuum retention per-cell is an open empirical question (gas diffusion through the matrix is slow but nonzero).
- All depth-rated and pressure claims remain hypothesis until coupon-tested.
- Capillary structures exchange and leak; they are exchangers, not pressure vessels.

### 3.5 Verification Doctrine

Every performance claim carries a receipt: batch record (mix regime, stop-line position, ambient conditions), coupon test (density, float test, thermal cycle, crush), and a sealed measurement log. Claims graduate from *reasoned* to *measured* by coupon, never by publication. A minimal decisive experiment exists for each core claim — e.g., three coupons under three mixing regimes (hand-stir / paddle / stator), sectioned and imaged, proving the stator advantage in one afternoon.

---

## 4. The Design Ledger

### 4.1 Architecture

Three strictly separated layers:

**Layer 1 — The Chain (immutable).** An append-only, hash-linked, distributed ledger anchoring only what must never change:
- content hashes of design payloads,
- authorship seals (signed claims of authorship),
- version lineage (design X revision 4 descends from revision 3 by signed diff),
- verification receipts (coupon results, hash-anchored),
- license attestations (the design is open, under stated terms, provably from its creation).

The chain stores pointers and seals, **never payloads**. Anchoring cost stays trivial; immutability covers exactly the facts that require it: who authored what, when, descending from what, tested by whom.

**Layer 2 — The Payload Swarm (resilient).** Design files, firmware, parametric source, g-code, documentation replicate over content-addressed peer-to-peer networks (IPFS-class, torrent-class, Syncthing-class meshes). Any node can host any subset; content is verified against its chain-anchored hash; no host is authoritative; deletion by any single party is ineffective.

**Layer 3 — The Curation Layer (dynamic).** Human and automated review living *above* the chain: quality gates, sign-offs, benchmarks, disputes, forks. Curation is mutable and social; the chain records what curation decided, not the decisions' permanence. Gate first, receipts after.

### 4.2 Design-as-Code Requirement

Registry entries must be **parametric code, not artifacts**. A thermal-cascade flywheel enters the registry as a generator (dimensions, materials, print profiles as variables), not an STL. Consequences:
- every improvement is a diff,
- every diff is hashable and attributable,
- every build is reproducible,
- hardware acquires convergent, verifiable, forkable evolution — software's superpower, transferred to matter.

### 4.3 The Two-System Coupling

**Evolving platform** (software): design generators, slicers, thermal calculators, the registry itself. **Evolving infrastructure** (hardware): flywheels, belts, reengineered appliances, mixers, printers — each seeded by the platform, each improvement returned to the platform as diffs and receipts. The ledger is the package registry with a permanent changelog binding the two. Improvements to infrastructure improve the platform that produces infrastructure: a bootstrap loop.

### 4.4 Threat Model Addressed

| Threat | Mitigation |
|---|---|
| Takedown / censorship | No authoritative host; payloads swarm-replicated; anchors on immutable chain(s) |
| Silent substitution | Content hashes anchored at authorship; any altered file fails verification |
| Authorship appropriation | Signed seals establish provable priority without revealing identity if pseudonymous |
| Quality collapse / spam | Curation layer + gate-first admission; chain records verdicts, never enforces them |
| Custodial extinction | Payload survival requires only one interested node anywhere |
| Fork fragmentation | Lineage on chain makes forks navigable; divergence is visible and attributable |

### 4.5 Bootstrapping Path (Minimal Viable Registry)

1. Seed with one real artifact: the thermal-cascade flywheel as parametric code.
2. Anchor its hash via OpenTimestamps (v0; upgradeable to a dedicated chain without migration — the anchors are the registry).
3. Publish generator + print profiles + coupon-test procedure; record first receipts.
4. Extract ledger requirements from the real workflow, not the abstract.
5. Grow by contribution pressure from people who *need the shelter*, not from design-first idealism.

The registry grows out of a working repo, as git grew out of Linux.

---

## 5. System Synthesis

The material platform and the ledger answer each other's deepest weakness:

- The platform's weakness: any fabrication knowledge can be suppressed, lost, or enclosed. **The ledger makes it permanent and verifiable.**
- The ledger's weakness: a registry of untested novelties is a curiosity. **The platform supplies humanity-serving, receipt-backed content** — shelter, water, energy — that justifies the registry's existence.

Together: **verifiable knowledge, decentralized execution, local minerals, permanent inheritance.** A civilization-scale appropriate-technology commons in which anyone may build, everyone may verify, and no one may remove.

---

## 6. Roadmap

| Phase | Scope | Exit criterion |
|---|---|---|
| 0 — Receipts | Coupon experiments: 3-regime mixing comparison, closed/open validation, GFRC skin bond, thermal-cycle survival | Core material claims measured, sealed |
| 1 — One Artifact | Thermal-cascade flywheel as parametric code; OTS-anchored; printable; tested | First registry entry with full lineage |
| 2 — Shelter Proof | One passive shelter shell built from platform functions 9–23, 32 | Occupied structure, zero supplied energy for thermal/water functions |
| 3 — Registry | Curation layer, admission gates, fork navigation on chain | Third-party contributions accepted and verified |
| 4 — Scale | Regional replication by independent builders; ledger review battle-tested | Survival of a hostile takedown attempt with zero knowledge loss |

---

## 7. Doctrine (Summary Lines)

1. **Geometry replaces machinery** — passive function from form, not energy.
2. **Cryptography replaces custody** — verification replaces trust in hosts.
3. **Gate first, receipts after** — claims earn status by measurement.
4. **Payload never in the chain** — anchors and seals only.
5. **Design is code** — parametric, diffable, forkable, reproducible.
6. **One feedstock, many functions** — supply-chain minimalism is a survival function.
7. **Local minerals, permanent knowledge** — nothing needed to rebuild can be removed, nothing removable is needed to rebuild.

---

## 8. Status of Claims

Claims in Section 3 are grounded in established materials science (percolation transitions, random close packing, AR-glass alkali resistance, GFRC thin-shell practice, syntactic foam mechanics) combined with process observations from the developer's fabrication practice. Function-specific performance figures are intentionally omitted pending Phase 0 receipts; this whitepaper asserts mechanisms, not magnitudes. All persons reproducing this work should treat magnitude claims as open until coupon-tested per Section 3.5.

*End of document.*
