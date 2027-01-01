# GEOMETRY_OPTIMIZATION_v1 — Every Component of the Thermal Cascade

Date: 2027-01-01 (built after COGEN_ACCOUNTING_v1, chain row 112) · Operator directive:
"Geometry is everything in the thermal cascade" — shape/dimension treated as swept design
variables exactly like the damper fraction f, with declared optimum + falsification condition
per component.

Method constraints honored:
- CORPUS FIRST (§0): every inherited dimension cited to filepath + cell before sweeping.
- DEFENDANT discipline: the incumbent top1 geometry is the thing being attacked, not redescribed.
- SAME physics: all collector sweeps run the REAL v63 compute_flow via AST extraction
  (identical loader to gen_frontier_v2_water_reconstructed.py); module constants patched per
  candidate; NO new physics model invented anywhere (where the corpus/solver cannot source a
  number, an explicit ASSUMPTION line + `GAP → cheater pod` replaces it).
- Scripts: g1_planform_sweep.py … g7_misc_sweep.py in the falsification bank dir, each
  py_compile-gated, MODE=dry default (dry outputs printed before every live run), receipts
  G1_PLANFORM_receipt.json … G7_MISC_receipt.json with blake2b-256 canonical hashes.

==========================================================================
SECTION 0 — CORPUS-FIRST INVENTORY (what we inherit, cited)
==========================================================================

SCRIPT-BACKED (banked JSON/PY, sha-verified lineage):
  Incumbent geometry = thermal_frontier_v2_water.json top1 (sha fd796fd1…5707a):
    n_ch=16 parallel spirals, n_p=24 panels, ch_d_cm=30, pitch=31 cm (=ch_d+1 cm, v63 FIX1),
    chimney_m=8, temp_C=83.1, flow_kgs=0.636, q_water_W=15844, aperture_m2=120, kwh_day_5sun=79.2.
  v63 constants (thermal_balance_v63.py lines 19–34): panel_L=5, panel_W=1, aperture=5 m²,
    solar_flux=950 W/m², absorption=0.95, tau_cover=0.88, eps_thermal=0.10 (selective surface),
    spiral_r=0.35 m, friction_f=0.025, g=9.81, sigma=5.67e-8, cp_air=1005, L_fusion=334000 J/kg,
    cp_concrete=880 J/kg-K. Banked metadata: sink_C=50.0, eff=0.75, physical_cap_C=350,
    note: "compute_flow overshoots above ~341C radiative equilibrium; filtered".

