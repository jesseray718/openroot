# FULL-FLOW TRACE — STAGE 1 of 4: THERMAL, UNCAPPED (stop-and-report)

Directive: trace the row-116 serial+earth machine at FULL UNINHIBITED production with NO
demand caps; household baseline enters only at Stage 4 as a downstream consumer. Rows
112–116 sealed and untouched; this row supersedes the MODEL only. Script of record:
ff1_thermal_uncapped.py (py_compile-gated; MODE=dry printed before live; receipt
FF1_THERMALUNCAPP_receipt.json, blake2b-256 canonical 2eaa6275cf4e9669e9e5fb5647183b4f…).
NO STAGE-2/3/4 CONTENT APPEARS IN THIS REPORT (process gate honored).

==========================================================================
1. WHAT WAS COMPUTED (all terms printed by script; closure identities shown)
==========================================================================

Grid: inlet-RH target {40,35,30,25,20,15,10}% × wetted area {50,150,300,600} m², total
useful = cold(enthalpy basis) + hot register(uncapped). Outlet humidity obeys the SEALED
row-112 constant-enthalpy closure w_out = min(0.95·w_sat(T_sup), w_cap) with
w_cap=(h_in−1.005·T_sup)/(2501+1.86·T_sup) — a dry-review catch: the saturation shortcut
alone would CREATE enthalpy above Twb (first draft showed −32.9 kWh/d "cold" at RH40×50 m²,
i.e., impossible negative capture); fixed pre-live, and every grid row now respects the
inlet enthalpy line (sanity check: 0 rows exceed 2.2× the sensible ceiling).

PEAK (basis=script-backed): inlet RH 40% × 600 m² wetted wall →
  TOTAL USEFUL CAPTURE = 180.9 kWh/day
    COLD register = 101.7 kWh-eq/d ENTHALPY basis [65.4 sensible basis; overlap disclosed]
    HOT register  = 79.22 kWh/d uncapped (= banked useful collection 79.22 − regen 0.0)
    REGEN         = 0.0 kWh/d (desiccant IDLE at peak)
    WATER         = −49.3 kg/d → CONDENSATE RECOVERED (sign flip vs makeup regimes)
  Runner-up RH40%×300 m² = 172.6 (peak margin +8.3 kWh/d). The flow split that maximizes
  BOTH products simultaneously is the corner solution: AMBIENT air, no pre-drying, maximum
  realistic wetted area — because at full flow the ground-floor condensing harvest
  (surface 14.55 °C BELOW the ~19.4 °C inlet dew point) captures the ambient stream's
  LATENT inventory on top of sensible depression, while drying throws that latent away AND
  charges a regen bill for it. Stated plainly: **the desiccant stage is a NET LIABILITY for
  uncapped cold maximization.** Row-116's regime bought falsification MARGIN (kill threshold
  depth), which this exercise explicitly does not price. No contradiction with rows
  115/116 — different objective functions; both ledger'd.

S-5 ceiling context (basis=script-backed against S-5 bound): the 65.5 kWh/d sensible
ground-floor ceiling is NOT the whole uncapped story — the enthalpy-basis capture exceeds it
because the ambient stream carries latent the dried feed lacks (latent harvested as
condensate below dew point). Ceiling remains valid WITHIN its stated frame (sensible-only).

==========================================================================
2. NODE TRACE — kW through the design-day collection window (peak point)
==========================================================================

Node | T(°C) | Enthalpy flux (kW) | Falsifier (one per node)
N0 ambient intake   | 35.00 | 45.4 | Anemometer traverse vs 0.636 kg/s ±10% AND pyranometer plane flux ≥800 W/m² gating
N1 post-desiccant   | 35.00 | 45.4 | Stage-1 outlet T/RH pair vs predicted state (±1.5 K, ±3 pts RH) — idle/bypassed at peak: bypass damper position logged instead
N2 labyrinth supply | 14.55 | 25.1 | Supply T/RH pair + undisturbed-soil RTD (S-5 spec); soil pull 20.3 kW in-window
N3 tank-HX air out  | 16.55 | 26.4 | HX-outlet RTD pair vs pinch prediction ±1.5 K (+2.0 K ASSUMPTION carried from S-1)
N4 panel outlet     | solver cross-check: n_ch16 → flow 0.6324, T 82.19 °C (OUT of band, expected: cooler inlet shifts outlet −0.9 K); n_ch15 → flow 0.5999, T 84.01 °C IN BAND (S-1 band-restoring channel count), q 15.4 kW | Flowmeter + tank RTD vs q-form prediction ±5% (row-114 G-1 suite)
N5 storage register | integral: hot 79.22 kWh/d; cold dual-basis above | Stratified RTD string (5 ports) charge/discharge audit

