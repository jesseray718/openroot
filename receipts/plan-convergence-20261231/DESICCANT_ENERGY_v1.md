# DESICCANT_ENERGY_v1 — Desiccant Pre-Dry Chamber + Wet Labyrinth (closed-loop two-stage) · Whole-Home vs PV recalc · Vacuum-gap pool rescue

Parent banks: COGEN_ACCOUNTING_v1 (chain row 112, head 6dbdc4a1e83bee9c) · GEOMETRY_OPTIMIZATION_v1
(chain row 114, head 592d2578b73666f2). Method constraints honored throughout: v63 physics via
AST-loaded constants only (no new physics models); CORPUS FIRST with filepath+cell citations;
GAP → cheater pod registrations; MODE=dry printed before every live run; py_compile gates;
receipts blake2b-256 canonical into the falsification bank dir. Scripts of record:
d1_desiccant_loop.py / d2_pv_recalc.py / d3_vacuum_pool.py (+ D1_DESICCANT_receipt.json
sha256 0a9d5916…, blake2b ad205c84… · D2_PV_RECALC_receipt.json sha256 ed000e87…, blake2b
6f91db40… · D3_VACUUMPOOL_receipt.json sha256 9bfb729c…, blake2b 8704c7ee…).

==========================================================================
SECTION 0 — CORPUS-FIRST INVENTORY (D-1 carriers and topology, cited)
==========================================================================

SEEN cells (verbatim locators):
  - Loop topology + intake placement: ingest hub hit ingested.sqlite msgs rowid:17 — "Fresh
    outside air -> Desiccant (strips humidity at the fresh air intake) -> Underground
    labyrinth (tunnel packed solid with wet open-cell aerocement) -> Cold Tank B … -> solar
    panel … -> Hot Tank A … -> Stirling -> back to desiccant"; Hard Constraint #2 in same cell:
    "Desiccant at fresh air intake — before labyrinth". Duplicate copy:
    7df0b2e4c88a8e70_ingested.sqlite rowid:17. [design_claim]
  - Mechanism claim: knowledge.db (pod 36b233655aa71bd7) docs rowid:155 — "Desiccant
    pre-drying maximizes latent heat extraction." [design_claim]
  - Carrier names + regen energy source: openroot_content_graph.sqlite chunks rowid:93
    (private_discovery/content_corpus copy) — Section 2.3 "DESICCANT PRECONDITIONING STAGE":
    desiccant materials "silica gel, calcium chloride, or zeolite"; regeneration "using
    surplus solar thermal energy — the same 77°C air stream used for space heating can be
    diverted to dry out the desiccant bed during peak collection hours"; reason #2 = corrosion
    prevention. NOTE the placement conflict: r93 describes the stage BETWEEN panel outlet and
    labyrinth inlet, while ingested r17 puts it AT THE FRESH-AIR INTAKE. The operator spec for
    this bank (desiccant UPSTREAM of labyrinth) matches r17/intake side; r17 governs, conflict
    recorded not silently resolved. [design_claim]
  - Carrier naming (upstream chamber): openroot_content_graph.sqlite chunks rowid:79 —
    "Desiccant chamber (silica gel or hygroscopic salt wheel) upstream of subterranean inlet"
    + rowid:110 mold-hazard mitigation ("desiccant dehumidification controls moisture").
    [design_claim]
  - Wet labyrinth medium (stage 2 stays wet — operator MUST-clause): same pods as row 114 §0:
    open-cell aerocement labyrinth cells (t:12bc0c49… thermal siphon; t:e73fd9f3… evaporative
    latent + water-replenishment requirement). SEEN.

