# FULL-FLOW TRACE — STAGE 2 of 4: MECHANICAL, UNCAPPED (stop-and-report)

Directive: take Stage 1's thermal flows as FROZEN inputs; Stirling/expander at FULL
AVAILABILITY; honest Carnot bracket between STORAGE temps and the COLD REGISTER (the cold
tank is part of the machine — not against ambient); Rule C-1 mandatory on every efficiency
figure; flow/exergy map with remainder-at-temperature and destination. NO household number
appears anywhere in this stage (baseline enters at Stage 4 by protocol). Rows 112–118
sealed and untouched; this row supersedes the MODEL only.

Script of record: ff2_mechanical_uncapped.py (py_compile-gated; MODE=dry printed before
live; receipt FF2_MECHUNCAPP_receipt.json, sha256 b0fc48b4251788b2…, blake2b-256 canonical
890c8032e8083b59…). Frozen Stage-1 boundary (receipt FF1_THERMALUNCAPP_receipt.json, row
118): hot register Q = 79.22 kWh/d; storage-top tap 84.01 °C (band-restoring n_ch15); cold
register 16.55 °C (tank-HX pinch state); 5 h window → 15.844 kW mean through-flow.

NO STAGE-3/4 CONTENT APPEARS IN THIS REPORT (process gate honored).

==========================================================================
1. HONEST CARNOT BRACKET (machine frame, directive-compliant)
==========================================================================

  eta_C(Th=84.01 C storage top, Tc=16.55 C COLD REGISTER) = 0.18888   <- ADOPTED
  variant vs raw earth floor 14.55 C                      = 0.19448 (+0.56 pts)
  CONTRAST vs legacy ambient 25 C sink                    = 0.16522 — REJECTED for this
    stage: integrating the machine's own cold tank RAISES available work +2.37 pts over
    the ambient contrast. Sink choice is a resource decision, and the register IS the sink.
  sensitivity: ±1 K storage-top stratum ≈ ±0.23 pts eta_C
  drift risk: register at S-5 kill threshold 19.65 °C → 0.18020 (−0.87 pts); pessimistic
    23.85 °C → 0.16844 (−2.04 pts) — reservoir degradation directly prices the engine.
  Carnot-theoretic shaft ceiling, full availability: 79.22 × 0.18888 = 14.96 kWh/d
    (UNREACHABLE label: finite-delta-T transfer required; see §4 derating).

==========================================================================
2. CORPUS CONVENTION BRACKETS — CONFLICT FLAGGED, BOTH REPORTED
==========================================================================

Corpus-first sweep found TWO sealed-lineage conventions for Stirling conversion at these
temperatures, differing ~7×. Both cited, neither silently harmonized:

  A-harsh : "Stirling 5–8% OF CARNOT" — CORRECTIONS_cascade_vs_pv_coverage.md:49 (SEEN)
            → absolute band 0.94%–1.51% of heat-through
  B-gen   : "practical Stirling 7–11% OF THROUGH-FLUX" — docs/Breathing_Cascade_Spec_v1.1.md:77 (SEEN)
            → absolute band 7.00%–11.00% of heat-through
  Bridge flag (NEEDS-CITE, NOT asserted): row-112's Stirling-ELEC line 4.10 kWh/d sits
    plausibly between Bracket-B shaft 5.55–8.71 minus motor/drive/alternator/belt factors
    (unified_business_plan.md:132/:140 prose-only locators) — reconciliation owed, one
    word or an M2 dynamometer test closes it. GAP → cheater pod: stirling-convention-reconciliation.

==========================================================================
3. SHAFT-POWER SURFACE + CONSERVATION IDENTITY (Rule C-1 on every row)
==========================================================================

Full surface W(x, f) in receipt; anchor rows printed by script:

conv | f_abs  | x routed | W kWh/d | W kW(5h) | hot remaining | condenser→cold inc | identity chk
A    | 0.94%  | 1.00     | 0.75    | 0.150    | 0.00          | 78.47              | +0.0000
A    | 1.51%  | 1.00     | 1.20    | 0.239    | 0.00          | 78.02              | +0.0000
B    | 7.00%  | 0.25     | 1.39    | 0.277    | 59.41         | 18.42              | +0.0000
B    | 9.00%  | 0.50     | 3.56    | 0.713    | 39.61         | 36.05              | +0.0000
B    | 11.00% | 1.00     | 8.71    | 1.743    | 0.00          | 70.51              | +0.0000

IDENTITY: hot_remaining + condenser_increment + W = Q_hot EXACTLY at every (x, f); max
residual 0.00e+00 across the whole 24-row surface. Routing heat through the engine CONSERVES
total products — it converts HEAT→SHAFT option value, never creates energy. Therefore
"full availability" answers HOW MUCH SHAFT is extractable, not a bigger total; the routing
choice x is a policy MIX whose optimum needs the household services picture — deferred to
Stage 4 by protocol, deliberately not pre-empted here.

==========================================================================
4. FINITE-ΔT DERATING OPTION (assumption band, printed not buried)
==========================================================================

Engine-side approaches 5 K hot (84.01→79.01) + 5 K sink (16.55→21.55): eta_C′ = 0.16316
(−2.57 pts); Carnot ceiling → 12.93 kWh/d. ASSUMPTION-labeled (GAP → cheater pod:
finite-dt-approaches-measured); the derated figure brackets the realistic install.

==========================================================================
5. FLOW/EXERGY MAP (nodes, kW, remainder-at-temperature + destination)
==========================================================================

Reporting points: A-mid (f_abs 1.228%) and B-mid (f_abs 9.0%), x = 1.0:

