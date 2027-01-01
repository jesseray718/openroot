# SERIAL_LOOP_RECHECK_v1 — Serial topology, enthalpy ceilings, open-loop water, Carnot language, earth coupling

Parent banks: COGEN_ACCOUNTING_v1 (row 112, head 6dbdc4a1e83bee9c) · GEOMETRY_OPTIMIZATION_v1
(row 114, head 592d2578b73666f2) · DESICCANT_ENERGY_v1 (row 115, head 96dcdbef855f138a).
Operator overrides two framings of row 115: (a) the cold tank sits IN-LINE on ONE continuous
air path with heat/cold tapped at two nodes (serial cogeneration), and (b) the labyrinth is
UNDERGROUND — its heat source is SOIL, not airstream enthalpy (S-5 supersedes the air-only
frame). Rows 112/115 remain sealed and untouched; THIS ROW SUPERSEDES THE MODEL ONLY.
Method constraints honored: v63-lineage physics via AST load + literal patches only (no new
physics models); CORPUS FIRST with filepath+cell citations; GAP → cheater pod registrations;
MODE=dry printed before every live run; py_compile gates; receipts blake2b-256 canonical into
the falsification bank dir. Scripts of record: s1_serial_ledger.py (receipt sha256 cdf28b52…,
blake2b fb16→live cdf28b52b665d477…) · s2_ceiling_check.py (sha256 cbb8da89…) ·
s3_water_ledger.py (sha256 41317fb7…) · s4_language_audit.py (sha256 2b796350…) ·
s5_earth_coupling.py (sha256 4f647e65…). Companion: CORRECTIONS_serial_loop_carnot.md
(S-4 draft conversions + standing Rule C-1; append-only, no sealed file touched).

==========================================================================
SECTION S-0 — CORPUS-FIRST INVENTORY (ground values, water supply, near-ground exit)
==========================================================================

SEEN cells (verbatim locators):
  - Ground stability: openroot_content_graph.sqlite chunks rowid:10 (THESIS.md mirror) —
    "Ground temperature at 2m depth varies only ±2–3°C seasonally" [design_claim]. Supports
    a stable floor; does NOT pin the SE-Missouri 1 m value.
  - Near-ground exit claim: fts_index.db knowledge_fts rowid:118 — "Air exits at near-ground
    temperature (35°F achievable). Q_total = Q_sensible + Q_latent; Q_sensible = ṁ·cp·ΔT"
    [design_claim]. TENSION RECORDED, not resolved: 35 °F = 1.7 °C implies DEEP ground (or a
    different climate basis), while the operator site basis is ~13–16 °C at 1 m. The cell is
    cited as mechanism evidence ("exit ≈ ground temperature"), never as the site number.
  - Soil conductivity target: openroot_content_graph.sqlite chunks rowid:79 — "δ ≈ √(κ·t) —
    design for seasonal timescales; target κ_soil ≈ 0.5–2 W/m·K" [design_claim]. Consistent
    with G-4's k_soil=1.5 ASSUMPTION midpoint; wet-vs-dry contrast quantified in S-5 §2.
  - Water supply doctrine: openroot_content_graph.sqlite chunks rowid:8 — "Water Supply:
    Natural groundwater connection or rain catchment"; rowid:11 and rowid:36 — "significant
    water requirement … met from rainwater harvesting, condensate recovery, or aquifer
    access" [design_claim]. These are the corpus's own words for S-3's off-grid question.
ABSENT FROM CORPUS:
  - Measured 1 m soil temperature at the build site → OPERATOR-SPEC band 13–16 °C used,
    GAP → cheater pod: soil-rtd-site-1m (S-5 falsifier names the RTD that closes it).
  - Any corpus cell pricing water or naming a catchment yield for this site → GAP registered
    in S-3 (precipitation band MODEL-PRIOR 1200 mm/yr).

==========================================================================
SECTION S-1 — SERIAL TOPOLOGY ADOPTED AS CONFIGURATION UNDER TEST
==========================================================================