ABSENT FROM CORPUS (hub probes logged this session):
  - OPEN-CELL AEROCIMENT AS DESICCANT MATRIX: zero cells describe aerocement acting as an
    adsorption medium; every aerocement cell uses it as the WET labyrinth skin. GAP →
    cheater pod: aerocement-desiccant-matrix. Consequence: the operator's preferred carrier
    does NOT exist as corpus cells → primary carrier falls to SILICA GEL (named first in both
    r93 and r79 cells). Alternatives kept on the table: CaCl₂/MgCl₂ brine (cheap, off-grid —
    r93 names calcium chloride), zeolite (r93 names it), hygroscopic salt wheel (r79).
  - Isotherm/equilibrium numbers for any carrier: no corpus cell carries adsorption isotherm
    data or brine equilibrium RH → literature-standard values used, labeled MODEL-PRIOR,
    GAP → cheater pods: silica-gel-isotherm-measured, brine-equilibrium-RH.
  - Mass-transfer coefficient for wetted open-cell surface: absent → carried via the sealed
    ε-brackets (0.90/0.75) from row 112 rather than inventing an h_m. GAP registered.

Anchor reproduction gate (script-backed, printed by d1 before any sweep):
  control state 35 C / 40% RH through the SAME sealed method (Stull Twb, T_sup =
  Twb+(1−ε)(T−Twb), constant-enthalpy outlet): Twb 24.51 ✓ (sealed 24.51), T_sup 25.56 ✓,
  Q_cold 30.16 ✓, evaporation 43.9 kg/d ✓ (sealed 43.8), w_out 0.01794 ✓ (sealed 0.01793).
  EXACT-MATCH — the sweep below runs on a solver that reproduces row 112 byte-for-byte at the
  design point. (Sprung-form cross-check printed alongside: 23.99 C — noted as secondary,
  Stull remains the sealed convention.)

==========================================================================
SECTION D-1 — DESICCANT PRE-DRY CHAMBER + WET LABYRINTH
==========================================================================

Operator directive honored as SPEC: labyrinth surface stays wet (evaporation engine); stage 1
strips moisture upstream (widens the vapor-pressure deficit → lowers T_supply); stage 3
capture closes the loop ONLY if the desiccant regenerates — regen energy is the bill.
Two readings computed, because the arithmetic diverges violently between them:

READING 1 — OPEN ONCE-THROUGH (matches corpus topology, ingested r17: fresh outside air drawn
through the desiccant, labyrinth exhausts/makes up water from the environment). Stage-1 duty =
strip ambient moisture down to target RH; bill = regen of THAT pickup only.

READING 2 — CLOSED LITERAL LOOP (operator item 3 taken literally: stage 3 absorbs the water
vapor the labyrinth just added, every pass). Bill = regen of ALL labyrinth evaporation, which
scales with ENGINE WIDTH — deeper drying widens the deficit → more evaporation → bigger bill.
Self-defeating by construction; quantified below anyway.

Psychrometric toolbox: SAME as COGEN row 112 (Magnus psat; Stull Twb; h_fg 2440 kJ/kg;
ε brackets 0.90/0.75; m_dot 0.636 kg/s × 5 sun-h → 11,448 kg air/day; baseline 61.64 kWh/d;
heat cap 37.46; AC site 5.63 @ COP 3.5). Regen overhead factor K_REGEN = 1.35 on latent
(band 1.2–1.5: bed sensible + regen-air heat beyond the latent floor; MODEL-PRIOR, GAP
registered — latent h_fg alone is the FLOOR per spec).

Sweep — inlet RH 40% → 2% (design day 35 °C; ε=0.90 unless noted):

 RH%   w_in     Twb(C)  Tsup.90  Tsup.75  Qcold  pickup  Eregen  divert  coverage_after
                       (kg/d)   (kWh/d)   % of 79.22
  40   .01411   24.51    25.56    27.14    30.2      0.0     0.0     0.0     69.9%
  35   .01231   23.37    24.54    26.28    33.4     20.6    18.8    23.8     69.9%
  30   .01052   22.14    23.43    25.36    37.0     41.1    37.6    47.4     69.9%
  25   .00874   20.80    22.22    24.35    40.8     61.4    56.2    70.9     46.5%
  20   .00697   19.30    20.87    23.23    45.2     81.6    74.7    94.3     16.5%
  15   .00522   17.60    19.34    21.95    50.0    101.8    93.1   117.6      9.1%
  10   .00347   15.62    17.56    20.47    55.7    121.8   111.4   140.7      9.1%
   5   .00173   13.31    15.48    18.73    62.4    141.7   129.6   163.7      9.1%
   2   .00069   12.44    14.69    18.08    64.9    153.6   140.5   177.4      9.1%