Node | A-mid      | B-mid      | Falsifier (one per node)
M0 hot-tank tap | 15.844 kW @ 84.01 C | same | Stratified RTD string: top zone ≥ predicted −2 K else eta_C overstated
M1 engine inlet | 15.844 kW @ ~79.0 C effective | same | Manifold T probe + flowmeter vs x×15.844 kW ±15%
M2 SHAFT OUTPUT | 0.195 kW (0.97 kWh/d) | 1.426 kW (7.13 kWh/d) | Dynamometer/Prony-brake calorimetry vs predicted ±20% (bracket width absorbs the convention spread)
M3 condenser rejection | 15.649 kW @ ~21.6 C | 14.418 kW @ ~21.6 C | Cold-loop flowmeter + ΔT vs predicted ±10%; reject T ≥ 21.5 ±1.5 C confirms approach
M4 bypass remainder | 0.000 kW at x=1.0 | 0.000 kW | Duct T/RH traverse vs (1−x) share ±10% (x<1 rows only)

M3 DISPOSITION (Rule C-1, mandatory form): the complementary ~98.8%/91.0% of tapped heat is
rejected at ~21.6 °C INTO THE COLD-TANK COPPER-COIL CIRCUIT (concept SEEN: ingested.sqlite
row 17 cold-tank-B coil) — captured as LOW-GRADE cold at 1.7% exergy grade; coupling to the
machine loop is labeled PROPOSAL pending hydraulic-separation design (double-count guard:
this increment is already inside Stage 1's cold-register accounting when x=1; the identity
in §3 shows exactly how much, so nothing is counted twice across stages).

Exergy balance (T0 = cold register 16.55 °C, machine frame):
  A-mid: X_in 14.96 = shaft 0.97 + low-grade retained 1.33 + destroyed-in-engine 12.66 kWh/d
  B-mid: X_in 14.96 = shaft 7.13 + low-grade retained 1.22 + destroyed-in-engine 6.61 kWh/d
Read honestly: at A-mid the engine destroys ~85% of its exergy budget internally; the B
convention's survival depends entirely on which is the real machine. That question is the
reconciliation flag of §2, not a computation.

==========================================================================
6. ALTERNATIVE-SOURCE ROW (recorded separately, NEVER additive)
==========================================================================

Hot tap at v63 TARGET_TEMP 264 °C (script-backed, line 115) against the same register:
eta_C = 0.46067 (2.44× the solar tap) → Carnot ceiling 36.5 kWh/d shaft; applying the
A-harsh fractions at the hotter tap: 1.82–2.92 kWh/d. This is a SOURCE CHANGE (Arm-2 fuel
113.2 kWh/d row), not an adder to Section 3; Stage 2 boundary remains the SOLAR arm per
directive. Recorded so the eventual mix decision sees both reach envelopes.

==========================================================================
VERDICT / ISSUES / NEXT ACTIONS
==========================================================================

VERDICT: At FULL AVAILABILITY from the frozen Stage-1 thermal boundary, the honest
machine-frame Carnot bracket is eta_C = 0.1889 (storage top 84.01 °C vs cold register
16.55 °C — integrating the tank adds +2.37 pts of available work versus the legacy ambient
contrast). Shaft ceilings: Carnot-theoretic 14.96 kWh/d (unreachable, labeled); corpus
convention A-harsh (5–8% of Carnot, SEEN) 0.75–1.20 kWh/d; convention B-generator (7–11% of
through-flux, SEEN) 5.55–8.71 kWh/d; finite-ΔT derating pulls the ceiling to 12.93. The
conservation identity closes EXACTLY at every routing point (max residual 0.00e+00): the
engine converts heat to shaft option value without creating total product, so "uncapped"
prices the shaft and defers the mix policy to Stage 4. Rule C-1 honored on every figure;
condenser remainder dispositioned to the cold-tank coil circuit as low-grade cold
(PROPOSAL-labeled coupling). Basis labels: temperatures SCRIPT-BACKED (FF1 receipt, patched
v63); fractions CORPUS-SEEN with locators; derating/approaches MODEL-PRIOR ASSUMPTIONs,
GAP'd.

ISSUES:
- Convention conflict is REAL and unresolved: A-harsh vs B-generator differ ~7.4× at these
  temperatures, both carry sealed-lineage citations. No silent harmonization performed;
  both brackets carried through every downstream number. The row-112 4.10 kWh/d elec line
  bridges plausibly to B-minus-drivetrain but that bridge is NEEDS-CITE, not asserted.
- Cosmetic print defect disclosed: the M4 "(if x<1: …)" echo evaluates at x=1.0 and prints
  0.000 even for x<1 map rows; the RECEIPT and the §3 table carry the correct non-zero
  hot-remaining terms for every x — no number in this report derives from the echo.
- Condenser-to-cold-tank coupling remains PROPOSAL: hydraulic separation un-designed; until
  then the M3 increment is accounted inside Stage 1's cold register via the §3 identity,
  never added again.

NEXT ACTIONS (max 3):
1. AUTHORIZE STAGE 3 (mechanical → alternator): inputs frozen — this stage's shaft curve
   W(x,f), exergy map, and M-node falsifiers become Stage 3's boundary conditions verbatim;
   the alternator sizes against the CURVE, not a nameplate.
2. One word (or one bench test) to resolve the Stirling convention: an M2 dynamometer
   measurement settles A-vs-B empirically and simultaneously closes the row-112 4.10
   reconciliation; until then Stage 3 will carry BOTH brackets like this stage does.
3. Keep the x-routing mix decision open until Stage 4 household numbers exist — Stage 2
   deliberately did not optimize it (identity shows routing changes only the product MIX).

STAGE COMPLETE — AWAITING OPERATOR AUTHORIZATION FOR STAGE 3