Spec as given (operator-directed): ambient → desiccant pre-dry → wet open-cell labyrinth
(surface KEPT WET, massive area) → cold product sunk into the COLD TANK via in-line HX →
air exits slightly warmed → PANEL (solar/RMH) reheats → passive stack → HEAT STORAGE. One
continuous air path; cold and heat are taps at two nodes. Single-stream cogeneration: each
tap counted once, no double-count debate.

Interpretation pinned in-script (printed by s1 before any number): the labyrinth supply IS
the cold capture; the in-line HX registers it against the cold tank; the stream continues
with a pinch-warming delta (+2.0 K, ASSUMPTION, GAP registered) before the panel reheat.
The panel therefore sees COOLER inlet air than the incumbent 20 °C model reference.

State trace (design day 35 °C/40%; D-1 optimum pre-dry RH*=28.9% carried; Stull/Magnus
sealed toolbox; control repro EXACT-MATCH verified inside s1 before the sweep):
  ambient w=0.01411 Twb=24.51 | pre-dried 28.9% w=0.01013 Twb=21.86 |
  labyrinth supply (earth floor 14.5 °C, ε=0.90) T_sup=16.55 °C w_out=0.01117 |
  HX pinch +2.0 K → PANEL INLET = 18.55 °C.

Collector propagation through the SAME v63 compute_flow (inlet literal patched 20.0→18.55,
all other constants untouched):
  incumbent ref (inlet 20.0): flow 0.6360, T 83.05, q 15844 W, resid 7.19e-05
  serial       (inlet 18.55): flow 0.6345, T 82.69, q 15633 W, resid 6.89e-05  → ΔT −0.36 K
  BAND COMPENSATION SWEEP (n_ch at fixed 120 m² aperture, chimney 8 m):
    n_ch=16: T=82.69 OUT (below 83.0 floor) | n_ch=15: T=84.48 IN-BAND q=15637 W ← winner
    n_ch=14: T=86.39 OUT (above 86 ceiling) | n_ch=13/12: hotter still, OUT.
  FINDING: the cooler panel inlet drops the outlet 0.36 K below the band floor; one fewer
  parallel channel (16→15) restores the band at essentially identical delivered q (−13 W,
  −0.08%). The serial topology is band-compatible with a trivial rebalance — no new
  geometry required. (basis=script-backed; same solver, literal patch only.)

LEDGER — single stream, two taps; solar side and ground side closed SEPARATELY (every term
printed; closure identities shown above in script output):
  SOLAR SIDE: in 79.22 collected = out 37.46 hot storage (demand-capped) + 41.76 surplus
  routed to desiccant regen (returns as vented moisture+heat; NO storage credit claimed)
  + 0.000 residual → CLOSES EXACTLY. Collector residue vs banked q-form: 1.06 kWh/d
  (model/banked cross-check, disclosed not hidden).
  GROUND SIDE: in = soil-field conduction pull 51.77 kWh-eq/d (= enthalpy depression of the
  stream across the labyrinth; 2.16 kW 24h-average, 10.35 kW in-window). Out = cold-tank
  register 58.96 kWh/d SENSIBLE basis (row-112 convention; site-equiv 16.85 @COP3.5) OR
  51.77 kWh-eq ENTHALPY basis (closure-consistent pair) + vapor vented 8.06 kWh-eq/d
  (open loop; 11.9 kg/d makeup consumed). Basis difference +7.20 kWh disclosed as the
  evaporation ferry + pinch bookkeeping. NEITHER basis silently dropped.
  Water note: intake-strip regen water cycles internally (D-1 ledger); NET consumption =
  11.9 L/day under the serial regime (see S-3 for the full open/closed comparison).