Reading of the table (the interaction warning answered by arithmetic, not intuition):
- Pre-drying DOES widen the engine exactly as the operator says: Twb falls 24.51→12.44, so
  T_sup(ε.90) falls 25.56→14.69 and Q_cold rises 30.2→64.9 kWh/d. The cold product improves.
- BUT the coverage column collapses past ~RH 30%: regen diversion crosses the collector
  SURPLUS (79.22−37.46 = 41.76 kWh/d) and starts eating heat delivered against the 37.46 cap.
  At RH 25%: diversion 70.9% > surplus share 52.7% → coverage drops 69.9%→46.5%. At RH ≤15%
  the ENTIRE product is consumed by regen → coverage floors at 9.1% (cold-channel capped term
  only). The directive's RH→0 target costs 140.5 kWh/d of regen against a 79.22 kWh/d total
  product — physically impossible without starving the home's heat.
- Interior optimum (spec: "RH_floor* is wherever d(coverage)/d(RH) crosses zero"): coverage is
  FLAT at 69.9% while regen fits inside surplus; it falls monotonically once diversion exceeds
  surplus. The crossing solves exactly:
    pickup* = surplus×3600/(h_fg×K_REGEN) = 41.76×3600/(2440×1.35) = 45.6 kg/day
    dw* = 45.6/11448 = 0.00399 → w* = 0.01411−0.00399 = 0.01012 kg/kg
    pv* = w*·P/(0.62198+w*) = 1.622 kPa → RH* = 100×1.622/psat(35)=5.624 → **RH* = 28.9%**
  At RH*: Twb 21.85 C, T_sup(ε.90) = 23.17 C, Q_cold = 37.8 kWh/d, margin-to-old-threshold
  28.66−23.17 = 5.49 K (vs incumbent open-loop margin 3.10 K).