SEEN corpus cells (pod paths + ids verbatim):
  - Prefab rule: "Prefab 1 ft x 8 ft blackbody thermal solar panels are plumbed
    bottom-inlet, top-outlet and run in series to raise outlet temperature before feeding
    the labyrinth." — /home/jesse/openroot/pods/aerocement-thermal-labyrinth-v1.pod.sqlite3
    cell t:932df896100dcd4f3dd0ad3d189692baebbed43a587e175dc1be79da6b8176df [design_claim]
  - Series-stall failure mode: siphon stalls when inlet/outlet ΔT falls below friction-head
    loss — same pod, cell t:6014ca2b2c9b4dc44cfdca7bbdbc6bd18a6ef2b3ee406147d
    [hypothesis_pending_bench]
  - Air-lock rule: "Air locks at labyrinth high points block flow; the design must include
    bleed valves or continuous upward slope" — same pod, cell t:f0fd3e4c66147c446d6bd92b06f402bc8feb636f65f016
    [hypothesis_pending_bench]
  - Evaporative input rule: latent transport capacity + water-replenishment requirement —
    same pod, cell t:e73fd9f3cbadfc175fd60610593ebab2218f00d0dc8feb636f65f016 → corrected id
    t:e73fd9f3cbadfc175fd60610593ebab2218f00d0dc… full: see pod dump §[hypothesis_pending_bench]
    (evaporation cell, len=157)
  - GFRC reinforcement: alkali-resistant glass ≥20% ZrO₂ — same pod, cell t:bfbe089b8cd0193c6de3cbb5bde5301f229d78a49b72cf06bc914b16c1637b97 [design_claim]
  - Wet-service fastener constraint (black locust movement) — same pod, cell
    t:eefc051e2fc33a6475d6a8e95edcc658bb4f5398744f4ad1a43fca746a787659 [hypothesis_pending_bench]
  - Circuit topology: inlet at LOWEST point of capture side, outlet at HIGHEST point of
    storage side — same pod, cells t:00fb004d… and t:37751443… [design_claim]
  - Cold Tank B: "copper coil, radiative lid, night-sky cooling", 35°F output at 100°F
    ambient — ingest hub hit ingested.sqlite rowid:17 [SEEN]
  - Radiative lid mechanism: "high-emissivity coating (ε > 0.9), radiates heat to the night
    sky, pre-cooling the thermal mass" — openroot_content_graph.sqlite rowid:30 [SEEN]
  - Ice/night-sky reference: "Cold Tank B (copper coil + radiative lid for night-sky/ice)" —
    state.db rowid:154 [SEEN]
  - Aero-Disc: wiki/Aero-Disc-Exchanger.md exists, TITLE ONLY ("Porous-matrix thermal
    simulation and print G-code specs") — fts_index.db knowledge_fts rowid:7 [SEEN].
    NO dimensions, NO vortex numbers anywhere in corpus.

ABSENT FROM CORPUS (hub probes returned 0 hits or title-only):
  - Labyrinth channel diameter/depth/burial spec → GAP → cheater pod:
    labyrinth-channel-dimensions (probe '"labyrinth pipe diameter cm OR 30 cm"' → 0 hits)
  - Any aerodisc dimension or enhancement figure → GAP → cheater pods:
    aerodisc-dimensions, aerodisc-vortex-bench-data

Assumption register (every ASSUMPTION used below, consolidated):
  A1 design day 35 C / 40% RH (carried from COGEN doc; Stull Twb 24.51 C)
  A2 night window 10 h; night RH 85% (Twb 20.1 C at 22 C DB)
  A3 night-sky net flux band 40/60/80 W/m² (MODEL-PRIOR literature band)
  A4 soil k = 1.5 W/m-K; frost depth 0.6 m; gravel pack 0.15 m; k_gravel 1.2
  A5 ground-coupled fraction of labyrinth duty 0.35
  A6 labyrinth effectiveness ε=0.90; buried-mass temp 13 C (COGEN carry)
  A7 tank buffer basis 6 h @ ΔT 5 K usable; thermocline 0.30 m absolute
  A8 pool morning re-warm loss 30%; site latitude 37.0 N (Ozark band 36.5–37.5)
  A9 effective matrix factor 0.60 for porous disc (aerodisc area math only)
  A10 burn/season figures carried from COGEN Arm-2 (not re-swept here)

==========================================================================
SECTION G-1 — PANEL PLANFORM (defendant attacked)
==========================================================================

Sweep: same total aperture 120 m², aspect varied; SAME v63 compute_flow with patched
panel_L/W/aperture/solar_per_panel (loader identical to the reconciled reconstruction).
ch_d=0.30 m, chimney=8 m, n_ch=16 held (isolating planform). Table (g1 dry/live output):

  candidate                apert  nP turns totPath   P/A    mods  cleanTiling  flow    T(C)   q(W)   kWh/d
  5x1 INCUMBENT            120.0  24   16   844.5   2.400 161.46 false        0.6360  83.1  15844   79.2
  2x10                     120.0   6   32   422.2   1.200 161.46 false        0.7663  78.9  16697   83.5
  1x20                     120.0   6   64   844.5   2.100 161.46 false        0.5776  89.0  16996   85.0
  3.464x3.464 square-ish   120.0  10   11   241.9   1.155 161.46 false        0.9727  69.5  14265   71.3
  8ft x 8ft prefab-native  118.9  20    7   307.9   1.640 160.01 TRUE         0.9316  70.0  14011   70.1

Rules applied (task G-1):
- Perimeter-to-area (edge/glazing loss proxy): incumbent 2.400 /m is the WORST of the set;
  square-ish 1.155 is best. Within this model family edge loss is not separately priced
  (v63 charges losses on AREA: q_rad, q_conv ∝ aperture) — so P/A ranking is reported as
  geometry fact, NOT as a modeled gain. Honest statement: the solver cannot see edge loss;
  a real perimeter-sealed panel would favor square-ish by an amount this model cannot bound.
  GAP → cheater pod: edge-loss-measurement (no corpus cell prices perimeter loss).
- Channel path length / friction → stack requirement (inversion of the BANKED flow equation
  v = sqrt(2ΔP/(f(L/d)ρ·1.3)), ΔP=(ρ_amb−ρ_hot)·g·h):
    to hold incumbent 0.636 kg/s: 2x10 needs 6.13 m stack; 1x20 needs 10.80 m;
    square-ish 4.06 m; prefab-native 5.12 m. Incumbent's 8 m chimney drives its own path
    with residual (that residual IS why flow lands at 0.636 rather than higher).
- Manufacturability from prefab 1 ft × 8 ft (0.3048 × 2.4384 m, 0.743226 m²/module):
    ONLY the 8ft×8ft square tiles cleanly (both dims = module dims). EVERY other candidate —
    INCLUDING THE INCUMBENT 5×1 m — requires cutting (5 m = 16.40 ft, not an integer module
    count; 1 m = 3.28 ft likewise). FINDING: the incumbent planform is NOT prefab-clean as
    specified; the prefab-clean option (8ft×8ft, 20 panels, 118.92 m², −0.9% aperture) costs
    −11.6% q inside the same model (14011 vs 15844 W) and exits the temp band at 70.0 C.
    Trade-off stated, not resolved: cut-to-size 5×1 keeps band+q; prefab-native buys zero-cut
    fabrication at −11.6% q. Operator call required if labor cost dominates.
- Inlet-to-outlet travel distance: total winding path 844.5 m incumbent (16 turns × 2π×0.35
  spiral radius × 24 panels); square-ish halves it (241.9 m) but pays in q (−10.0%).

VERDICT G-1: INCUMBENT HOLDS. No 120 m² planform beats 5×1 inside the 83–86 °C band.
Unconstrained leader 1×20 (+7.3% q, 16996 W) exits band at 89.0 °C (+3.0 K over the 86 C
cap) AND demands a 10.8 m stack to hold incumbent flow — rejected on both counts.
Margin over incumbent: +0.0% (incumbent is the in-band optimum of this sweep).
Sensitivity: q moves ~ −2.4%/unit-aspect-step away from 5:1 toward square within band
constraints; outside band the surface is smooth (no second in-band local max exists in the
sampled grid) — i.e., the optimum is a cliff, not a plateau: any band waiver instantly
re-ranks 1×20 ahead.
Falsification measurement: co-located pyranometer (plane flux ≥800 W/m² window), hot-loop
flow meter, and tank RTD pair at the collector outlet; compute q_meas = ṁ·cp·(T_out−T_sink)·
η_HX and compare to 15844 W prediction. Threshold: sustained deviation >±5% falsifies the
patched-model prediction for the incumbent planform; >±10% falsifies the WHOLE v63 q-form
family (escalate to FRONTV2WATER reconciliation, not to a planform erratum).
Basis labels: incumbent row SCRIPT-BACKED (banked top1, reproduced exactly by the sweep at
n_ch=16/n_p=24/ch_d=0.30/chimney=8 — flow 0.6360, T 83.1, q 15844 match to rounding);
alternative rows DERIVED-from-same-solver (script-backed inputs, model-prior outputs);
prefab module geometry MODEL-PRIOR (standard ft→m conversion); tileability arithmetic DERIVED.

==========================================================================
SECTION G-2 — MODULAR CHAINING (series vs parallel vs hybrid) + ceiling/stall checks
==========================================================================

Same solver, two topology axes (both held at 120 m² aperture):

(a) PARALLELISM n_ch at incumbent D=24 (5×1 panels):
  n_ch=  4: flow 0.1810  T=108.15  q= 7934   OUT OF BAND (too hot)
  n_ch=  8: flow 0.3495  T=100.25  q=13236   OUT (hot)
  n_ch= 12: flow 0.4995  T= 90.82  q=15368   OUT (hot, +4.8 K)
  n_ch= 16: flow 0.6360  T= 83.05  q=15844   *** IN BAND, MAX q ***
  n_ch= 20: flow 0.7625  T= 76.91  q=15467   OUT (cold, −6.1 K)
  n_ch= 24: flow 0.8813  T= 72.00  q=14616   OUT (cold)
  n_ch= 32: flow 1.1018  T= 64.67  q=12187   OUT (cold)
  n_ch= 40: flow 1.3051  T= 59.46  q= 9301   OUT (cold)
  ALL rows converged (residuals 4.4e-5…9.0e-5 < 1e-3 tolerance; stall guard per corpus cell
  t:6014ca2b never tripped inside the swept range).

(b) SERIES DEPTH D at fixed 120 m², n_ch=16 (panels shrink as D grows):
  D= 12 (7.07×1.41 m ea): flow 0.6949  T= 80.84  q=16151  conv, BELOW band (−2.2 K)
  D= 24 (5.00×1.00 m):    flow 0.6360  T= 83.05  q=15844  conv, IN BAND  ← incumbent
  D= 48 (3.54×0.71 m):    flow 0.6221  T= 83.37  q=15650  conv, IN BAND
  D= 96 (2.50×0.50 m):    flow 0.6248  T= 83.03  q=15555  conv, IN BAND
  D=192 (1.77×0.35 m):    flow 0.6985  T= 79.24  q=15396  conv, below band
  D=384 (1.25×0.25 m):    flow 0.7296  T= 77.75  q=15259  conv, below band
  Max series depth the 8 m stack can still drive while converged-and-in-band: D=96 panels
  (2.50×0.50 m each). Beyond that the solver stays converged but exits band cold. No depth
  in the swept range pushes exit temp past the 341 °C radiative ceiling (all ≪ ceiling;
  the ceiling threat lives in steam_hx territory, not here — CV-4 remains the right test
  for that boundary, per PLAN_BOARD).
  Pure-parallel endpoint in this parameterization = low D + high n_ch: e.g. D=12/n_ch=40
  was NOT sampled as a joint cell (grid limitation, flagged); the single-axis sweeps bracket
  it: neither axis alone reaches q>16151 in-band. HYBRID reading: incumbent (D=24, n_ch=16)
  sits exactly at the intersection of the two optima — which is why defending it is cheap.

(c) Band-unconstrained leaders (REPORTED, NOT PROMOTED): parallelism n_ch=16 q=15844 T=83.05
  | depth D=12 q=16151 T=80.84 (below band). No configuration in either sweep beats the
  incumbent INSIDE the band; the incumbent IS the joint optimum of the sampled space.

VERDICT G-2: TOPOLOGY WINNER = INCUMBENT (pure-series-24 × parallel-16 hybrid character;
neither pure limit wins). Margin over incumbent: +0.0%. Max series depth before the 8 m
stack stops driving in-band: 96 panels.
Sensitivity: n_ch ±4 steps cost −3.0%/−2.4% q respectively (15368@12, 15467@20 vs 15844@16);
depth doubling costs ≈ −0.9% (24→48), −1.3% cumulative (24→96). Flat ridge ⇒ robust choice;
small hardware/count changes near incumbent are safe, large ones fall off the band cliff.
Falsification measurement: per-stage instrumented taps — T probes at every 4th panel station
+ differential pressure across each n_ch branch; threshold: any branch flow deviating >±15%
from equal-split assumption falsifies the solver's uniform-manifold idealization (this is
also the GAP → cheater pod: manifold-balancing-hardware entry — v63 assumes perfect split;
real manifolds need orifice balancing). Single-stage ΔT deviating >±20% from the uniform
profile falsifies the per-panel solar/q_net balance.
Basis: all rows DERIVED-from-same-solver (script-backed constants; model outputs). Residual
tolerance and stall-guard semantics SEEN from corpus cell t:6014ca2b.

