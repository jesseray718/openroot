# PHASE 3 — Applications Inventory by Material Class

Convention: every row cites a corpus location where it exists (pod path + locator, or repo file),
basis labels per standing rules. `design_claim` = engineering proposal in corpus but unproven.
`GAP → cheater pod: <topic>` = no corpus cell found (verified by hub query) and none invented.
All structural numbers below are conservative starting values flagged "physical prototype + local
engineer review required before scale" IN-SOURCE (ferrocement_dome_folded_bl.md).

## A. Open-cell aerocement (AC-O-S / AC-O-HS family; k target 0.3–0.6 W/m·K [registry])

| # | Application | Corpus citation | basis |
|---|---|---|---|
| A1 | Buried thermal labyrinth (stack-effect earth cooling) | ingest ed.sqlite#msgs_fts.r17 ("tunnel FILLED SOLID with wet open-cell aerocement… 35°F output at 100°F ambient"); pod_knowledge_fts5.db#r15/r24 "breathing cascade spec v1.1 … PART III design convergence" | design_claim (35°F figure MODEL-PRIOR) |
| A2 | Breathing-cascade buoyancy tower | pod_knowledge_fts5.db#r24 (PART III); aperture-mesh docs/aerocement.md (chimney/stack routing) | design_claim |
| A3 | Passive-solar absorber panel (volumetric blackbody) | hermes_share …/openroot_content_graph via autodossier taxonomy ["aerocement","absorber","blackbody"]; aerospect: ingested r17 "Panel inlet… solar panel (air through volumetric aerocement, 98% absorption, 77°C output)" | design_claim; 98%/77°C MODEL-PRIOR |
| A4 | Desiccant-preconditioned airflow regenerator | ingested.sqlite#msgs_fts.r6 ("Desiccant: intake, before") + r17 hard constraint #2 | design_claim |
| A5 | Evaporative-cooling media | openroot_content_graph.sqlite#r9 ("up to 18°C of passive cooling with no mechanical energy input"), #r11 (water-consumption estimate 0.1 m³…) | design_claim; 18°C MODEL-PRIOR |
| A6 | Acoustic baffle | GAP → cheater pod: acoustics-open-cell (no hub hit in walk) | — |
| A7 | Lightweight non-load-bearing infill | registry v2 global rule: families NOT structurally qualified → infill-only use is the sanctioned role | governance-backed |
| A8 | Rooftop radiant panel | docs/aerocement.md night-sky radiative lid concept (thermal_cascade_v2.py RadiativeLid class mirrors) | design_claim |
| A9 | Rainwater slow-drip medium | brief-listed; corpus partial: evaporative media rows imply porosity specs only → GAP → cheater pod: rainwater-slow-drip | — |
| A10 | Root-zone remediation liner | GAP → cheater pod: rootzone-liner (no hub hit) | — |
| A11 | Ferro-insulating formwork | gfrc_open_cell_bl.md §attachment methods (edge channels + timber keys); cardboard geodesic permanent formwork (whitepaper.md "Cardboard" section: Lego flanges = permanent formwork for aerocement) | design_claim |

Existing spec anchors cited by the brief: `labyrinth-cooling`, `cascade-heatbalance`,
`breathing-cascade` → breathing-cascade CONFIRMED at pod_knowledge_fts5.db#r15/r24; labyrinth +
heatbalance confirmed via content_graph + thermal_balance_v63 lineage (bank sha 3cdd17ac…).

## B. Closed-cell aerocement (AC-C-S / AC-C-HS)

| # | Application | Citation | basis |
|---|---|---|---|
| B1 | Buoyancy craft ("cloud9") | golden packet inventory lists cloud9 term w/ 54 hub docs, 9/15 kept (keyword-packet seal receipt, Dec 28 session record); closed-cell = "Excellent dry insulation, almost no vapor movement" gfrc_3d_print_pump.md table | design_claim |
| B2 | Thermal-mass storage tank wall | thermal_cascade_v2.py ThermalBattery (concrete rho 2400, cp 880, U 0.05 insulated cold storage); frontier v2-water sink model (bank fd796fd1…) | design_claim |
| B3 | Insulated hot-water bank | same battery classes + water-target physics (q_water formula, reconstructed) | design_claim |
| B4 | Floating platform / pontoon | closed-cell low-density core per pump doc table; no dedicated cell → GAP → cheater pod: closed-cell-flotation | — |
| B5 | Lightweight dome shell | ferrocement_dome_folded_bl.md GFRC void panels (50–70 MPa comp, 12–20 MPa flex — conservative in-source); whitepaper lattice icosahedron V=10f²+2 | design_claim |
| B6 | Boat hull | openroot_content_graph.sqlite#r71 ("final appearance and performance identical to a ferrocement boat hull") — ferrocement analogue cited, closed-cell hull not directly | design_claim (analogy) |
| B7 | Structural insulation block | registry: closed-cell = structural cores/waterproof layers best-use column; SAFETY STATUS research_material_not_structurally_qualified applies | governance-flagged |