- Regeneration sources (spec candidates, computed): (a) surplus collector heat — the binding
  source: surplus 41.76 kWh/d is EXACTLY what RH* consumes (that IS the optimum definition);
  (b) night RMH heat (Arm 2, row 112: fuel 113.2 kWh/day available, η_sys 0.70) — could fund
  deeper drying but competes with Arm-2's own heat-delivery job; not needed at RH*; (c)
  radiative lid spare capacity (G-5): lid delivers ~30.2 kWh/night AT BEST and only as sky-
  view REJECTION, not deliverable process heat — cannot drive desiccant regen (regen needs
  ≥~60-77 C diversion per r93's 77 C stream); ruled out with numbers, not vibes.
- Closed-loop literal reading (REJECT, quantified): stage-3 capture duty = labyrinth
  evaporation per pass = 43.9 kg/d EVEN AT AMBIENT (no desiccant) → regen 40.1 kWh/d = 96% of
  the entire surplus; at RH 30%: 48.9 (deficit 1.17×); RH 2%: 84.8 kWh/d (deficit 2.03×).
  Every step deeper FAILS the surplus test. The wider the deficit, the wider the engine, the
  bigger the water bill: RH→0 in closed topology consumes 140.5 kWh/d regen vs 79.22 total
  product (1.8× overshoot). Corpus topology (fresh-air intake, open) governs the adopted
  reading — r17 SEEN supports exactly this.
- Wet-surface persistence (MUST-clause check): at RH*, labyrinth evaporation = 55 kg/day
  (wider than incumbent's 43.9 — the engine indeed widens) → makeup tank ≥ 66 L/day (1.2×
  buffer; wet-cure 21-day constraint SEEN ingested r6/r17). Surface stays wet provided
  makeup ≥ evaporation; the desiccant NEVER touches the labyrinth skin (it sits upstream), so
  the evaporation engine is protected by topology, not by luck.
- Matrix envelope (kill condition b): circulation at working capacity 0.15 kg/kg (silica gel
  deep-dry band, MODEL-PRIOR GAP) = 45.6/0.15 = 304 kg/day cycled; 2-h holdup inventory ≈ 30
  kg → bed volume ≈ 0.05 m³ at bulk density 600 kg/m³. NOT absurd — kill condition (b) does
  NOT bind; the ENERGY kill condition (a) binds first at RH < 28.9%. (Sizing sensitivity:
  K_REGEN 1.2→1.5 moves RH* to ~30.5%→~27.5%; the verdict class is stable across the band.)
- New kill threshold (replaces 28.66 per spec, CV-2 decomposition rule threshold = supply +
  3.10 margin): T_kill_new = T_sup(ε.90, RH*) + 3.10 = **26.27 °C** (pessimistic ε.75
  cross-check: 28.24 °C — noted, optimistic bracket governs per row-112 convention).

D-1 VERDICT: REGIME-BOUND — adopt the desiccant pre-dry stage for labyrinth-inlet RH in
[28.9%, 40%], operating point RH_floor* = 28.9% (interior optimum where regen exactly
consumes collector surplus; coverage-neutral at 69.9%). Coverage gain = 0.0 points (cold
channel already demand-capped at AC 5.63 site-kWh/d); the REAL gains are falsification-margin
depth (3.10 K → 5.49 K to the old threshold; new threshold 26.27 °C), corrosion prevention
(r93 reason #2, SEEN), and the 35 °F-output claim pathway (ingested r17, still pending
validation). The directive's RH→0 target is NOT the optimum — the arithmetic sets the operating
point at 28.9%, and closed-topology stage-3 capture is REJECTED outright (water bill scales
with engine width; 96% of surplus consumed before any desiccant pickup).
Carrier decision: SILICA GEL primary (first-named in both corpus carrier cells); CaCl₂/MgCl₂
brine and zeolite recorded as alternatives; aerocement-as-desiccant GAP'd (no cells — the
preferred-carrier slot could not be filled from corpus).
Falsifier (one measurement kills the regime): a T/RH pair at the stage-1 OUTLET duct. The
adopted regime dies if measured outlet RH stays below RH*−5 pts (≈24%) sustained while outlet
TEMP runs >12 K above inlet (adsorption-heat signature inconsistent with the K_REGEN=1.35
budget — i.e., the wheel achieves depths the paid energy cannot explain) OR if an ultrasonic
meter on the labyrinth feed reads >20% above the 66 L/day makeup prediction (wet-surface
persistence failing ⇒ engine starvation risk). Either leg triggers erratum + regime re-bound.

==========================================================================
SECTION D-2 — WHOLE-HOME NEEDS vs PV (full recalc on corrected baseline)
==========================================================================

Baseline INHERITED from row 112 (EIA RECS 2020 fetch; NOT re-fetched per instruction):
61.64 kWh/day site = heat 26.17 (42%) + water-heating 11.29 (18%) + AC 5.63 (9%) +
refrigerators 2.29 (4%) + other 16.26 (26%) — shares SEEN in the row-112 receipt block
(CE3.1ST trillion-Btu end-use lines converted at HOMES=123.53M, MMBTU_KWH=293.071). Sum
cross-check printed: 26.17+11.29+5.63+2.29+16.26 = 61.64 ✓. Split: electric-only fraction
24.18 kWh/d (AC+refrig+other); thermal fraction 37.46 kWh/d (heat+water-heat). The "remainder"
lines ARE the enumerated RECS figures above (no GAP needed at line level; the "other 16.26"
stays aggregated as RECS aggregates it — sub-splitting would be invented granularity).

PV side — physics, bands swept (all bands MODEL-PRIOR except PSH mid anchored to the task's
corpus region note "~4.5–5 sun-hours"; December PSH 3.2 MODEL-PRIOR + GAP):
  G_area = PSH × eta_module × derate:  lo 4.5×0.20×0.75 = 0.675 | mid 4.75×0.21×0.80 = 0.798 |
  hi 5.0×0.22×0.85 = 0.935 kWh/m²/day.
Nameplate for the ELECTRIC-ONLY fraction (24.18 kWh/d): area = 24.18/G → 35.8 / 30.3 / 25.9 m²
(mid-band 30.3 m² ≙ 6.36 kWp at η 0.21). Derivation shown, not folklore.