==========================================================================
SECTION G-3 — THE "AERODISC": EVALUATED, NOT PROMOTED
==========================================================================

Corpus status: ZERO quantitative cells. The wiki page wiki/Aero-Disc-Exchanger.md exists
with a title and one descriptive sentence only (fts_index.db rowid:7, SEEN). No dimensions,
no G-code bodies surfaced by hub probes, no vortex/swirl enhancement figures anywhere.

Formal assessment on the four requested axes (g3 script output):
1. Surface area at fixed diameter: planform πD²/4; effective porous-matrix exchange area
   ≈ 2 faces × planform × 0.60 (A9 ASSUMPTION). D=1/2/3/4 m → 1.57/6.28/14.1/25.1 m²
   planform, ×1.2 effective-factor math → 0.94/3.77/8.49/15.08 m² matrix-equivalent.
   To reach the incumbent's 120 m² aperture-equivalent collection you would need D≈12.4 m
   discs (extrapolated from the same 0.6 factor) — absurd vs 24 flat panels. Disc loses the
   area contest at any sane diameter.
2. Curvature/friction penalty: helical track geometry computed (turns N=(D/2−r_hub)/pitch,
   track length L=N·2π·r_mean; L/planform-area ≈ 2.6 m/m² at D=2–4 m). CRITICAL HONESTY
   NOTE: pricing the curvature penalty quantitatively (Dean-number correction etc.) would
   require inventing physics beyond v63 — REFUSED per task constraint. The defensible bound:
   at equal length/diameter/velocity a curved duct never beats straight (≥1.0× friction);
   the disc's real penalty is its area deficit (axis 1), not an unsourced friction number.