COVERAGE PROPAGATION: cold site-equivalent 16.85 STILL caps at AC demand 5.63 → coverage
UNCHANGED at 69.91% base / 76.56% w-Stirling even with the band-compensated collector.
The serial path buys TEMPERATURE FLOOR and MARGIN, not coverage points (same finding class
as D-1's propagation — restated here so the final statement is unambiguous).

Falsifier (updated, node-named per spec): ONE RTD pair at the TANK-HX AIR OUTLET (pinch node;
expect 18.6 ±1.5 °C) + ONE T/RH pair at the PANEL INLET duct. Kill regime if panel-inlet T
sustains >2 K above prediction (pinch assumption wrong → band compensation invalid) OR tank-HX
outlet RH reads above surface saturation (wet-surface persistence failing → engine starves).

==========================================================================
SECTION S-2 — THE EVAPORATION CEILING (enthalpy bound confronted honestly)
==========================================================================

Operator assertion tested: "0% RH + massive wet surface → massive evaporation → skyrocketing
cold." Printed verdict EITHER WAY: FALSE AS STATED in the air frame; TRUE-BOUNDED in the
intercooled frame; and the EARTH frame (S-5) moves the bound itself. Four computations:

(1) ADIABATIC BRANCH — drying at constant enthalpy (adsorption heat stays in the air):
  h pinned at 71.41 kJ/kg; as w falls, dry bulb RISES along the constant-h line:
    dry to 30% → air at 38.4 °C, Twb 24.7 | to 10% → 50.6 °C, Twb 24.6 | to 2% → 63.5 °C,
    Twb 25.4 | to 0.5% → 68.6 °C, Twb 26.8.
  Wet bulb is an enthalpy property: it is PINNED (~24.5–26.8 °C, drifting UP as the feed
  air heats). The evaporative outlet saturates AT Twb(inlet state), so
    Tsup = Twb + (1−ε)(Db−Twb) ≥ ~24.5 °C always, and gets WORSE deeper (hotter feed):
    best-Tsup column rises 26.10 → 30.99 °C as RH falls 30% → 0.5%. Cold vs ambient ref
    FALLS 28.4 → 12.8 kWh/d. ONE-LINE ARITHMETIC why area cannot beat this: NTU→∞ moves
    the outlet toward the inlet-state asymptote, which is a STATE function of (h, w) —
    area changes approach RATE, never the bound. Massive wetted area under adiabatic
    drying maximizes evaporation RATE while the achievable T_supply degrades.

(2) INTERCOOLED BRANCH — the regime where drying genuinely helps (adsorption heat rejected
    to an external sink: ground loop / night sky / storage wall). Air's enthalpy truly
    drops before the labyrinth → effective Twb falls → Tsup falls. Curve (reject q kJ/kg
    at w*=0.01013, duty priced against surplus 41.76 kWh/d):
      q=0:    eff state 44.96 °C → Tsup 30.87 (loses to incumbent 25.56)
      q=5:    40.08 °C → 27.10 (loses)
      q=10:   35.20 °C → 23.33 (BEATS; crossover between 5 and 10, true crossing ~9.7–10.7)
      q=10.2: 35.01 °C → 23.18 ← D-1's implicit operating point (CONSISTENCY CHECK PASSED:
              D-1 held feed air at 35 °C while drying to 28.9%, which REQUIRED rejecting
              q_D1 = 10.2 kJ/kg = 32.5 kWh/d ≤ surplus 41.76 ✓ — row 115's numbers were
              internally consistent all along; this row makes the hidden assumption explicit)
      q=13.1: 32.18 °C → 20.99, cold 44.8 kWh/d, duty 41.7 = SURPLUS-FIT OPTIMUM (max
              affordable rejection; beyond this the bill eats capped heat → coverage loss)
      q=15..30: Tsup 19.6→8.2 °C, cold up to 85.5 — ALL exceed surplus; each step trades
              covered home heat for cold that is already demand-CAPPED at 5.63 site-kWh/d.
              Physically real, economically dead in this ledger. Print stands.