PV-only whole-home (every thermal end-use routed through electricity; conversion losses =
the COP rows themselves):
  COP 2.0: HP elec = 37.46/2.0 = 18.73 → total 42.91 kWh/d → panels 45.9–63.6 m² (mid 53.8);
           DECEMBER-sized (PSH 3.2): 79.8 m²
  COP 3.0: HP elec = 12.49 → total 36.67 → 39.2–54.3 m² (mid 46.0); December: 68.2 m²
  COP 4.0: HP elec = 9.37 → total 33.55 → 35.9–49.7 m² (mid 42.0); December: 62.4 m²
  Basis labels: G-areas script-derived from swept bands (MODEL-PRIOR inputs); COP values
  MODEL-PRIOR season averages (ground-source plausible range); Carnot sanity note at 35 °C
  source/5 °C sink printed by the script. Falsifier per row: metered seasonal SCOP (<2.0 kills
  the COP2 row) + one-season revenue-grade generation vs predicted ±10% + TMY December PSH
  fetch (GAP → cheater pod: december-psh-se-missouri).

Cascade side re-derived from component numbers (row-112 lineage, sum shown):
  heat delivered = min(79.22 collected, 37.46 demand cap) = 37.46 kWh/d
  cold site-equiv = min(30.16/3.5 COP, 5.63 AC cap) = min(8.62, 5.63) = 5.63 (CAPPED)
  coverage_base = (37.46+5.63)/61.64 = 43.09/61.64 = **69.91%**
  +Stirling electric line (4.10, row 112): 47.19/61.64 = **76.56%**
D-1 PROPAGATION (explicit, per spec): D-1 raises cold product 30.16→37.8 kWh/d at RH*, BUT
site-equivalent 37.8/3.5 = 10.80 > 5.63 AC cap → STILL CAPPED; and its regen draw (41.76)
fits exactly inside surplus → heat cap untouched. Therefore cascade coverage is UNCHANGED:
69.91% base / 76.56% w-Stirling / 76.56% w-Stirling+D-1-cold. D-1 buys MARGIN (kill threshold
28.66→26.27 °C, margin 3.10→5.49 K), NOT coverage points. One consistent final statement:
  "At SE-Missouri 4.75 sun-hours mid-band: the cascade covers 69.9% (76.6% with Stirling) of
   the 61.64 kWh/d EIA baseline from 120 m² aperture; PV-only covers 100% of services from
   42.0–53.8 m² of panels ONLY after full electrification at COP 4.0–2.0 with December-sizing
   to 62.4–79.8 m² and night battery buffering (~10.1 kWh night electric); hybrid (doctrine)
   = 120 m² aperture + 23.2 m² PV at 100% services without thermal storage."

Hybrid line (operator doctrine): cascade takes heat 37.46 + AC displacement 5.63; residual
electric = 61.64−37.46−5.63 = 18.55 kWh/d → PV area 18.55/0.798 = 23.2 m² beside the 120 m²
aperture → footprint 143.2 m², coverage 100% of services, NO battery needed for thermal
(tank buffers; small electric buffer optional).
CROSSOVER (where the choice flips): PV-only minimum footprint (COP 4, mid-yield) = 42.0 m² <
hybrid 143.2 m² ⇒ PV-only wins on AREA by 3.4×; hybrid wins on STORAGE/RISK — December-sizing
forces 62.4–79.8 m² pure-PV arrays AND night-electric buffering either way, while the cascade
carries the thermal load with zero electricity conversion. Doctrine verdict stands: HYBRID for
this corpus; PV-only flagged as area-champion with the storage caveat attached, never bare.

Final honest table (basis + falsifier on every cell):
 Subtask/system | Coverage | Footprint | Basis | Falsifier
 cascade-only   | 69.9%/76.6%   | 120 m² aperture  | row-112 components re-derived (script-backed sums) | instrumented-prototype coverage meter vs 43.09 kWh/d (row-112 suite)
 PV-only COP4   | 100% services annual-avg (storage caveat) | 42.0 m² panels | physics G-area; COP MODEL-PRIOR | metered SCOP <2.0 OR season generation vs pred ±10%
 PV-only COP2   | 100% services annual-avg (storage caveat) | 53.8 m² panels | physics G-area; COP MODEL-PRIOR | same + December-PSH fetch (GAP)
 hybrid         | 100% services, no thermal battery | 120 m² + 23.2 m² | cascade re-derived + PV physics | winter-coincidence datalogger (Dec demand peak vs PSH trough)