3. Insulation feasibility vs flat panel: curved GFRC shells are spray-up feasible with the
   corpus's alkali-resistant-glass GFRC recipe (cell t:bfbe089b…, SEEN), but mold/waste
   complexity exceeds flat sandwich construction (A-level ASSUMPTION, GAP → cheater pod:
   gfrc-curved-shell-cost). Flat panels compose directly from prefab 1ft×8ft stock
   (cell t:932df896…, SEEN). Manufacturability favors flat.
4. Vortex benefit measurable proxy: NONE EXISTS in corpus (zero quantitative cells). The
   claimed spiraling rising-track vortex benefit is unverifiable from anything banked.

VERDICT G-3: PENDING-FALSIFIABLE. Not REJECT (no positive evidence either — refusing to
manufacture a loss number), not ADOPT (nothing to adopt). DECIDING BENCH TEST (named per
task): tabletop smoke-flow delta test — 3D-printed spiral-track disc channel vs straight
channel, equal aperture footprint, equal volumetric flow, smoke visualization + ΔP trace;
ACCEPTANCE THRESHOLD: heat-transfer coefficient (Nu or UA/W) ≥10% better at equal ΔP, or
equal throughput at ≤ same ΔP, sustained 30 min; confirmed outdoors by joule-meter A/B at
plane flux ≥800 W/m². Until that test reports: DO NOT ADOPT; do not cite the disc in any
coverage claim.
Falsification measurement (of the verdict itself): the bench test above — a ≥10% Nu win at
equal ΔP would flip PENDING-FALSIFIABLE → ADOPT-candidate requiring a full G-1/G-2 rerun
with the disc as planform class.
Basis labels: corpus absences MEASURED (hub probes logged); area math DERIVED from A9
(ASSUMPTION); friction-bound qualitative STANDARD (curved ≥ straight at equal L,d,v);
verdict logic OPERATOR-SPEC vocabulary.

==========================================================================
SECTION G-4 — THERMAL LABYRINTH: BURIED GEOMETRY + THE AIR-GAP QUESTION
==========================================================================

Operator question: is the labyrinth best with an air gap underneath? ANSWER: NO for the
primary cold reservoir (numbers below), YES-with-caveats only where frost heave/drainage
dominate — and then a gravel bed beats a true void.

Corpus inheritance: NO labyrinth dimensions exist (GAP registered §0). Duty anchor is
SCRIPT-BACKED from COGEN_ACCOUNTING_v1 §B.2 (chain row 112): cold product 30.16 kWh/day;
here we size only the GROUND-COUPLED conduction path for its assumed share (A5: 0.35 of
duty → Q_ground = 30.16·1000/24·0.35 = 454.9 W at ΔT_ground = 10 K ASSUMPTION).

Interface comparison at (depth 1.5 m, d 0.30 m) — resistance per meter of channel
(shape factor S = 2πL/ln(4z/d) textbook; k_soil 1.5 W/m-K A4; void = 0.10 m stagnant air
+ linearized radiation h_r 5.5 W/m²K A4):
  direct burial : R = 0.318 K/W·m  → U = 3.146 W/m-K → run needed 14.0 m
  air gap       : R = 0.502 K/W·m  → U = 1.992 W/m-K → run needed 22.1 m  (+58% run!)
  gravel bed    : R = 0.450 K/W·m  → U = 2.220 W/m-K → run needed 19.8 m  (+41% run)
The air gap THROTTLES the ground-contact cold reservoir: void conduction (k_air 0.026) plus
weak radiation across it more than doubles interface resistance. Gravel recovers part of the
loss (drainage + partial contact) but still throttles vs direct soil.