(3) ABSOLUTE CEILINGS at 0.636 kg/s, design day (the number no wetted area can beat):
    no-dry perfect-exchange ceiling (floor = ambient Twb 24.51): 33.5 kWh/d
    deep-dry intercooled-at-35 °C theoretical (0.5% RH, Tsup 14.80): 64.6 kWh/d — but the
      intercool duty to hold 35 °C at 0.5% is 35.8 kJ/kg = 113.7 kWh/d = 2.72× surplus →
      UNAFFORDABLE; recorded as the thermodynamic bound, not an operating point.
    surplus-fit practical bound (q ≤ 13.1): Tsup 20.99 °C, cold 44.8 kWh/d.
    D-1's 37.8 kWh/d = 113% of the no-dry ceiling (its gain IS the intercooling) and 84%
    of the surplus-fit bound — i.e., the current design already sits comfortably inside
    every honest ceiling, with headroom = 7.0 kWh/d to the practical bound.

(4) MASSIVE-AREA rate-limited approach (bound = surplus-fit Tsup 20.99; eps(A)=1−exp(−A/A_CHAR),
    A_CHAR=100 m² ASSUMPTION, GAP registered):
      50 m²: eps .393 → T_out 29.49, cold 17.6 (39.3% of bound)
      150 m²: .777 → 24.12, 34.8 (77.7%) | 300 m²: .950 → 21.69, 42.5 (95.0%)
      600 m²: .998 → 21.02, 44.7 (99.8%) | 1200 m²: 1.000 → 20.99, 44.8 (100%)
    Diminishing returns: past ~3×A_CHAR each doubling buys <5%. So massive area DOES get
    close (99.8%) — but "close to a bound set by intercool duty paid," never "skyrocketing":
    the operator's intuition is right about AREA's usefulness and wrong about its freedom.

Verdict vocabulary result: the claim "massive area + 0-RH beats everything" is REFUTED in
the adiabatic frame (degrades monotonically), CONFIRMED-BOUNDED in the intercooled frame
(within the 41.76 kWh/d surplus budget: 44.8 kWh/d ceiling at Tsup 20.99 °C), and MOOTED
in the earth frame where the soil pays the latent and the floor drops to T_ground (S-5).

==========================================================================
SECTION S-3 — OPEN-LOOP VS REGEN-LOOP WATER ACCOUNTING
==========================================================================

Row 115 charged the FULL desiccant regen bill against every evaporated gram because it
scored a CLOSED recirculation reading. The serial topology is ONCE-THROUGH: the desiccant
dries only the fresh intake each pass; humid stream vents at path end; water is consumed,
not cycled. Both ledgers printed side by side (s3 output):

COLUMN A — OPEN LOOP (intake-strip only; bills scale with inlet-RH target):
  RH 40%: strip 0 kg/d, regen 0.0 (idle) | 35%: 20.6 kg/d, 18.8 | 30%: 41.1, 37.6 |
  28.9% (RH*): 45.5 kg/d, 41.7 kWh/d FITS surplus exactly | 25%: 61.4, 56.2 EXCEEDS |
  20%: 81.6, 74.7 EXCEEDS. Makeup consumed (labyrinth vent): 11.9 L/day serial regime.

COLUMN A2 — ROW-115 SEALED CLOSED numbers reproduced verbatim as the comparison column
(unedited; regression-checked): evap 43.9→92.7 kg/d ⇒ capture-regen 40.1→84.8 kWh/d,
deficit 0.96×→2.03× surplus. FAILS at every meaningful drying depth; only ambient-idle
barely fits. Archive status confirmed: sealed row stands, supersession applies to the MODEL.

COLUMN B — REGIME-MATCHED increment (the honest like-for-like): inside the serial
earth-coupled regime, adding stage-3 capture costs +10.9 kWh/d duty on top of the 41.7
intake bill → 52.6 total vs surplus 41.76 = EXCEEDS by 10.8 kWh/d, while saving only
11.9 L/d of water (4.34 m³/yr). Closing the loop forces either deeper diversion (coverage
loss past the cap) or shallower pre-dry (Tsup climbs back toward 25.56, margin shrinks).
There is NO regime where capture pays unless water is priced above the full shadow of
10.9 kWh/d of diverted collector heat. Break-even stated SYMBOLICALLY (no $ invented):
P_water* = (10.9 kWh/d × heat-shadow-$) / 11.9 L.