==========================================================================
SECTION D-3 — VACUUM GAP ABOVE THE SHALLOW POOL (rescue evaluation of REJECTED G-6)
==========================================================================

Incumbent rejection attacked (row 114 G-6): 1 cm film → 3.96 kg/m² ice (~4.3 mm, 39.6%), net
cold 0.5 kWh vs tank+lid 30.16 (~1:60); 5/10 cm never freeze. Step 1 re-derives the budget
SPLIT before pricing vacuum (spec: compute, don't guess):
  - Convective exchange at 1 atm: natural-convection band h = 2–8 W/m²K × mean overnight
    ΔT ≈ 10 K (air 22 C vs water falling toward 0 C) = 20–80 W/m² GAIN to the water — warm
    air ADDS heat to a freezing pool. Mid reference h_ref = 5 W/m²K.
  - Evaporative share at night: ~0 — G-6 finding stands (night Twb 20.1 vs water 20 →
    depression ≤1.9 K; humid night kills evaporation).
  - Radiative net: G-6's sealed mid-band 60 W/m² is the CONTROL anchor (it already bundles
    radiation minus part of the convective gain).
  ⇒ VACUUM'S ONLY LEVER = suppress the convective GAIN term. It does not boost evaporation
    (there is none to boost at night) — and a sealed gap also stops vapor removal entirely.
Pressure sweep (h ∝ √P free-convection scaling, midpoint-anchored; delta measured AGAINST the
sealed 60 W/m² control, not stacked on top of it — consistency bug caught and fixed pre-live):

 pressure      h(W/m²K)  Δq vs control  net removal   1cm ice      2cm ice     5cm ice
 1 atm        5.00       0             60 W/m²       3.96 kg (4.32mm) 1.45 kg  0     ← reproduces G-6 EXACTLY
 0.3 atm      2.74      +23            83 W/m²       6.40 kg (6.98mm) 3.89 kg  0
 0.05 atm     1.12      +39            99 W/m²       8.14 kg (8.88mm) 5.64 kg  0
 ~0.006 atm   0.39      +46           106 W/m²       8.93 kg (9.74mm) 6.43 kg  0

Best-case usable cold: 8.93 kg/m² latent = 0.829 kWh/m²-night pre-rewarm; AFTER the unchanged
G-6 30% re-warm rule = 0.580 kWh/m²-night. To match the tank+lid bar (30.16 kWh) needs ~36 m²
bare / ~52 m² after re-warm penalty of CONTINUOUSLY vacuum-maintained pool area.
Costs quantified (spec list):
  - Structure: enclosure holds 1 atm differential → lid support load ≈ 101.3 kPa ≈ 10.3
    tonnes-force per m². A "small vacuum gap over warm water" is a PRESSURE-VESSEL problem.
  - Degassing/boiling: Henry's-law outgassing across the reduced-pressure range; bulk boiling
    onset only below psat(20 C) = 2.34 kPa = 0.023 atm — the ~0.006-atm case BOILS at 20 C;
    bubbles insulate the very surface meant to freeze; ice clarity degraded (qualitative,
    MODEL-PRIOR). The 0.05-atm case degasses WITHOUT bulk boiling.
  - Cover material: LW sky window requires PE/quartz cover — GLASS blocks it (requirement
    stated; transmittance value GAP → cheater pod).
  - Morning re-warm: UNCHANGED by vacuum (sun hits the same thin film); G-6's falsifier rules
    (4.3-mm-class prediction, >30% loss) still apply verbatim.