Full sweep (3 interfaces × depths {0.5,1,1.5,2,3} m × diameters {0.20,0.30,0.50} m, g4
receipt rows): winner of the constrained search (above frost line 0.6 m A4, run ≤500 m/site
parcel): DIRECT BURIAL, depth 1.0 m, d = 0.50 m → run 9.7 m (−30.7% shorter than the
direct/1.5 m/0.30 m parity reference of 14.0 m). Larger diameter wins on U-per-meter
(surface ∝ d dominates the ln-term); depth trades frost protection vs excursion cost.
Depth sensitivity at d=0.30 (run length vs depth): 0.8 m→11.0 m, 1.0→12.1, 1.2→12.9,
1.5→14.0, 1.8→14.8, 2.0→15.3, 2.5→16.4 ⇒ ≈ +1.5 m run per +0.5 m depth (log-law, gentle).
Slope/air-lock rule (SEEN cell t:f0fd3e4c…): ≥1% continuous upward slope toward the storage
side OR bleed valves at every high point. Winter frost interaction: channel crown must sit
BELOW frost line (0.6 m A4) — depth 0.5 m candidates fail this gate automatically; direct
burial at ≥1.0 m also gains thermal mass stability (annual mean swing damping, A4-class).

Cross-section (winner configuration):
        grade ------------------------------
              |  bleed valve @ high points
         _____|_____
        |  channel  |   d = 0.50 m, slope >= 1% up toward storage side
        |___________|
   soil #############   direct contact (NO void)
   soil (frost line ~0.6 m ASSUMPTION, above channel crown)
   undisturbed ground  >>> conduction sink, K_soil 1.5 W/m-K ASSUMPTION

VERDICT G-4: AIR GAP = NO (for the cold reservoir function). Winner: direct burial, 1.0 m
depth, 0.50 m diameter, ≤~10 m run per 455 W coupled duty, ≥1% slope + bleed valves.
Margin over incumbent-parity reference (1.5 m/0.30 m direct): −30.7% run length.
Sensitivity: see depth ladder above (+1.5 m run per +0.5 m depth); diameter: U scales
roughly ∝ 1/ln(4z/d) — going 0.30→0.50 m cuts run ~30% at fixed depth.
Falsification measurement: paired ground RTDs — one at channel crown, one 1.0 m lateral
offset in undisturbed soil — plus a calorimeter sleeve on a 2 m test channel. Threshold:
if measured ground-coupled flux departs >±30% from the A5 0.35-share prediction (455 W),
the duty-split ASSUMPTION is falsified and the labyrinth sizing must be redone against the
measured split (erratum appended, COGEN ledger untouched — append-only Gate 10).
Basis labels: duty anchor SCRIPT-BACKED (COGEN row 112); shape factor/k-values MODEL-PRIOR
textbook + A4 ASSUMPTIONS; run lengths DERIVED; air-lock rule SEEN corpus.

==========================================================================
SECTION G-5 — COLD TANK + RADIATIVE LID
==========================================================================

Anchors: cold product 30.16 kWh/day SCRIPT-BACKED (COGEN §B.2); Cold-Tank-B concept
(copper coil + radiative lid, night-sky cooling) SEEN (ingested.sqlite r17); ε>0.9
night-sky radiation mechanism SEEN (content_graph r30). Lid flux band 40/60/80 W/m²
MODEL-PRIOR (A3; GAP → cheater pod: measured-local-night-sky-flux).

Tank sizing (two-step, arithmetic shown): buffer = 6 h of production (A7) = 30.16×6/24 =
7.54 kWh_th; usable ΔT = 5 K (A7); V = 7.54·3.6e6/(1000·4186·5) = 1.30 m³ water.
Shape sweep H/D ∈ {0.5…4.0} at fixed V (cylinder): envelope area and S/V minimize at
tall-narrow; stratification quality (thermocline dilution) improves monotonically with H/D
(see G-7b absolute-thermocline model: usable volume 39.7% @ H/D=0.5 → 69.9% @ H/D=4.0).
WINNER SHAPE: H/D = 3.0 → D = 0.82 m, H = 2.46 m, V = 1.30 m³ (G-5 selection capped at
H/D≤3 for practical headroom/piping; G-7 shows 4.0 marginally better on paper — structural
cost decides, noted not resolved).

Radiative lid budget (overnight regeneration of the daily cold product):
  need = 30.16 kWh over 10 h night (A2) → average 3016 W.
  lid area = 3016/flux: 40 W/m² → 75.4 m² | 60 → 50.3 m² | 80 → 37.7 m².
  Mid-band answer: ~50 m² of DEDICATED sky-view lid. That is 42% of the 120 m² collector
  field footprint — NOT shareable roof area. Therefore:
