# System Claim v2 — Aperture Mesh Web of Clusters + Build Inventory by Material Class

Date: 2026-12-31 · Bank dir: /home/jesse/openroot/data/falsification_thermal_v1/ (append-only; prior files untouched)
Companion to: FALSIFICATION_PROTOCOL_v1.md (sub-claims F1–F3 unchanged)

## The greatest falsifiable system claim (v2)

A decentralized web of self-contained thermal clusters, each cluster an open-cell
aerocement absorber mass + Earth battery + Stirling differential converter,
networked by an append-only Newton Chain ledger in which every joule of physical
work and every sealed computational pathway is metered (JOC) and attested (ACRE),
built entirely from consumer-grade material classes — such a system delivers
verified mechanical work and passive climate service from sunlight + ambient heat
differentaries, replicable by a zero-budget operator. [CLAIM; components below
carry individual provenance]

Decomposition into independently falsifiable sub-claims:

S1 THERMAL-PHYSICAL (cluster node) — inherits F1/F2/F3 of protocol v1.
   Public-repo discipline check [SEEN]: aperture-mesh/docs/aerocement.md states
   "Stirling eta <= Carnot = 1 - Tc/Th. Realistic 40-60% of Carnot... no cubic
   free-energy claim". NOTE CONFLICT: Kai-9000 prompt (ingested.sqlite r17)
   carries "Passive COP 8,544 | Solar efficiency 93.1%" while the public whitepaper
   deliberately declines those numbers. Falsifier: whichever framing is published
   externally must survive F1 instrumentation; the unrestrained numbers have NO
   meter support anywhere in the corpus [INFERRED].

S2 MESH-ECONOMIC (web of clusters) — surplus flows upward-first; raising the bottom
   tier's floor raises next-generation production without collapsing supply.
   Evidence [SEEN]: bin/agape_cascade_v2.py ("the thesis as simulation", canary
   AGCA2V2): 60 bottom nodes floor 0.02, 30 mid 0.50, 10 top 0.75; cap ABOVE
   supply (v1 bug fixed); R_FRACTION flow-through routed to bottom tier; log-utility
   welfare ln((f+df)/f) computed not asserted. Also lumo handoff (pod.db r32):
   agape_distribution.py LIVE (uplift-first allocator, contributor 3x brake, 10%
   legacy endowment; tests prove inequality drops + cap holds).
   Falsifier: run the sim + the live allocator under adversarial policies; any
   parameterization where floor-raising REDUCES aggregate welfare or breaks the cap
   kills the claim. Physical analogue: one real cluster's surplus demonstrably
   lifts a neighbor cluster's floor. Status: SIMULATION-ONLY for the mesh layer;
   zero physical multi-cluster evidence in corpus [INFERRED].