Every node inherits its basis label from the script receipt: states MODEL-PRIOR via the
sealed psychrometric toolbox (Magnus psat / Stull Twb / h-of-(T,w)); flows and collector
outlet SCRIPT-BACKED through patched v63 compute_flow (residuals 6.5e-05 class, converged).

==========================================================================
3. SURPLUS/PARASITIC LEDGER (every term printed; closure shown)
==========================================================================

  solar incident (24 panels × 950 W/m² × 5 h × abs .95 × τ .88)  = 476.5 kWh/d
  useful collected (banked q-form, top1 sha fd796fd1…)            =  79.2 kWh/d
  STACK REJECTION (incident-minus-useful remainder; v63 rad-to-sky
    @273 K + conv-to-ambient internal terms; decomposition labeled APPROXIMATE)
                                                                  = 397.3 kWh/d
    Rule C-1 disposition: rejected at panel-surface temperatures to SKY and AMBIENT AIR,
    outside the machine boundary; not reclaimable at useful temperature in this config
    (selective surface ε=0.10 already minimizes the radiative leg). GAP registered for a
    measured stack-rejection decomposition.
  regen diversion                                                 =   0.0 kWh/d (idle at peak)
    disposition when active (per S-2 lineage): returns via regen-bed exhaust (vented
    moisture+heat); no storage credit claimed.
  HOT REGISTER uncapped = useful 79.22 − regen 0.00               =  79.22 kWh/d
    [closure residual +0.0000 kWh — CLOSES EXACTLY]
  COLD REGISTER = 101.7 kWh-eq/d enthalpy [65.4 sensible]; overlap = condensate harvest
    (disclosed, not hidden)
  WATER TERM: 49.3 kg/d condensate RECOVERED (corpus doctrine SEEN: openroot_content_graph
    .sqlite chunks rowid:11 & rowid:36 — "rainwater harvesting, condensate recovery, or
    aquifer access"; rowid:8 — "Natural groundwater connection or rain catchment")
  duct/pinch: +2.0 K placement shift across HX/ductwork (S-1 ASSUMPTION; same enthalpy
    relocated — no kWh claimed, disclosed not double-counted)
  RMH-arm equivalence (row-112 Arm-2 anchors): fuel 113.2 kWh/d × η 0.70 = 79.2 kWh/d heat
    — parity with the solar arm; ALTERNATIVE SOURCE row, never additive.

==========================================================================
4. VERDICT / ISSUES / NEXT ACTIONS
==========================================================================

VERDICT: Uncapped thermal peak = 180.9 kWh/day total useful capture at ambient-inlet ×
600 m² earth-coupled wetted wall: cold 101.7 kWh-eq/d (enthalpy basis; 65.4 sensible),
hot 79.22 kWh/d, regen 0.0, condensate recovered 49.3 kg/d. Solar-side ledger closes at
+0.0000 kWh residual. The optimization is real (not a trade): ambient feed dominates every
dried-feed row on total useful because condensing harvest adds the latent inventory the
desiccant would have stripped-and-ventilated. Coverage-vs-household comparison DEFERRED to
Stage 4 by protocol — deliberately absent here.

ISSUES:
- First-draft enthalpy-creation bug caught in dry review (negative cold at low-area rows);
  fixed with the sealed constant-enthalpy closure BEFORE any live run. Disclosed here so
  the audit trail shows the correction, per append-only culture.
- Stack-rejection decomposition (397.3 kWh/d) is an incident-minus-useful remainder labeled
  APPROXIMATE — v63 evaluates rad/conv terms inside the running-T profile without emitting
  them separately; a measured decomposition needs a pyranometer + back-surface IR survey
  (GAP → cheater pod: stack-rejection-decomposition-measured).
- The peak sits at the grid CORNER (max area, zero drying): honest statement is that the
  model family prefers more wetted wall and ambient feed monotonically; extrapolating past
  600 m² was refused (A_CHAR=100 m² is itself an ASSUMPTION carried from S-2/S-5, GAP'd),
  and reservoir limits (S-5 drift analysis) were NOT re-priced here — Stage 1 measures the
  machine's natural flow, the reservoir question stays owned by row 116 §S-5.

NEXT ACTIONS (max 3):
1. AUTHORIZE STAGE 2 (mechanical, uncapped) — inputs are frozen: this stage's node table
   and dual-basis registers become Stage 2's boundary conditions verbatim.
2. Instrumentation order if adopted: the N2/N3 node pair (supply T/RH + soil RTD) first —
   they falsify the condensing-harvest premise cheapest.
3. Keep row-116's desiccant regime decision OPEN pending Stage 4: margin-value (row-116)
   vs cold-maximization (this row) is a policy choice the operator makes with household
   numbers in front of them, not now.

STAGE COMPLETE — AWAITING OPERATOR AUTHORIZATION FOR STAGE 2