RAINCATCHMENT REALITY CHECK (corpus doctrine SEEN: r8 "rain catchment", r11/r36 "rainwater
harvesting, condensate recovery, or aquifer access"): demand 4,344 L/yr at 1,200 mm/yr
(MODEL-PRIOR precip band, GAP registered) → catchment 3.6 m² at 100% harvest, ~5.2 m² at
realistic 70% first-flush efficiency. A single roof-plane section covers the ENTIRE
serial-regime water demand; buffer tank 3× daily = 36 L class (trivial hardware). On an
off-grid site with catchment, the water bill is NOMINAL, not real — cost is tank+cascade
amortization, which the closed loop ALSO needs (larger tank AND more energy burned).

VERDICT: OPEN LOOP WINS OUTRIGHT at any makeup price below the symbolic break-even; given
nominal off-grid water, recommendation = open once-through + ~5 m²-class catchment + 36 L
buffer. Row-115's closed accounting stays archived UNEDITED as the comparison column.

==========================================================================
SECTION S-4 — CARNOT-REMAINDER DISCIPLINE (language audit)
==========================================================================

Directive executed: "Carnot 30% does not mean 70% loss; it means rejection BY THAT
COMPONENT, and the heat/cold remains captured and stored." Sweep: s4_language_audit.py
(scan-and-list only; NEVER edits a sealed file) over 61 unique markdown files (workarea +
bank md + canonical docs incl. all three whitepapers + legacy unified_business_plan.md;
mirror copies deduped by sha256) with two regex classes: P1 discard-framing (discard verbs
paired with efficiency/rejection vocabulary), P2 efficiency-without-complement-disposition.
RESULT: P1 = 8 candidates, P2 = 40 candidates; hub corpus probes: "wasted" 3 hits (ALL
code-snippet artifacts, zero framing cells), "heat is lost" 0, "discarded" 3 (prompt-contract
text, non-applicable), "goes nowhere" 0, "Carnot loss" 0. PODS ARE CLEAN; the problem lives
in derived docs.

Adjudication + drafted conversions: CORRECTIONS_serial_loop_carnot.md (companion, this
chain row) — 7 TRUE conversion candidates each rewritten in stream language (Breathing
Cascade Carnot lines, SYSTEM_CLAIM_V2 mesh Stirling/COP claims flagged malformed under the
new rule and quarantined pending CV-suite, §14 remainder conversion pattern, CLAIMS_TABLE
absorption line, README prose style-flag), plus explicit FALSE-POSITIVE list (our own bank
docs' coverage ratios carry dispositions in surrounding tables; REPURPOSE_MATRIX waste
streams are feedstock-routing context; unified_business_plan :145/:160 are compliance
EXEMPLARS — "rejected heat is a resource, not a loss").

STANDING RULE C-1 (proposed for adoption into SEMANTIC_CHAIN_SPEC v2 + doc gates):
  Any future document expressing an efficiency figure MUST state where the complement goes.
  An efficiency figure without a complement-disposition line is MALFORMED. Required form:
  "<N>% efficient; the complementary <100−N>% is rejected at temperature T to <disposition>,
  counted as <product class>." Cascade-and-Stirling ~93%-class utilization exists precisely
  BECAUSE the rejection is captured — under Rule C-1 that capture becomes a required sentence,
  not an inference.

==========================================================================
SECTION S-5 — EARTH COUPLING (labyrinth UNDERGROUND; supersedes the air-only frame)
==========================================================================

(1) NEW SUPPLY FLOOR. Site basis ~13–16 °C at 1 m (OPERATOR-SPEC; corpus supports mechanism
and stability — THESIS ±2–3 °C seasonal at 2 m, fts r118 "exit ≈ ground temperature" — but
the 35 °F cell implies deep ground, tension recorded in S-0; exact value GAP → cheater pod
until the named RTD lands). Recomputed serial path at ε=0.90 (same 0.636 kg/s stream):
    T_ground 13.0 → T_supply 15.20 °C, cold 63.3 kWh/d sensible (site-eq 18.08) — +10.36 K
      colder than row-112's 25.56 tap, +7.97 K vs D-1's 23.17
    T_ground 14.5 → T_supply 16.55 °C, cold 59.0 kWh/d (site-eq 16.85) — +9.01/+6.62 K
    T_ground 16.0 → T_supply 17.90 °C, cold 54.6 kWh/d (site-eq 15.61) — +7.66/+5.27 K
  Area limit (ε→1): T_supply → T_ground; absolute cold ceiling at the 14.5 floor = 65.5
  kWh/d sensible — ABOVE the entire S-2 air-frame bound (44.8), because the bound moved:
  when soil pays the latent, wet-bulb physics no longer sets the floor.
  ANSWER to "how much colder than incumbents can the tank-HX tap run": 7.7–10.4 K colder
  across the site band at ε=.90; 9.0 K colder at midpoint. This is the serial path's real
  prize — deeper falsification margin and a colder cold-tank register, not more coverage
  (AC cap binds; see final statement).

(2) EARTH AS LATENT PAYER. Design-rate evaporation 43.9 kg/d ⇒ latent demand 1.24 kW
  24h-average, 5.95 kW in-window. Conduction geometry to pay it: U_ref = 4.532 W/m²K (G-4
  direct-burial winner, row 114 script-backed) at ΔT_drive = 4.0 K (ASSUMPTION band 3–6)
  ⇒ wetted-wall area ≥ 328 m² in-window basis (≥68 m² on the 24h-average basis). Moisture
  is the conductivity SWITCH: wet k ≈ 2.0 vs dry k ≈ 0.4 W/m-K (5×, MODEL-PRIOR literature
  bands; consistent with corpus target κ 0.5–2, r79 SEEN). "Kept wet" is not maintenance
  trivia — dry soil turns the field into an insulator and the latent payer collapses to
  radiation-only flux (~10× worse). Quantified difference: the same field delivers 5× the
  conductance wet; the 328 m² sizing holds ONLY while saturation persists (falsifier: the
  S-5 soil RTD + supply T/RH pair below).

(3) MASSIVE-AREA REVISITED under the new floor (eps(A)=1−exp(−A/A_CHAR), A_CHAR=100 m²
  carried ASSUMPTION for S-2/S-5 consistency):
    50 m²: T_out 26.93, cold 25.8 (39.3% of ground bound) | 150 m²: 19.07, 50.9 (77.7%) |
    300 m²: 15.52, 62.3 (95.0%) | 600 m²: 14.55, 65.4 (99.8%).
  KEY CONTRAST with S-2, stated explicitly so the two rows do not contradict: in the air
  frame area approached a FIXED bound (intercool budget) and saturated at 44.8; in the
  earth frame area approaches T_GROUND and reaches 65.4 at 600 m² — area DOES scale cold
  capture toward the stream-enthalpy ceiling now, because the soil (not the airstream's
  enthalpy) pays the latent and the ceiling itself moved down to ground temperature.
  Diminishing returns sit at ~300 m² (95%); beyond that, extra area buys <5% per doubling.

(4) RESERVOIR CHECK (seasonal battery honesty). Summer extraction: S-1 ground pull
  51.77 kWh-eq/d × 150 cooling days (ASSUMPTION) = 28.0 GJ removed from the field. Winter
  withdrawal: NOTHING in this design extracts heat from the field in winter — the heating
  arm is solar/RMH-to-storage and the labyrinth idles or vents; stated plainly, not assumed
  away. Field thermal mass (one home-scale acre = 4047 m² × 2.0 m active depth × ρC 2.5
  MJ/m³-K MODEL-PRIOR) = 20.2 GJ/K. Raw drift if unrecharged: 1.38 K COOLING per summer;
  with 50–80% diffuse/lateral/precip recharge (ASSUMPTION band): net 0.28–0.69 K/yr
  cooling. Saturation horizon (field reaching ~10 °C, design margin eroded): ~7 years at
  upper drift. MITIGATIONS with honest SIGNS (the trap avoided): field enlargement halves
  drift rate (∝1/footprint); shade/reduced summer load cuts extraction directly; WINTER
  VENTING WITH COLD AIR *ADDS* COOLING — it does NOT reset a cooling drift, contrary to
  naive intuition; the true resets are periodic HEAT REJECTION (RMH/storage-top surplus
  dumped into the field off-season) or consciously accepting the cooling trend while it
  stays inside the 13–16 °C band. All parameters labeled; none asserted.

(5) UPDATED KILL THRESHOLD + falsifier. CV-2 decomposition rule (threshold = design supply
  + 3.10 K margin) applied to the earth-coupled design supply 16.55 °C:
    NEW T_supply KILL THRESHOLD = 19.65 °C (replaces 26.27 °C PROSPECTIVELY for the
    earth-coupled serial regime; sealed rows 112/115 thresholds untouched — append-only).
    Pessimistic bracket (T_ground 16.0, ε=0.75): supply 20.75 → threshold 23.85 °C.
  Falsifier sensor (named per spec): ONE RTD in UNDISTURBED soil at channel depth (1.0 m,
  ≥1 m lateral offset) logged against the existing labyrinth-supply T/RH pair. Kill regime
  if: supply T sustains >19.65 °C under design irradiance, OR soil RTD leaves [13,16] °C
  sustained >2 weeks (reservoir degraded / drift outside design basis), OR measured evap
  exceeds 1.3× the 43.9 kg/d design rate while the soil RTD falls faster than the modeled
  0.69 K/yr equivalent (over-extraction signature).

==========================================================================
FINAL STATEMENT (one consistent coverage sentence, S-1 × S-5 folded)
==========================================================================

Under the operator's serial in-line topology with the earth-coupled underground labyrinth:
ONE stream of 0.636 kg/s is tapped twice — the tank-HX node registers 59.0 kWh/day sensible
cold at a 16.55 °C supply floor (band 15.2–17.9 across the 13–16 °C site basis; 9.0 K below
row-112's tap), and the panel node re-heats the same stream to an 84.48 °C in-band outlet at
n_ch=15 (collector rebalanced from 16 by the 1.45 K cooler inlet), delivering 79.22 kWh/day
of which 37.46 is demand-capped hot storage and 41.76 routes to desiccant regen. Whole-home
coverage on the inherited EIA baseline is UNCHANGED at 69.9% (76.6% with Stirling) — the AC
demand cap binds identically in every frame computed here (row 112 air-side, row 115
desiccant, this row serial+earth); what the serial-earth configuration actually buys is
MARGIN AND FLOOR: the falsification kill threshold tightens prospectively from 26.27 °C to
19.65 °C, the cold register grows ~2× (30.16→59.0), the water bill stays nominal (~5 m²
catchment, open loop wins outright), and the enthalpy-ceiling arithmetic (S-2) shows the
design sits at 84% of the affordable practical bound with headroom to 44.8 kWh/d cold at
Tsup 20.99 °C without touching coverage. Every term above was printed by its script with
control reproductions of sealed rows 112/115 passing before use.

==========================================================================
MASTER TABLE (output contract)
==========================================================================

Subtask | Question | Verdict | Number | Ceiling/headroom | Falsifier | Basis
S-1 serial | Does in-line cold tap change collector math? Ledger closes? | YES −0.36 K shift; band restored by n_ch 16→15 at −0.08% q; solar side closes 0.000 residual, ground side prints dual-basis pair with overlap disclosed | Panel inlet 18.55 °C; cold tap 58.96 sens/51.77 enth kWh/d; coverage 69.91% unchanged | Headroom: 41.76 surplus fully committed to regen (zero slack); pinch +2 K assumption | HX-outlet RTD pair + panel-inlet T/RH (>2 K deviation kills) | script-backed (v63 literal patch; controls EXACT-MATCH rows 112/115)
S-2 ceiling | Can massive area + 0-RH beat the bound? | FALSE adiabatic (degrades 28.4→12.8); BOUNDED-TRUE intercooled within surplus; area reaches 99.8% of practical bound at 600 m² | Practical bound 44.8 kWh/d @ Tsup 20.99 (q=13.1 kJ/kg, duty 41.7=surplus); theoretical deep-dry 64.6 (duty 2.72× surplus, unaffordable); no-dry 33.5 | D-1's 37.8 = 84% of practical bound; crossover q≈10 beats incumbent | Intercooler duty meter vs predicted q×ṁ (±20% band); outlet T vs Tsup curve | script-derived from sealed toolbox; A_CHAR/K assumptions GAP'd
S-3 water | Open vs regen loop — which wins, at what price? | OPEN WINS OUTRIGHT; row-115 closed ledger fails surplus ≥1.17× at every depth; regime-matched capture adds 10.9 kWh/d to save 11.9 L/d | Catchment 3.6 m² (5.2 realistic) covers 4.34 m³/yr entirely; buffer 36 L class | Symbolic break-even P*=10.9 kWh×heat-shadow/11.9 L; nominal-cost verdict robust to any positive water price | Catchment yield log vs 1200 mm band (±25%); makeup meter vs 11.9 L/d prediction | row-115 numbers SEALED verbatim; precip band MODEL-PRIOR GAP'd
S-4 language | Corpus-wide discard-framing audit + corrections | 61 files swept: P1=8, P2=40 candidates adjudicated (7 true conversions drafted; pods clean — 0 framing cells in 5 hub probes); Rule C-1 proposed | Companion CORRECTIONS_serial_loop_carnot.md carries every conversion + false-positive list | Audit is scan-and-list; conversions bind only on adoption | Re-run audit after Rule C-1 adoption: P1/P2 true-hit count must reach 0 in derived docs | regex sweep (deterministic, receipt-banked) + manual adjudication cited line-by-line
S-5 earth | Underground labyrinth — new floor, payer, reservoir, threshold? | Floor MOVES to T_ground: supply 16.55 °C (band 15.2–17.9), cold 59.0 kWh/d (+9.0 K vs row-112 tap); latent payer needs ≥328 m² wetted wall (wet k 5× dry); reservoir drifts 0.28–0.69 K/yr COOLING, ~7 yr to 10 °C; winter cold-venting ADDS cooling (does not reset) — true reset = off-season heat rejection | New kill threshold 19.65 °C replaces 26.27 prospectively (pessimistic 23.85); area limit ceiling 65.5 kWh/d | 600 m² reaches 99.8% of ground bound; diminishing returns past 300 m² (95%) | Undisturbed-soil RTD (1.0 m, ≥1 m offset) + supply T/RH pair; kill conditions printed in §5(5) | U/k from row-114 script-backed + MODEL-PRIOR bands; site temp OPERATOR-SPEC GAP'd until RTD

GAP register (this row): soil-rtd-site-1m · hx-pinch-warming-measured (2 K) ·
wet-surface-film-coefficient · characteristic-wetted-area-A_CHAR (100 m²) ·
intercooler-effectiveness-measured · wheel-heat-leak · se-missouri-annual-precip-measured ·
water-price-shadow (symbolic) · first-flush-harvest-efficiency · soil-volumetric-heat-capacity
(2.5 MJ/m³-K) · recharge-fraction-measured (50–80%) · cooling-season-length-site (150 d).
Each has an explicit ASSUMPTION substitute in-section; none is silently defaulted.

Uncommitted-scope flags: pushes await operator word (pending set now f3a6eb6, d06d08c,
50c11ab, + this row's commit). CV-2 erratum authorization still open. Bare-93% sentence
remains unsealed per standing instruction; nothing here revives it.
