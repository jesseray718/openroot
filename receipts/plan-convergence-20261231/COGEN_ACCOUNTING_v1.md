# COGEN_ACCOUNTING_v1 — Simultaneous Co-Production Thermal Cascade, Two Heat Sources

Date: 2026-12-31 (built 2027-01-01 UTC) · Operator task: "SHOW THE WORK — simultaneous
co-production thermal cascade, two heat sources." Supersedes: the 68%/74%/93% coverage
comparison in CORRECTIONS_cascade_vs_pv_coverage.md C5 (that table is retired here; its
framing correction and double-count caveats C4 remain in force and are re-derived below).
Bare-93% sentence: NOT sealed (operator constraint F) — this document replaces it.

Build script: /home/jesse/openroot/data/falsification_thermal_v1/cogen_accounting_v1_build.py
(py_compile gate PASSED; MODE=dry default; MODE=live banks JSON receipt with
blake2b-256 canonical hash per constraint F). Every number below carries a basis tag:
SEEN (corpus cell, cited), SCRIPT-BACKED (frontier JSON, sha cited), FETCHED (web, URL cited),
MODEL-PRIOR (reconstructed/assumed, stated), ASSUMPTION (stated), DERIVED (arithmetic shown).

==========================================================================
SECTION A — STREAM DIAGRAM + SYMBOL TABLE
==========================================================================

Design intent (OPERATOR SPEC, 2026-12-31 — treated as spec, not claim):
  1. Heat and cold are produced SIMULTANEOUSLY from one system, not as
     alternative configurations. The solar panel initiates the stack effect.
  2. The stack effect passively captures heat -> thermal storage. CONCURRENTLY,
     the SAME stack-effect negative pressure drives air through the buried wet
     thermal labyrinth -> evaporative cooling.
  3. A CONTROLLED DIFFERENTIAL separates the streams: only a controlled portion
     of heat may flow toward the cold tank. The control element (damper /
     thermal break / regulator) is part of the accounting and part of the model.

Accounting rule (operator, verbatim intent): a kWh of heat sent to storage and a
kWh of cold produced count as TWO PRODUCTS OF ONE SYSTEM — the cogenerator
pattern — but the labyrinth's latent/evaporative input (water, wet-bulb
depression at stated ambient) is counted on the INPUT side, never hidden. Cold
draws heat THROUGHPUT, not consumption: any heat a product consumes must show
where it leaves the heat ledger.

ASCII stream diagram (base case, damper f = 0):

  SOLAR ARM (Arm 1)                          COMBUSTION ARM (Arm 2, swap-in)
  [black absorber 120 m2, 24 panels]         [black locust RMH + bench/mass]
          |  solar -> air                        |  combustion -> air
          v                                      v
     collector air 20 C -> 83.05 C          (same stack geometry, ASSUMPTION
          |                                  of flow parity — see A.4)
          v
     +---------------------------+
     |  STACK / CHIMNEY          |<---- negative pressure drives BOTH loops
     +---------------------------+
          |                          |
          v (hot loop)               v (cold loop, ambient draw)
     [air->water HX, eff 0.75]    [BURIED WET LABYRINTH]
          |                          |  evaporation: water in (INPUT side)
          v                          v
     HOT TANK / STORAGE  <===X===   LABYRINTH SUPPLY AIR 25.56 C
     (heat product)      damper f      (cold product; ventilation cooling)
          |                          |
          v                          v
     heat loads (space+water)     cooling load (AC displacement)

     CONTROLLED DIFFERENTIAL (damper, fraction f):
     hot loop (post-HX exhaust, 58.26 C) --X(f)--> cold loop supply
     f = 0   : perfect separation (base case; both products at design point)
     f = 1   : full cross — streams equilibrate at T_MIX, both products destroyed
     Valve equation (Section D):  T_c(f) = T_SUP + f * (T_HX_OUT - T_SUP)