## C. Ferrocement (library/materials set, archived stale-tree copy SEEN)

| # | Application | Citation | basis |
|---|---|---|---|
| C1 | Water tank | ferrocement_master.md (12–25 mm shells, crack control); pneumatic hog-ring labor 4–8× multiplier (§2, observed-claim in-doc) | design_claim |
| C2 | Chicken-wire geodesic dome faces | INDEX.md packages: ferrocement_dome $18,492 / single_dome_pneumatic $18,677; folded-edge BL revision | design_claim (prices DRAFT-status) |
| C3 | Catenary double-skin shell | portland_vs_geopolymer_and_catenary.md (filename-level SEEN; contents not opened this pass) | NEEDS-CITE on read |
| C4 | Underground cistern | content_graph water/cistern threads; thermal mass + waterproof skin = closed-cell + ferro hybrid per B/C tables | design_claim |
| C5 | Boat hull (RC version) | content_graph#r71 direct hit | design_claim |
| C6 | Planter | GAP → cheater pod: ferro-planters (trivial build; low payoff rank) | — |
| C7 | Retaining wall | ferrocement_master thin-shell reinforcement theory extends; no dedicated cell | design_claim (extension) |
| C8 | Stove / oven body | kai9000-gold-v1.pod.sqlite3#rowid 1: "25 kW Rocket Mass…" verdict table (RMH keyword cluster in autodossier taxonomy) | SEEN-verdict-table; 25 kW figure basis=MODEL-PRIOR pending its own falsification pass |
| C9 | Thermal-mass bench (RMH seating) | same RMH cluster + black-locust-rmh repo (pushed 2026-12-27) | design_claim |

## D. 3D-printed GFRC (gfrc_3d_print_pump.md DV.CON.MAT.GFRC.3DP.001, status=hypothesis)

| # | Application | Citation | basis |
|---|---|---|---|
| D1 | Extrude-in-place aerocement panel | pumpability "good when well dispersed"; thixotropic gel + bicarbonate flash-set nozzle ("fluid out, green strength in seconds–minutes") | hypothesis (in-source status) |
| D2 | Ferrocement mold former | printable jigs/formers from same pumpable mix; folded-panel method needs formwork (prototype_folded_bl.md) | design_claim |
| D3 | Geodesic strut alignment jig | whitepaper lattice math (frequency-f panels) + printable tolerance fits | design_claim |
| D4 | Extrusion nozzle/die | hardware side; GAP → cheater pod: nozzle-die-geometry (rheology-window study needed) | — |
| D5 | Robotic placement arm workflow | high-shear pre-mix station as enabling tool; "robotic placement" named in η note | hypothesis |

## E. Mesh/network layer (cross-cutting — every application above becomes a tidbit cell)

- Aperture Mesh pathway record schema [SEEN, README/whitepaper]: task_hash, input_hash,
  output_hash, model, node_id, joules, seconds, prev_seal → seal = sha256(prev_seal + canonical(record)).
- Each Phase-3 application maps to one tidbit cell: {application_id, material_class, spec_citation,
  first_experiment, falsifier}. Semantic-chain coupling: claims columns per SEMANTIC_CHAIN_SPEC_v1 §2.
- Newton Chain sync daemon :8461 (docs/architecture.md) is the replication point for constrained nodes.

## Gap register raised by this phase (cheater pods to build)

1. acoustics-open-cell (A6) · 2. rainwater-slow-drip (A9) · 3. rootzone-liner (A10) ·
4. closed-cell-flotation (B4) · 5. ferro-planters (C6) · 6. nozzle-die-geometry (D4) ·
7. co2-mineralization-curing (Phase 4 row W7 — also NO-HIT in corpus) ·
8. tire-crumb-geo-composite (Phase 4 W6 — NO-HIT) · 9. pv-eol-delamination (Phase 4 W10 — NO-HIT)