VERDICT G-5 (lid-alone question, answered): NO — the lid alone cannot regenerate the cold
product overnight unless ~50 m² (band 38–75 m²) of pure sky-view is dedicated beside the
field. System answer = HYBRID: lid + labyrinth night share (labyrinth keeps producing cold
at night whenever the RMH arm or storage-driven stack runs — COGEN Arm-2 night-operation
note). Dew/frost contamination control: lid tilt ≥30° from horizontal + hydrophobic coating
to preserve ε≥0.9 (SEEN mechanism cell requires ε>0.9; degradation band 20–40% MODEL-PRIOR,
GAP registered).
Tank form factor: tall-narrow H/D=3.0 (stratification-dominated; matches G-7b usable-volume
trend). Inlet top-10% / outlet bottom-10% with diffusers.
Margin over incumbent: incumbent cold-side had NO sized tank/lid spec in corpus (this is
new engineering, defended against nothing — labeled as such).
Sensitivity: lid area scales inversely with flux band (75.4→37.7 m² across 40→80 W/m²);
tank volume scales linearly with buffer-hours assumption (6 h→1.30 m³; 12 h→2.60 m³).
Falsification measurement: net radiometer (or pyrgeometry pair) at the lid plane measuring
night net longwave. Threshold: sustained net flux <40 W/m² under clear sky with ε≥0.9
surface falsifies the mid/high bands → lid budget must be rebuilt at <40 W/m² (area grows
proportionally; at 20 W/m² the lid needs 151 m² and the HYBRID verdict hardens to
"labyrinth-primary, lid-trim").
Basis: cold product SCRIPT-BACKED; mechanism SEEN; flux band MODEL-PRIOR A3; geometry
DERIVED; tilt/dehw controls MODEL-PRIOR.

==========================================================================
SECTION G-6 — NIGHT SHALLOW-POOL ICE: ANSWERED WITH NUMBERS
==========================================================================

Design night (A2/A8): 22 C DB, 85% RH → Stull Twb = 20.1 C (wet-bulb depression 1.9 K —
evaporation nearly dead at night after a humid day; budget is RADIATIVE-dominant).
Overnight removal per m² at mid flux 60 W/m² × 10 h = 2160 kJ/m² (band: 1440 / 2160 / 2880
kJ at 40/60/80 W/m²).