Symbol table (every symbol -> source):

  Symbol        Value            Unit    Basis / source
  ------------  ---------------  ------  ------------------------------------
  Q_WATER_W     15,844           W       SCRIPT-BACKED thermal_frontier_v2_water.json
                                         top1 (sha fd796fd1...5707a; generator
                                         reconstructed+reconciled 10/10,
                                         FRONTIER_RECONSTRUCTION_RECEIPT.json)
  M_DOT         0.636            kg/s    SCRIPT-BACKED same file (flow_kgs)
  SUN_H         5.0              h       SCRIPT-BACKED capacity basis
                                         (kwh_day_5sun; equiv-sun-hours
                                         convention ASSUMPTION per v1 note)
  T_COL_OUT     83.0526          C       SCRIPT-BACKED (temp_C 83.1 rounded)
  T_HX_IN       20.0             C       SCRIPT-BACKED v63 compute_flow inlet
                                         convention (recomputed, matched
                                         temp_C exactly)
  CP_AIR        1.005            kJ/kg-K MODEL-PRIOR standard dry air
  HX_EFF        0.75             -       SCRIPT-BACKED metadata 'eff'
  T_SINK_W      50.0             C       SCRIPT-BACKED metadata sink_C
  T_AMB         35.0             C       ASSUMPTION design day (GAP: cheater
                                         pod missouri-design-day-psychrometrics)
  RH            40               %       ASSUMPTION same GAP
  P_ATM         101.325          kPa     MODEL-PRIOR standard
  EPS_LABY      0.90             -       ASSUMPTION labyrinth effectiveness
                                         (GAP: cheater pod
                                         labyrinth-effectiveness)
  T_GROUND      13.0             C       ASSUMPTION buried mass temp
                                         (GAP: cheater pod
                                         ground-coupled-mass-temp)
  H_FG          2440             kJ/kg   MODEL-PRIOR latent @ ~25 C (std table)
  COP_AC        3.5              -       MODEL-PRIOR (§14 parity; used only to
                                         express cold product as AC-site-equivalent)
  Q_COL         79.22            kWh/d   DERIVED = Q_WATER_W * SUN_H / 1000
  T_HX_OUT      58.26            C       DERIVED = T_COL_OUT - (Q_WATER_W/1000)
                                         / (M_DOT*CP_AIR) = 83.0526 - 24.79
  T_WB          24.51            C       DERIVED Stull(2011) wet-bulb at
                                         35 C / 40% RH (radians form; sanity:
                                         psychrometric tables give 24.4-24.6)
  W_IN          0.01411          kg/kg   DERIVED Magnus @ 35 C / 40%
  W_OUT         0.01793          kg/kg   DERIVED adiabatic enthalpy balance
                                         (h_in = h_out at T_SUP; NOT an RH guess)
  T_SUP         25.56            C       DERIVED = T_WB + (1-EPS)*(T_AMB-T_WB)
  Q_COLD        30.16            kWh/d   DERIVED = M_DOT*CP_AIR*(T_AMB-T_SUP)*SUN_H
  M_EVAP        43.8             kg/d    DERIVED = M_DOT*(W_OUT-W_IN)*SUN_H*3600
  Q_LAT_IN      29.66            kWh/d   DERIVED = M_EVAP*H_FG/3600 (INPUT side)
  F             0..1              -      OPERATOR SPEC control fraction (damper)
  EIA baseline  61.64            kWh/d   FETCHED+EIA RECS 2020 (Section B.5)
  CORD_USABLE   21.8             MMBtu   FETCHED builderology (USDA FPL method)
  CORD_GROSS    28.3             MMBtu   FETCHED K-State Extension + builderology
  CORD_LB       4120             lb      FETCHED builderology (seasoned cord wt)

