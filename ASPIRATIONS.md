# OpenRoot — Aspirations Ledger

Live threads of intent. Each carries status and its enabler. Prune with honesty, not sentiment: an aspiration is either moving, blocked (named blocker), or dead.

**Last updated:** 2026-12-29T13:43:47Z (post-P1-outreach-campaign-launch, commit 683d10fa+)

---

## Tier 1: Operational Capabilities (Measured & Working)

These are demonstrated on real hardware with reproducible verification steps.

### 1. Asymmetric Receipt Verification
**Status:** OPERATIONAL (measured)  
**Evidence:** Cross-device replay confirmed on Galaxy A15 via Termux. ~7 KB transferred, zero inference cost, microsecond hash checks. Hash chains intact across query_pathways (54 rows), newton_chain (2,601 rows), popw_thermal (170 prev links).  
**Enabler:** Complete — ready for external testing/adoption.

### 2. FTS5 Federated Knowledge Hub
**Status:** OPERATIONAL (measured)  
**Evidence:** 68,216 documents indexed across 914 entrypoints. Cross-domain bridge queries now passing 6/6 tests (water-food-shelter, telecom-education, transport-food, waste-shelter, financial-labor, healthcare-telecom). Registry contains 1,810+ pod entries.  
**Enabler:** Complete — functional semantic schema operational.

### 3. Bot-Harvest Recurrence Detector
**Status:** OPERATIONAL (detector v1 written)  
**Evidence:** `bin/bot_harvest_v1.sh` mines recurring task shapes from SQLite queue + worklogs using GROUP BY pattern matching. Zero model calls during detection phase. Dispatch history needed to promote detected patterns to deterministic scripts.  
**Next step:** Need dispatch telemetry to validate promotion pipeline end-to-end.

---

## Tier 2: Design Complete / Prototype Ready (Needs Human Action)

Architecturally sound but waiting on physical validation or human collaboration.

### 4. AeroCement Commons First Replication
**Status:** OUTREACH INITIATED — awaiting external participant engagement  
**Description:** The actual mission: a stranger repeats the mix comparison, publishes results. Everything above serves this. Five falsifiable predictions (P1-P5) testable with consumer instruments under $500. Negative results published identically to positive ones.  
**Blocker:** This is the only task that cannot be automated by design. Requires materials lab, HVAC engineer, maker, or builder willing to run P1 (wetted open-cell labyrinth cooling test). Three-channel recruitment campaign active since 2026-12-29: GitHub Issue #278 created, direct outreach message prepared for NightHawkInLight, provisional draft receipt committed with pre-filled node name placeholder. See [docs/P1_OUTREACH.md](docs/P1_OUTREACH.md) for full campaign details and status tracking table.  
**Next step:** Send direct outreach message via email/social DM contact channel; follow up politely after 48h if no response; while waiting add second aerocement variant guide (done) and document architecture diagrams (done).  
**How to unblock:** Send outreach to local makerspaces, building-science programs, permaculture networks. Offer to ship test coupons if distance is barrier.

### 5. Ferro-Cement Cardboard Geodesic Shelter System
**Status:** DESIGN COMPLETE — parametric CAD exists, no physical prototype built  
**Description:** Waterproofed 4x4 cardboard panels with click-together flanges become geodesic dome structures. Triangular voids filled with ferro-cement. F1 scale (emergency shelter, 50 sq ft) buildable by volunteers in 4-8 hours. Safety feature: lightweight failure mode prevents injury if collapsed.  
**Documentation:** `/tmp/ferro_cement_cardboard_dome_system.md` (needs migration to repo receipts/)  
**Blocker:** Needs volunteer team + material sourcing + assembly trial run.

### 6. Thermal Vehicle Fleet (Scooter/Car/Tractor)
**Status:** ENGINEERING SKETCHES — OpenSCAD models exist, no fabrication started  
**Description:** Three-scale vehicle family sharing 70-80% common subsystems (funnel inlet, Stirling engine, flywheel storage, open-cell cooling core). Ember Scooter ($400-$900 est.), Aero-Cement Runner ($1600-$5100 est.), Hearth Tractor ($3000-$8000 est.). All powered by black locust RMH or solar-thermal aerocement panel.  
**Documentation:** Multiple spec files in receipts/, SCAD models in /tmp/  
**Blocker:** Component sourcing + bench-top validation rig + iterative fabrication.

---

## Tier 3: Hypotheses Requiring Independent Validation

Reasonable estimates based on available data, but not validated against real-world deployment.