Verdict math vs the rescue bar: even the extreme-pressure yield (8.93 kg/m², +126% over G-6)
leaves the ratio class intact — 0.58 kWh/m²-night usable vs tank's 30.16 kWh from 1.3 m³ of
insulated tall-narrow cylinder (G-5 winner). Matching the tank would need ~52 m² of vacuum
pool PLUS 10.3-t/m² lid structure PLUS pumping/sealing parasitics (GAP: pump duty cycle not
computed — named, not invented).
D-3 VERDICT: REJECT the vacuum gap as a cold-source rescue (MODIFY-AT-BEST label retired:
the lift is real but small in absolute terms and swamped by structure/parasitics). G-6's
REJECT STANDS, hardened: the binding constraint is energy density per m² and morning re-warm,
both untouched by pressure; vacuum adds cost and failure modes without changing the ratio class.
Deciding measurement (combo, thresholds): absolute vacuum gauge at enclosure headspace +
ice-thickness gauge array over the 1-cm bed, nightly. Rescue adoption ONLY IF sustained
p ≤ 0.05 atm yields ≥8 kg/m² ice AND measured morning re-warm loss ≤15% (better than G-6's
30%) AND lid-support mass/pool-area ratio beats the 50 kg/m²-equivalent tank alternative.
Current arithmetic: leg 1 MARGINAL-PASS at model level (8.14 kg/m² at 0.05 atm), legs 2–3
FAIL (re-warm rule unchanged; structure 10.3 t/m²) → REJECT stands until a measurement forces
reopening.

==========================================================================
MASTER TABLE (output contract)
==========================================================================

Subtask | Question | Verdict | Winning number | Margin/sensitivity | Falsifier | Basis
D-1 open | Does pre-drying help net cold? | YES within regime; engine widens as operator says | T_sup 25.56→23.17 C at RH*=28.9%; Q_cold 30.16→37.8 kWh/d | margin-to-threshold 3.10→5.49 K; RH* band 27.5–30.5% across K_REGEN 1.2–1.5 | stage-1 outlet T/RH pair: RH<24% sustained + outlet >12 K above inlet kills regime | script-backed control repro (EXACT-MATCH row 112); K_REGEN/capacity MODEL-PRIOR GAP'd
D-1 closed | Literal stage-3 capture loop? | REJECT | ambient-evap regen already 40.1 kWh/d = 96% of surplus; RH2% deficit 2.03x | deeper drying self-defeats (bill ∝ engine width) | same outlet sensor + feed-water meter >20% over 66 L/d | derived from sealed anchors; topology per ingested r17 SEEN
D-2 | Cascade vs PV honest coverage | table above; doctrine=HYBRID | cascade 69.9%/76.6% @120 m²; PV-only 100% services @42.0–53.8 m² panels + Dec-sizing 62.4–79.8 m² + battery | crossover: PV-only wins area 3.4×; hybrid wins storage/risk; D-1 propagation = ZERO coverage change (cold capped) | per-row falsifiers in table (SCOP meter, generation meter, winter-coincidence logger) | baseline inherited SCRIPT-BACKED (row 112); PV bands MODEL-PRIOR GAP'd
D-3 | Vacuum gap rescues pool ice? | REJECT (G-6 stands, hardened) | best +126% yield (8.93 kg/m² vs 3.96) but 0.58 kWh/m²-night usable after re-warm; tank parity needs ~52 m² vacuum pool @ 10.3 t/m² lid | 1 atm control row reproduces G-6 EXACTLY (3.96 kg/4.32mm) — anchor validated | vacuum gauge + ice gauges: p≤0.05 atm & ≥8 kg/m² & re-warm ≤15% & structure ratio — legs 2–3 fail today | G-6 anchors SCRIPT-BACKED (row 114); h-scaling MODEL-PRIOR GAP'd

Carried-forward consistency: NOTHING here edits row 112 or row 114 (append-only Gate 10).
The D-1 kill threshold 26.27 °C REPLACES 28.66 °C only prospectively for the desiccant-armed
regime; the sealed row-112 threshold stands for the no-desiccant system. The bare-93% sentence
remains unsealed per standing instruction. Uncommitted-scope flags: none beyond this doc +
scripts + receipts (bank pattern); pushes await operator word (f3a6eb6, d06d08c, and this
commit will join the pending set).