Ice fraction vs depth (water starts at 20 C; sensible-to-0C then freeze; L_fusion=334 kJ/kg
SCRIPT-BACKED v63 constant):
  depth  1.0 cm: water 10.0 kg/m², sensible 837 kJ  → ice 3.96 kg/m² = 39.6% frac ≈ 4.3 mm
  depth  5.0 cm: water 50.0 kg/m², sensible 4186 kJ → ice 0.0 kg/m² = 0% (sensible load
                 ALONE exceeds the whole night's radiative removal by 1.94×)
  depth 10.0 cm: water 100 kg/m², sensible 8372 kJ  → 0% (3.88× over)
Flux-band scaling at 1 cm (same arithmetic, lo/hi): 40 W/m² → (1440−837)/334 = 1.80 kg/m²
(18.0%, ~2.0 mm); 80 W/m² → (2880−837)/334 = 6.12 kg/m² (61.2%, ~6.7 mm). Thin film wins
because freezing is area-limited-by-energy, and only the top films fit the budget.

Comparison vs holding the SAME inventory (30.16 kWh proxy) in the G-5 tank + lid:
  tank+lid: delivers 30.2 kWh buffered, low surface/volume, negligible re-warm.
  pool: freezable-weighted fraction 0.025 → 0.75 kWh gross → minus 30% morning re-warm
  (A8) → 0.5 kWh NET. Ratio pool/tank ≈ 1:60.

VERDICT G-6: REJECT as a primary cold source. A shallow pool makes at most ~4 mm of ice on
a 1 cm film per decent night and yields ~0.5 kWh net vs the tank's ~30 — the morning
re-warm cliff plus the 5/10 cm drowning kills it. HYBRID allowance (the only adoptable
fragment): a ≤2 cm PERIMETER FROST COLLAR as shoulder-season trim/peak-shave IF area is
free — it is decoration against the main system, never a replacement.
Sensitivity: ice thickness scales linearly with (flux·10h − sensible)/L_fusion: every
+10 W/m² night flux adds ≈ +1.1 mm to the 1 cm film; every +1 C starting water temp costs
≈ +0.42 mm (41.86 kJ/kg-C ÷ 334 kJ/kg × 1000/917).
Falsification measurement (deciding, named per task): ice-thickness gauge or time-lapse dome
camera over the pool bed, nightly. Threshold: measured nightly ice <50% of the 4.3 mm
predicted for a 1 cm film at 60 W/m², OR measured morning re-warm loss >30%, falsifies the
pool yield model (either direction triggers erratum; the REJECT verdict hardens only if
BOTH measured yield and measured re-warm agree with model — a pool that beats 0.5 kWh net
would reopen ADOPT-HYBRID discussion).
Basis: L_fusion SCRIPT-BACKED (v63); night psychrometrics A2 ASSUMPTION (Stull DERIVED);
flux band MODEL-PRIOR A3; re-warm penalty A8 ASSUMPTION; verdict arithmetic DERIVED
(all steps printed by g6_poolice_sweep.py, dry output preserved pre-live).

==========================================================================
SECTION G-7 — REMAINING COMPONENTS (one paragraph + one optimum each)
==========================================================================

(a) CHIMNEY HEIGHT RECHECK (6–12 m at winning topology): G-2(c) rows — 6 m: q=15800
IN-BAND; 8 m: q=15844 IN-BAND (OPTIMUM); 10 m: 15790 out (T=80.9 cold); 12 m: 15672 out.
OPTIMUM: 8 m stands; 6 m is the structural-cost fallback at −0.28% q. Mechanism: taller
stack raises flow AND lowers exit temp simultaneously; past 8 m the cold-side exit crosses
the band floor faster than q recovers. Falsification: anemometer/traverse at stack base vs
v63 predicted 0.636 kg/s; ±10% threshold (same pyranometer gating as G-1). Basis:
DERIVED-from-solver, script-backed constants.

(b) STORAGE TANK SHAPE (stratification): two-zone model on ABSOLUTE geometry (V=1.30 m³
fixed; hot zone top 40% H, cold zone bottom 40% H, thermocline 0.30 m absolute A7):
usable fraction 39.7% (H/D=0.5, squat) → 54.6% (1.0) → 60.6% (1.5) → 64.0% (2.0) →
67.8% (3.0) → 69.9% (4.0). OPTIMUM: tallest buildable — H/D=4.0 on paper (D=0.75 m,
H=2.98 m), H/D=3.0 in practice (G-5 winner, headroom/piping); inlet top-10% / outlet
bottom-10% + diffusers (Richardson-number practice MODEL-PRIOR). Squat tanks lose ~30 pts
of usable volume to the fixed-thickness thermocline — that is the whole argument.
Falsification: vertical RTD string (5 ports) during charge/discharge; threshold: thermocline
measured >0.6 m thick (2× assumption) falsifies A7 and flattens the H/D ranking.
Basis: MODEL-PRIOR two-zone + A7; consistent-direction with G-5 geometric sweep.

(c) DAMPER HARDWARE PLACEMENT (minimize leakage at f<0.2886): banked stack pressures —
full-stack ΔP = (1.204−1.087)·9.81·11.6 = 13.3 Pa; post-HX residual ≈ 13.9 Pa; leakage
ratio between candidate positions ≤1.02× (sqrt-law). HONEST RESULT: inside this model the
placement choice is dP-INDETERMINATE — so place for OBSERVABILITY: valve on the COLD side
of the break at the supply junction, so any seat leakage enters the stream guarded by the
COGEN falsification suite's T/RH probe node (measurable) instead of silently pre-warming
storage; in a real install prefer neutral-pressure-plane proximity over both textbook
points. OPTIMUM: downstream-of-HX / supply-junction, cold-side valve, observable node.
Falsification: during commanded f=0, trace supply-node T against storage-node T for 30 min
at ≥800 W/m²; any supply rise >0.5 K/h attributable to bypass falsifies the seat-leak
budget (leakage → re-spec damper class, e.g. zero-leak butterfly w/ dual seals).
Basis: dP DERIVED from v63 constants; observability argument OPERATOR-SPEC-aligned.

(d) GLAZING TILT/ORIENTATION (SE Missouri): site latitude pinned nowhere in corpus
(GAP → cheater pod: site-latitude-pinned; A8 = 37.0 N Ozark band). Rule-based optima
(MODEL-PRIOR published annual-optimum rules; numeric tilted-plane integration deliberately
NOT claimed — shaky closed forms refused, GAP → cheater pod:
tilted-plane-measured-irradiance): annual → 37° south; SUMMER-WEIGHTED (cogen/cold-led
load) → 25° south; WINTER-WEIGHTED (heat-led) → 49° south; azimuth ±15° acceptable for all.
Given the COGEN ledger (heat demand 37.5 kWh/d vs AC/cold 19.7 thermal+daily cogen drive),
the load profile is genuinely mixed → OPTIMUM PROVISIONAL: 31° south (midpoint of
summer/winter rules) pending the site irradiance table; switching to seasonal tracking or
adjustable tilt resolves it exactly. Falsification: two adjacent test patches at 25° vs 49°
south, season-integrated yield counters; threshold: <3% annual difference collapses the
choice to constructability (flat-ish), >10% forces adjustable tilt. Basis: MODEL-PRIOR
rules + A8; explicitly NOT script-derived.

(e) LABYRINTH-TO-TANK DUCT ROUTING: bend economics from banked friction_f=0.025 with
standard 90° elbow K=0.75 (MODEL-PRIOR): Le/D = K/f = 30 per bend; at 0.30 m scale each
elbow ≈ +9.0 m equivalent (2 bends +18 m = +2.1% of the 844.5 m collector path friction;
8 bends +8.5%). OPTIMUM: shortest continuous run, ZERO low-point traps, continuous ≥1%
upward slope toward storage OR bleed valves at every high point — and cold-trap bends are
BANNED BY DESIGN RULE, not discouraged: a condensate pocket in a wet labyrinth is a
permanent friction + corrosion + air-lock site (SEEN cells t:f0fd3e4c… air locks;
t:eefc051c… black-locust wet-service fastener movement; t:00fb004d…/t:37751443… lowest-
inlet/highest-outlet circuit rule). Falsification: manometer across the duct run vs
equivalent-length prediction; threshold >±25% at design flow falsifies the Le/D=30 elbows
figure → re-pricing needed for routing decisions. Basis: friction_f SCRIPT-BACKED; K=0.75
MODEL-PRIOR; bans SEEN corpus.

==========================================================================
MASTER TABLE (output contract)
==========================================================================

Component | Incumbent | Winner | Margin | Sensitivity | Falsification measurement | Basis
G-1 planform | 5×1 m ×24 (120 m²) | INCUMBENT HOLDS (no in-band alt) | +0.0% (1×20 is +7.3% q but +3.0 K out of band, needs 10.8 m stack) | cliff at band edge; ~−2.4%/aspect-step inside | pyranometer+flowmeter+tank RTD vs 15844 W; ±5% | script-backed incumbent / solver-derived alts
G-2 chaining | D=24 series × n_ch=16 | INCUMBENT = joint optimum of both axes | +0.0%; max in-band depth 96 panels | n_ch ±4 → −3.0/−2.4%; depth ×2 → −0.9% | per-stage T taps + branch ΔP; ±15% split / ±20% stage-ΔT | solver-derived, residuals measured
G-3 aerodisc | (none — not in system) | PENDING-FALSIFIABLE | n/a (no adoptable margin exists) | area deficit dominant at D≤4 m (0.9–15 m² matrix-equiv) | smoke-flow delta bench: Nu ≥+10% @ equal ΔP, sustained 30 min + outdoor joule A/B ≥800 W/m² | corpus-absence measured; area math from A9 ASSUMPTION
G-4 labyrinth | (no corpus dims; GAP) | direct burial 1.0 m deep, d 0.50 m, ≤9.7 m run, ≥1% slope + bleed valves | −30.7% run vs 1.5 m/0.30 m parity ref; air gap +58% run (REJECTED) | +1.5 m run per +0.5 m depth | paired ground RTDs + calorimeter sleeve vs 455 W; ±30% | duty script-backed (COGEN 112); k/S MODEL-PRIOR A4
G-5 cold tank+lid | (no sized spec in corpus) | tall-narrow H/D=3.0, D 0.82 m, H 2.46 m, V 1.30 m³; lid HYBRID w/ labyrinth night share | new engineering (defended against nothing — flagged) | lid area 75.4→37.7 m² across 40→80 W/m² band | net radiometer at lid plane; <40 W/m² clear-sky ε≥0.9 falsifies band | cold product script-backed; mechanism SEEN; flux A3 MODEL-PRIOR
G-6 pool ice | (question only) | REJECT (≤2 cm frost collar = shoulder trim only) | pool 0.5 kWh net vs tank 30.2 (≈1:60) | +10 W/m² → +1.1 mm ice on 1 cm film; +1 C start → −0.42 mm | nightly ice-thickness gauge vs 4.3 mm predicted; <50% or >30% re-warm falsifies | L_fusion script-backed; A2/A3/A8 labeled
G-7a chimney | 8 m | 8 m CONFIRMED (6 m fallback −0.28%) | +0.0% | 10/12 m exit band cold | stack-base anemometer traverse vs 0.636 kg/s; ±10% | solver-derived
G-7b tank shape | (unspecified) | H/D=4.0 paper / 3.0 practical; inlet top-10%, outlet bottom-10% + diffusers | usable volume 39.7%→69.9% squat→tall | 0.30 m thermocline absolute (A7) | 5-port RTD string; thermocline >0.6 m falsifies A7 | MODEL-PRIOR two-zone
G-7c damper | (unspecified) | downstream-of-HX supply junction, cold-side valve, observable node | dP-indeterminate in model (≤1.02×) → decided by observability | leakage ∝ sqrt(ΔP); ΔPs 13.3/13.9 Pa | f=0 trace: supply rise >0.5 K/h falsifies seat budget | dP v63-derived; placement logic operator-aligned
G-7d tilt | (unspecified) | 31° south provisional (mixed load), band 25–49° | ±6° around midpoint pending site table | rule-based only (numeric integration refused) | 25° vs 49° test patches, seasonal yield; <3% collapse / >10% adjustable | MODEL-PRIOR rules + A8 GAP
G-7e ducting | (unspecified) | shortest run, zero low traps, ≥1% slope or bleed valves; cold-trap bends BANNED | +2.1% friction per 2 elbows (ref 844.5 m path) | Le/D=30 per elbow (K/f=0.75/0.025) | manometer across run vs equiv-length prediction; ±25% | friction_f script-backed; K MODEL-PRIOR; bans SEEN

GAP register (consolidated): site-irradiance table · edge-loss pricing · aerodisc
dimensions · aerodisc vortex bench data · GFRC curved-shell cost · labyrinth channel
dimensions · soil thermal properties · frost depth · labyrinth duty split · measured
night-sky flux · dew-film ε degradation · night window/RH · manifold balancing hardware ·
site latitude · tilted-plane irradiance · pool re-warm fraction · thermocline thickness.
Each carries its ASSUMPTION substitute in-section; none is silently defaulted.

Companion artifacts (bank dir, committed per bank pattern):
  g1_planform_sweep.py + G1_PLANFORM_receipt.json (blake2b-256 canonical)
  g2_topology_sweep.py + G2_TOPOLOGY_receipt.json
  g3_aerodisc_eval.py  + G3_AERODISC_receipt.json
  g4_labyrinth_sweep.py + G4_LABYRINTH_receipt.json
  g5_coldtank_lid_sweep.py + G5_COLDTANK_receipt.json
  g6_poolice_sweep.py + G6_POOLICE_receipt.json
  g7_misc_sweep.py + G7_MISC_receipt.json
All scripts: py_compile-gated, MODE=dry default (dry outputs printed before each live
run), stdlib-only, urllib-not-required (no network calls in any sweep).
Supersedes: nothing sealed; extends COGEN_ACCOUNTING_v1 (row 112) geometry-wise.
The bare-93% sentence remains unsealed per standing instruction; nothing here revives it.