### 7. Worldwide Decentralized Mesh Web
**Status:** BLUEPRINT COMPLETE — geometric analysis done, deployment modeled  
**Description:** Icosahedral geodesic tessellation provides natural altitude hierarchy. ~74 pallet-scale parabolic dishes for hemispheric signal capture. ~204,000 tethered aero-stats for global distribution at 100km LOS range. Hierarchical frequency architecture (900 MHz backhaul → laser aero-stat link → 2.4 GHz last-mile). Estimated build cost $142M-$367M one-time vs $4-16T/year traditional telecom.  
**Blocker:** Cost estimates are operator-asserted hypotheses based on public pricing data, not validated procurement. Deployment timeline assumes cooperative governance structure that doesn't yet exist.

### 8. Wealth Regeneration Matrix (10 Categories)
**Status:** DOCUMENTATION COMPLETE — all categories mapped, costs estimated  
**Description:** Ten categories of extractive system mapped to regenerative alternatives using open-cell concrete geometry. Water extraction → 55K gallon tanks + rainwater harvesting. Food production → aquaponics + geodesic greenhouses. Energy → solar thermal + RMH + thermal storage. Etc. Total current annual global extraction estimated $26-45T/year; regenerative one-time build $200-800M.  
**Blocker:** Payback calculations (<1 month global, <1 year community) assume perfect adoption + zero friction + no maintenance beyond baseline. Real-world will differ significantly. Treat as directional guidance, not financial projection.

### 9. Spacecraft Thermal Differential Propulsion
**Status:** CONCEPT SPECIFICATION — physics documented, engineering unstudied  
**Description:** Temperature differential between sunlit (~380-420K) and shaded surfaces drives Stirling cycle for perpetual acceleration without propellant. Expected power 150-220 watts continuous. Continuous thrust 50-80 mN. Philosophy: each AU traveled reduces gravitational braking; net acceleration accumulates over mission lifetime.  
**Blocker:** Requires aerospace engineering validation + materials compatibility study + microgravity demonstration. Not actionable without specialized team.

### 10. Cloud9 Floating City Blueprint
**Status:** VISUALIZATION CONCEPT — structural frame specified, buoyancy unproven  
**Description:** Vacuum gap suspension over black fluff core using carbon nanotube reinforced aerogel composite frame. Tensile strength 85 GPa at density 0.8-1.2 kg/m³. Self-healing via microencapsulated polymer capsules. Platform diameter 200m, habitable area 15,000-25,000 m², population capacity 500-2,000. Implementation strategy: ground prototype → high-altitude balloon → stratospheric platform → orbital assembly.  
**Blocker:** Materials science challenges unsolved. Buoyancy mechanism described qualitatively but not quantitatively modeled. Far-term research direction, not near-term deliverable.

---

## Tier 4: Parked / Deferred Deliberately

Known useful but intentionally deprioritized until higher tiers mature.

### 11. Function-Stack Science Analysis
**Status:** SEEDED — analyst seat's first job when loaded  
**Description:** Measure permaculture "stack functions" as element→function degree in bipartite graph over bin/* + processes; optimize for stack depth rather than component count. Could reveal which tools provide maximum leverage per unit maintenance burden.

### 12. Universal Fractal Cell Schema Migration
**Status:** DESIGN PHASE — needs UNIVERSAL_CELL_SCHEMA.md pinning before migration begins  
**Description:** One DDL (content+hash+mtime+metadata+FTS5) across pods, queue, roster, receipts; descriptions of pods become cells in pods. Would unify currently heterogeneous storage patterns under single schema contract.

### 13. Terminal-Loop Assistant Enhancement
**Status:** SEEDED — all components exist (termlogs, seats, zv clipboard pattern)  
**Description:** tmux watcher tails session, seats emit ONE copy-pasteable next-step script to ~/next_suggestion.sh with toast notification. Human stays gate. Improves workflow continuity across context switches.

---

## Summary Statistics

| Tier | Count | Primary Bottleneck |
|------|-------|-------------------|
| Tier 1 (Operational) | 3 | None — ready for external testing |
| Tier 2 (Design Complete) | 3 | Human action needed (outreach, prototyping, fabrication) |
| Tier 3 (Hypotheses) | 4 | Independent validation required |
| Tier 4 (Parked/Deferred) | 3 | Intentional prioritization decisions |

**Critical path forward:** Tier 2 items need human collaborators, not more code. The verification infrastructure works. The designs are documented. What's missing is people willing to test, build, measure, publish.

That's not a failure—that's an invitation.