S3 VERIFICATION-CHAIN (ACRE/JOC) — work-once-seal-once: computational pathways and
   metered joules are hash-chained; ACRE issuance is proportional ONLY to verified
   physical work.
   Evidence [SEEN]: aperture-mesh README + docs/whitepaper.md (pathway record:
   task_hash,input_hash,output_hash,model,node_id,joules,seconds,prev_seal ->
   seal = sha256(prev_seal + canonical(record))); mesh/ Newton Chain ledger +
   sync daemon :8461; acre_ledger.sh (ledger.jsonl genesis-hash chain,
   energy_joules field, validators array); pod.db r35 ("PoPW DeFi Showcase Rail:
   thermal.ledger -> ACRE attestation -> STEP -> bounty board"); joule_leverage_
   analyzer docstring ("ACRE token on verified kWh... Log JSON report for oracle
   submission").
   Falsifier: (a) rewrite/delete any historical ledger entry and show verification
   FAILS (chain integrity); (b) demonstrate any ACRE mint WITHOUT a matching
   metered-joule receipt — one such mint falsifies "proportional to verified work"
   outright. Status: scripts exist; no mint receipts found in indexed corpus
   [NEEDS-CITE before any external claim of operating tokenomics].

S4 MATERIALS-BOUNDARY — the four AeroCement families are RESEARCH categories, not
   structural certifications.
   Evidence [SEEN]: AEROCEMENT_MATERIAL_FAMILIES_V2.md (hermes_share .../
   aerocement-material-family-registry-v2-*): AC-O-S, AC-C-S, AC-O-HS, AC-C-HS;
   every family safety status `research_material_not_structurally_qualified`;
   global rule: "Do not call any family structural, load-bearing, durable,
   waterproof, fire-safe, or code-compliant without appropriate evidence."
   Falsifier: any publication, grant doc, or build using these families beyond the
   stated research intent (coupon-scale thermal response, rheology observation)
   falsifies the governance claim itself.

## Build inventory by material class (corpus-grounded)

OPEN-CELL aerocement (AC-O-S / AC-O-HS; gfrc_open_cell_bl.md;
aerated_nanobubble_gfrc.md; docs/aerocement.md):
  1. Labyrinth tunnel fill — tunnel FILLED SOLID with wet open-cell aerocement,
     air forced through pores, output approaching wet-bulb (35F out at 100F
     ambient is the Kai-prompt model number [MODEL-PRIOR]).
  2. Volumetric solar absorber mass — carbon-infused black-body absorber; same
     mass = absorber + thermal store.
  3. Wick-fed evaporative cooling tunnel + desiccant-carrier breathable shells.
  4. Earth-battery routing: thick low-k volume with high-k channels to Stirling
     hot plate; insulated underground mass storage.
  5. Coupon-scale thermal-response test specimens (registry-intended research).
  Mix basis [SEEN]: xanthan + Dawn-type gel foam ~1.5:1 cement:gel, high-shear
  (stator/blender) bubble refinement, >=20% Zr AR glass added late; target k
  0.3-0.6 W/m.K per hermes_share chunks_fts r12/r30.

CLOSED-CELL aerocement (AC-C-S / AC-C-HS):
  6. Insulation cores and waterproof layers (gfrc_3d_print_pump.md comparison
     table: closed-cell = "Excellent" dry insulation, "Almost none" vapor movement,
     best use "Structural cores, waterproof layers").
  7. Cold Tank B body / night-sky radiative lid substrate (insulated cold storage
     per thermal_cascade_v2.py RadiativeLid/ThermalBattery classes).
  8. Printed structural core infill where vapor barrier needed.

FERROCEMENT (ferrocement_master.md DV.CON.FERRO.MASTER.001; folded_bl; proto):
  9. Geodesic dome shells — 12-25 mm thin reinforced shells, pure-compression
     geometry; hog-ring crews give 4-8x mesh-labor multiplier [SEEN, observed-claim
     in doc, unverified outside corpus].
  10. Folded-edge GFRC void triangular panels + black locust posts/lattice/
      formwork (conservative values: GFRC void panel 50-70 MPa compression,
      12-20 MPa flexural; black locust MOR 14-16 ksi, 80-100+ yr outdoor life —
      ALL flagged in-source as "physical prototype and local engineer review
      required before scale").
  11. Lowest-cash first prototype: folded GFRC void panels + timber frame,
      no labyrinth/solar (BOM table in prototype_folded_bl.md, "few hundred
      dollars"; archived stale-tree copy, prices = 2026 averages).
  12. Indoor steam-cured prefab panels with bolted flange systems; polymer-
      modified slurry + mechanical key joints; hog-ring/wire lacing for
      temporary/adjustable mounts.
  13. Crew tooling: pneumatic hog-ring station BOMs ($18,492 dome / $18,677
      dome+pneumatic / $25,300 crew-50 station — INDEX.md, DRAFT status).

3D-PRINTABLE GFRC (gfrc_3d_print_pump.md DV.CON.MAT.GFRC.3DP.001, status
hypothesis; golden words-pack METHODS includes 3d_print):
  14. Pumpable/vertical-placement prints: thixotropic rheology control + plasticizers
      allow long-distance pumping; bicarbonate accelerator = near flash-set at
      nozzle (fluid out, green strength in seconds-minutes) for robotic placement.
  15. Tuned open-cell extrusions (labyrinth inserts, breathable shells) and
      closed-cell extrusions (waterproof skins, cores) from the same >=20% Zr
      AR-glass base — difference is bubble topology + surfactant/gel package only.
  16. High-shear pre-mix station as the enabling tool (stator motor entrains the
      fine bubble structure both print routes need).

MESH/COMPUTE LAYER (non-cement builds):
  17. Newton Chain ledger + sync daemon (:8461) and Ollama specialists
      plan->execute->verify->seal pipeline (docs/architecture.md).
  18. Cardboard geodesic permanent formwork: opposite corrugation + silicone-
      acetone membrane + Lego flanges carrying aerocement (docs/whitepaper.md).
  19. JOC metering + ACRE attestation rails: acre_ledger.sh hash chain;
      esp32/ edge pathway programmer (repo layout [SEEN]; function-level detail
      NOT read — NEEDS-CITE before use).

## Provenance summary

SEEN: all file-level citations above (paths in-text). MODEL-PRIOR: every numeric
performance figure (931W/2197W, COP 8544, 15.8kW, 4-8x labor, BOM prices,
50-70 MPa). HYPOTHESIS (per in-source status): nanoscopic-bubble GFRC, all four
material families' performance. MISSING FROM CORPUS: any meter receipt, any
multi-cluster physical deployment, any ACRE mint tied to verified joules, the
v2-water frontier generator (see RERUN_RECEIPT.json).

## Decision rule (extends v1)

S1 fail -> thermal doctrine gate (as v1 F3). S2 fail -> mesh economics demoted to
simulation-only language everywhere. S3 fail (either direction) -> immediate halt
on any token-attestation language in grants/docs. S4 fail -> governance breach;
append-only erratum + freeze of affected family references.