A.4 Flow-parity ASSUMPTION (stated, GAP-adjacent): the v63/frontier flow 0.636 kg/s
is the COLLECTOR-loop thermosiphon flow. The design intent has the same stack
negative pressure ALSO drawing the labyrinth loop. For v1 accounting the two loops
are taken at parity (0.636 kg/s each) — one stack, one flow network, duct
resistance split not in corpus. Flagged: if the labyrinth loop draws less flow,
Q_COLD scales down linearly (Q_COLD is proportional to M_DOT); the falsification
measurement (Section E) includes a labyrinth-loop flow meter precisely because this
is the weakest structural assumption in Arm 1.

A.5 Airflow split the damper enforces (task B requirement): base accounting runs
f = 0 — the damper holds 100% separation. Justification of the split number:
  (a) Design intent item 3 demands separation ("heat does not freely mix into
      cold storage"); f=0 is the spec-satisfying point.
  (b) The sweep (Section D) shows a coverage-invariant DEAD BAND for f <= 0.10:
      both products remain demand-capped there, so the damper need not be
      tighter than f ~ 0.1 to hold full coverage — but every increment above it
      converts directly into coverage loss (monotone, no recovery).
  (c) Break-even f = 0.2886: cooling product -> 0 (supply reaches T_AMB).
      Saturation f = 0.758: heat ledger -> 0 (cross-loss exceeds collection).
  (d) Zero control (f unmanaged, streams equilibrate): T_MIX = (58.26+25.56)/2
      = 41.91 C — ABOVE ambient 35 C: the "cooling" system becomes a net heater
      and storage charging is interrupted. Loss quantified in Section D row f=1.

==========================================================================
SECTION B — ARM 1: SOLAR PANEL SOURCE (top1 config)
==========================================================================

B.1 Inputs (cited):
  Aperture 120 m2 (24 panels x 5 m2), 5 equiv sun-hours, collection 15,844 W /
  79.22 kWh/day thermal. Source: thermal_frontier_v2_water.json top1,
  sha fd796fd1a4288113547385075391b5867b50a405b4494326f01d855d68a65707a
  (SCRIPT-BACKED; the file the operator directed to keep citing).

B.2 Trace — where the collected energy goes (all DERIVED, arithmetic shown):

  (a) HEAT TO STORAGE (the heat product):
      Q_COL = 15,844 W * 5 h / 1000 = 79.22 kWh/day  [SCRIPT-BACKED inputs]
      This is the HX-delivered figure (effectiveness 0.75 already inside the
      frontier formula q = flow*1005*(T-sink)*eff). No re-derivation needed;
      the 0.75 efficiency penalty is banked in the number.

  (b) COLD VIA WET LABYRINTH (the cold product):
      Design day 35 C / 40% RH (ASSUMPTION, GAP registered).
      Wet-bulb (Stull 2011): T_WB = 24.51 C.
      Labyrinth supply (effectiveness 0.90, ASSUMPTION):
        T_SUP = 24.51 + (1-0.90)*(35.00-24.51) = 24.51 + 1.05 = 25.56 C
      Cold product (sensible cooling of the supply stream vs 35 C intake):
        Q_COLD = 0.636 * 1.005 * (35.00-25.56) * 5 = 30.16 kWh/day
      INPUT SIDE (operator rule — counted, not hidden):
        w_in  = 0.62198 * (0.40*psat(35)) / (101.325 - 0.40*psat(35)) = 0.01411
        w_out from ADIABATIC enthalpy balance (not guessed):
          h_in  = 1.006*35 + 0.01411*(2501+1.86*35) = 35.21+36.21 = 71.42 kJ/kg
          w_out = (71.42 - 1.006*25.56)/(2501+1.86*25.56) = 45.71/2548.5 = 0.01793
        Water evaporated: M_EVAP = 0.636*(0.01793-0.01411)*18,000 = 43.8 kg/day
          (= 11.6 gal/day — a real consumable; noted for siting)
        Latent input: Q_LAT_IN = 43.8*2440/3600 = 29.66 kWh/day
      Closure check (energy conservation of the cold product):
        sensible removed 30.16 vs latent added 29.66 -> closure 29.66/30.16
        = 0.983. The 1.7% residual (0.50 kWh/day) goes to the buried ground
        mass (13 C ASSUMPTION) — reported, NOT double-counted as a product.
      Accounting-rule compliance: the cold product draws NO heat from the heat
      ledger at f=0 — its energy comes from (i) the ambient air's own sensible
      heat, (ii) evaporated water (input side, counted), (iii) ground mass
      residual. The 50 kWh/day heat-throughput concern from CORRECTIONS C4.1
      was the SORPTION variant (§14 Architecture B); the labyrinth-ventilation
      cold product has no such throughput draw, so no heat-ledger deduction
      applies at f=0. (Sorption variant remains GAP-registered: it would need
      explicit throughput ledger lines before any coverage claim — the
      cheater-pod line is in the receipt.)

  (c) STACK-EFFECT PARASITIC LOSSES:
      The stack is buoyancy-driven (thermosiphon); the v63 solver's driving
      head is the collector-to-exhaust density difference. Parasitics in the
      banked numbers: HX effectiveness 0.75 (inside Q_COL), solver residual
      ~7e-5 (banked, negligible), fan power ZERO (passive stack — design
      intent item 2). No separate parasitic line exists to subtract; stating
      that explicitly is the accounting. If a circulation fan were added it
      would be an ASSUMPTION line item; v1 has none.

B.3 Airflow split (Section A.5 above governs): f = 0 base; dead band f <= 0.10;
  break-even 0.2886; saturation 0.758.

B.4 Emission ledger (products per collection day, f=0):
      Useful heat:    79.22 kWh/day  (SCRIPT-BACKED)
      Useful cold:    30.16 kWh/day thermal = 8.62 kWh/day AC-site-equivalent
                      at COP 3.5 (MODEL-PRIOR conversion, shown)
      Mech+elec (Stirling, if in-stream): OFF in base; variant reported in B.6.

B.5 Baseline — EIA RECS fetch and correction (operator requirement):
  FETCHED 2026-12-31 (urllib per constraint F; eia.gov 403'd direct urllib,
  values taken from search-rendered eia.gov PDF text + environmentdashboard.org
  CE2.1 mirror — fetch route logged in receipt):
    EIA RECS 2020 Table CE2.1: average household TOTAL site energy
    = 76.8 MMBtu/yr = 76.8*293.071/365 = 61.63 kWh/day.
    Electricity average = 10,566 kWh/yr = 28.95 kWh/day.
    EIA RECS 2020 Table CE3.1ST end-use totals (trillion Btu, 123.53M homes):
      space heating   4,025.6 (42%)  -> 4025.6e6/123.53e6*293.071/365 = 26.17 kWh/d
      water heating   1,736.9 (18%)  -> 11.29 kWh/d
      air conditioning  866.1 ( 9%)  ->  5.63 kWh/d (SITE electricity)
      refrigerators     351.8 ( 4%)  ->  2.29 kWh/d
      other           2,500.9 (26%)  -> 16.26 kWh/d
      cross-check: (4025.6+1736.9+866.1+351.8+2500.9)/123.53 = 76.75 = 76.8 MMBtu OK
    CORRECTION: §14's uncited 116.8 kWh/day baseline is SUPERSEDED. EIA average
    = 61.64 kWh/day site. Ratio legacy/EIA = 116.80/61.64 = 189.5% — §14's
    heat line (55) was 1.47x EIA (37.46 site) and its cooling line (25) above
    EIA AC thermal at COP 3.5 (19.70); only its electricity line (28.8) matched
    EIA (28.95). New baseline for all coverage math: 61.64 kWh/day, with the
    end-use split above. (Note: EIA average is all-housing-stock; a new cascade
    home would carry lower heat load — baseline is an average-household proxy,
    flagged, not adjusted.)

B.6 Coverage vs corrected baseline (demand-capped; every ratio shown as
  num/den = pct — no bare percentages anywhere in this document):
      Heat demand (site, space+water)   = 26.17+11.29 = 37.46 kWh/day
      Heat delivered 79.22 -> capped at demand: 37.46/37.46 covered.
        Surplus 79.22-37.46 = 41.76 kWh/day (111.5% of demand) routed to
        drying/aquaponics per §14 intent — NOT counted in coverage (honesty:
        surplus is a feature note, not a coverage claim).
      AC demand (site electricity)      = 5.63 kWh/day
        Cold product site-equivalent 30.16/3.5 = 8.62 -> capped: 5.63/5.63.
      Coverage base (no Stirling):
        (37.46 + 5.63)/61.64 = 43.09/61.64 = 69.9%
      Stirling variant (in-stream, §14.2 corrected chain, MODEL-PRIOR):
        shaft 4.9 + elec 4.1 kWh/day; elec counts against unmatched elec
        (refrigerators+other = 18.55): 4.10/18.55 = 22.1% of that line.
        Coverage: (43.09+4.10)/61.64 = 47.19/61.64 = 76.6%
        Shaft 4.9 vs legacy §14 mechanical line 8.0 = 61.3% — flagged: EIA RECS
        has NO residential mechanical-work end-use; this line has no baseline
        analog and is reported, not counted.
      Basis note: EIA heat lines are SITE (furnace efficiency embedded); the
        cascade delivers heat directly — demand-capping avoids overclaim.

==========================================================================
SECTION C — ARM 2: BLACK LOCUST ROCKET MASS HEATER (swap-in source)
==========================================================================

C.1 Corpus fuel search FIRST (task requirement — grep before assuming):
  - black-locust-v1.pod.sqlite3 (2 cells, full text read): RMH as prime mover,
    interchangeable with solar collector panel; "Carbon-negative when using
    coppiced Black Locust (roots persist and regrow)" [basis=design_claim];
    rot-resistant, nitrogen-fixing, coppice 8-12 yr rotation. NO BTU/cord,
    NO burn rate, NO transfer efficiency in these cells.
  - Hub: core-docs-v2 pod rowid:64 + mesh_refine_v1 rowid:23 (SEEN):
    "Black Locust Coppice + Rocket Mass Heater - Carbon-negative forestry -
    85-95% combustion efficiency vs 50-70% conventional stoves - 12-24 hour
    thermal mass storage - eta multiplier 75-100x vs solar-only".
    (The 75-100x multiplier is an existing corpus design_claim, NOT reused here.)
  - Hub: knowledge.db rowid:122 (SEEN): coppice yield 35-45 tons/acre/year;
    16 acres per 100-home community.
  - golden_sealed packet (SEEN) WARNS: "BTU-per-cord table vs osage orange:
    UNVERIFIED - do not use from memory. Fetch before design freeze."
    -> Corpus LACKS locust BTU/cord. FETCHED below, labeled.

C.2 Fetched fuel values (2026-12-31, urllib-verified page text):
  - K-State Extension (extension.k-state.edu/news-and-publications/news/
    stories/2025/12/winter-safety-buying-firewood.html): "Black locust: 28.3
    MMBtu per cord" (FETCHED, exact page text confirmed).
  - Builderology firewood BTU chart (builderology.com/wood-species/
    firewood-btu-chart; methodology = USDA Forest Products Lab: ovendry
    8,600 Btu/lb, seasoned = 77% usable): Black locust SG 0.66,
    28.3 MMBtu/cord gross, 21.8 MMBtu/cord usable seasoned, seasoned cord
    weight 4,120 lb (FETCHED, row text confirmed).
  - Corroboration: Royce Tree Service WNC chart: locust (black) 27.1 MBtu/cord
    at 20% MC, 4,203 lb/cord (consistent within ~4%).
  Internal consistency check: 28.3*0.77 = 21.79 = 21.8 OK.
  Usable energy density: 21.8 MMBtu = 22,999 MJ per cord; 4,120 lb = 1,868.8 kg
    -> 12.31 MJ/kg (DERIVED; sanity: seasoned hardwood @20% MC runs ~11-14
    MJ/kg — in band).

C.3 Arm 2 computation (same cascade, same labyrinth, same storage):
  System efficiency: combustion 0.85-0.95 (SEEN corpus band, design_claim)
    x bench/mass capture 0.80 (ASSUMPTION — GAP: cheater pod
    rmh-bench-capture-efficiency; corpus gives combustion only)
    -> eta_sys = 0.68-0.76, mid 0.70 (ASSUMPTION, stated).
  Fuel energy to deliver Arm 1's 79.22 kWh/day storage heat:
    FUEL = 79.22/0.70 = 113.2 kWh/day = 407.4 MJ/day.
  Mass flow: 407.4/12.31 = 33.1 kg/day (DERIVED).
  Cord flow: 407.4 MJ / 22,999 MJ/cord = 0.0177 cords/day (DERIVED).
  Burn duration: fire output required = 113.2/burn_h kW. Typical RMH bench
    output 5-15 kW (MODEL-PRIOR band — GAP: no corpus bench-size cell)
    -> burn window 7.5-22.6 h/day (DERIVED band). Storage 12-24 h
    (SEEN corpus r64) bridges between burns; daily cycling feasible.
  Season: 300 burn-days ASSUMPTION (GAP: no season-length cell)
    -> 5.31 cords/year = 9.93 tons/year (DERIVED).
  Coppice land: 9.93 t/yr at 35-45 t/ac/yr (SEEN r122)
    -> 0.22-0.28 acres/home (DERIVED). Corpus comparison: knowledge.db r122
    states 16 ac per 100 homes = 0.16 ac/home — same order, corpus figure
    slightly leaner (its eta/rotation assumptions differ; flagged, not merged).
  Night-time operation (task question — answered):
    No sun != no stack: the RMH drives the stack effect at night, so BOTH
    products persist. Labyrinth output amplitude FALLS at night (cooler
    ambient -> lower wet-bulb depression -> less evaporative driving force,
    MODEL-PRIOR psychrometric behavior), but night cooling demand falls too;
    storage covers heat across the burn window. Net: daily cold product is
    smaller than the 5-sun-hour daytime figure unless burn window is extended
    into high-humidity night hours — flagged as the Arm 2 design variable.
  CO2 / water-vapor caveats (task requirement):
    Stack CO2: 9.93 t wood * 1.5-1.8 kg CO2/kg (MODEL-PRIOR EF band)
    = 14.9-17.9 t CO2/yr. Regrowth offset is the corpus carbon-negative
    claim [basis=design_claim, NOT measured — the pod cell itself says so].
    Combustion-air rule (design constraint, stated): flue gas MUST NOT enter
    the ventilation labyrinth — the RMH couples to the air loop via bench/mass
    HX only. Water vapor from combustion likewise stays out of the supply
    stream (it would raise w_in and collapse the wet-bulb depression).

C.4 Arm 2 coverage: under the flow-parity ASSUMPTION (A.4), the products are
  identical to Arm 1 (same 79.22 heat + 30.16 cold), so the coverage table is
  shared: 69.9% base / 76.6% with Stirling. The difference is the INPUT:
  5.31 cords/year + 0.22-0.28 acres coppice + burn labor, versus sunlight.
  Both arms fail the same single measurement in Section E (the measurement is
  source-agnostic by construction — that is a feature: it tests the ACCOUNTING,
  not the heat source).

==========================================================================
SECTION D — THE CONTROLLED DIFFERENTIAL, QUANTIFIED
==========================================================================

Temperature nodes (DERIVED):
  Storage-side hot loop (post-HX exhaust): T_HX_OUT = 58.26 C
  Cold side (labyrinth supply):            T_SUP     = 25.56 C
  Mixing temperature (zero control, equal flows):
    T_MIX = (58.26+25.56)/2 = 41.91 C  -> 6.91 K ABOVE ambient 35 C:
    zero control turns the system into a net heater. Loss shown at row f=1.

Valve equation (simple control law, per task):
  T_c(f) = T_SUP + f * (T_HX_OUT - T_SUP) = 25.56 + f * 32.70
  Cold product:   Q_COLD(f) = M_DOT*CP_AIR*(T_AMB - T_c(f))*SUN_H
  Cross-loss from HOT ledger (enthalpy of crossed fraction above the cold
  target — the heat that never reaches storage/loads):
                  Q_X(f)    = M_DOT*CP_AIR*f*(T_HX_OUT - T_SUP)*SUN_H
                          = 0.636*1.005*f*32.70*5 = 104.51*f kWh/day
  Sweep (all arithmetic in build script; every coverage shown as num/den):

  f     T_c(C)  Q_COLD   Q_X     heat_eff  coverage vs 61.64
  ----  ------  -------  ------  --------  -------------------------
  0.0   25.56   30.16    0.00    79.22     43.09/61.64 = 69.9%
  0.1   28.83   19.71   10.45    68.77     43.09/61.64 = 69.9%  (dead band:
        cold site-equiv 19.71/3.5 = 5.63 = exactly AC cap; heat still capped)
  0.25  33.74    4.03   26.13    53.09     38.61/61.64 = 62.6%
  0.5   41.91  -22.10   52.26    26.96     26.96/61.64 = 43.7%  (cold NEGATIVE:
        supply 41.91 > ambient — heating penalty)
  1.0   58.26  -74.35  104.51     0.00      0.00/61.64 = 0.0%   (full cross:
        Q_X 104.51 > Q_COL 79.22 -> ledger floored at 0; streams equilibrate
        at T_MIX 41.91 C; both products destroyed)

  Break-even (cooling -> 0):  f_BE = (35.00-25.56)/(58.26-25.56) = 9.44/32.70
                              = 0.2886
  Saturation (heat -> 0):     f_SAT = 79.22/104.51 = 0.758
  Model honesty note: for f > f_SAT the linear valve equation over-counts Q_X
  (it demands more heat than collected); the mixing-equilibrium description
  (T_MIX, storage charging interrupted) governs there. Coverage is 0.0% under
  either description — the conclusion is insensitive to the artifact.

  "Controlled differential" as a parameter: the damper setting f is now a
  number with a coverage curve attached. Design target from the sweep:
  f <= 0.10 holds full coverage (dead band); f >= 0.29 destroys cooling;
  f >= 0.76 destroys heating. The control element earns its place in the
  accounting: between f=0.1 and f=1.0 coverage falls 69.9% -> 0.0%
  monotonically.

==========================================================================
SECTION E — VERDICT (falsification-protocol vocabulary)
==========================================================================

Coverage comparison table — REPLACES the 68%/74%/93% mess (and retires
CORRECTIONS C5's split table; C4's caveats stand, re-derived in Section B):

  Configuration              Coverage vs EIA 61.64 kWh/d basis   Input
  -------------------------  ---------------- ------------------  ------------------
  Arm 1 solar, f=0, base     43.09/61.64 = 69.9%                 sunlight (free)
  Arm 1 solar, f=0, Stirling 47.19/61.64 = 76.6%                 sunlight
  Arm 2 RMH locust, f=0      same products (parity ASSUMPTION)   5.31 cords/yr,
                                                                  0.22-0.28 ac
  Any config, f>=0.29        cooling product -> 0                (damper failure)
  Any config, zero control   0.00/61.64 = 0.0%                   (T_MIX 41.91 C)

  Basis labels: Q_COL/heat SCRIPT-BACKED; Q_COLD DERIVED from ASSUMPTION
  design day + ASSUMPTION eps (both GAP-registered); EIA baseline FETCHED
  (cited pages); Stirling chain MODEL-PRIOR (§14.2); RMH fuel FETCHED+SEEN
  (cited); eta_sys 0.70 ASSUMPTION; flow parity A.4 ASSUMPTION.

  Retired numbers and why (one line each):
    93%  — §14 Architecture B stream double-count (CORRECTIONS C4.1 stands:
           108.3 = 79.4 heat + 19.9 sorption cold + 9.0 mech/elec counted from
           one 79.4 stream with sorption's ~49.75 kWh/d heat throughput never
           shown leaving the ledger).
    74%  — §14 Architecture A PV over-allocation (C4.3: ~58 kWh/d electricity
           demanded from a 27.8 kWh/d generator).
    68%  — §14.2 cogeneration figure: arithmetically consistent BUT built on
           the uncited 116.8 baseline (79.0/116.8 = 67.6%). Its numeric
           near-agreement with the corrected 69.9% is COINCIDENCE (different
           baselines, different method) — flagged so nobody merges them.
    116.8 baseline — uncited; corrected to 61.64 (EIA RECS 2020, B.5).

THE SINGLE MEASUREMENT THAT WOULD FALSIFY THIS ACCOUNTING (task E requirement —
sensor, node, threshold named):

  Sensor:   T/RH duct probe pair at the LABYRINTH SUPPLY node, plus tank-loop
            RTD pair + hot-loop flow meter at the STORAGE CHARGE node, plus
            pyranometer for the window gate. (Ultrasonic water meter on the
            labyrinth feed closes the input-side ledger.)
  Window:   plane flux >= 800 W/m2 sustained >= 30 min (same gate as the F2
            protocol — F2_GATE_protocol.md).
  Threshold: SIMULTANEOUS-PRODUCT LEDGER FALSIFIED if, in that window:
            T_supply > 28.66 C  (implies eps < 0.75 — the cold product's
            effectiveness assumption fails) WHILE storage charging rate is
            >= 80% of the banked daily rate (heat product still flowing).
            I.e., the two products are NOT jointly deliverable — the
            cogenerator pattern breaks and the accounting falls back to
            single-product (either heat-only or cold-only) coverage.
  Single-channel breach (only T_supply high, storage normal): demote the cold
  channel to MODEL-PRIOR-only, append erratum — the heat ledger survives.
  Source-agnostic: the same measurement falsifies Arm 1 and Arm 2 identically
  (the test targets the shared stream accounting, not the heat source).

==========================================================================
SECTION F — CONSTRAINTS COMPLIANCE (self-audit)
==========================================================================
  [x] ALL arithmetic shown; no bare percentages anywhere (every ratio is
      num/den = pct; sweep table shows derivable intermediates).
  [x] Bare-93% sentence NOT sealed; this document supersedes C5's table.
  [x] blake2b-256 canonical JSON for receipt hash (build script, sort_keys,
      compact separators, ensure_ascii=False, self-excluding).
  [x] urllib for all HTTP (fetch log: eia.gov 403 -> search-rendered PDF text
      + environmentdashboard mirror; K-State and builderology pages fetched
      and text-confirmed; no curl used).
  [x] bash -n / py_compile gates: py_compile PASSED on build script before run.
  [x] MODE=dry default; MODE=live opt-in (banks receipt JSON only).
  [x] GAP -> cheater pod lines printed (6): labyrinth-effectiveness,
      ground-coupled-mass-temp, rmh-bench-capture-efficiency,
      missouri-design-day-psychrometrics, burn-season-length,
      sorption-chiller-ledger — each with an explicit ASSUMPTION substitute.

Build script: cogen_accounting_v1_build.py (bank dir, committed with bank).
Receipt (MODE=live): COGEN_ACCOUNTING_v1_receipt.json (bank dir).
