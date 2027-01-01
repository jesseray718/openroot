# FULL-FLOW TRACE — STAGE 3 of 4: MECHANICAL → ALTERNATOR (stop-and-report)

Directive: alternator sized against Stage 2's SHAFT CURVE (not a nameplate); efficiency-
vs-load curve and the real operating point; night part-load behavior (RMH arm); generated
electricity at MAX daily with Rule C-1 disposition of the alternator's rejection heat
(temperature + capturability at useful temp); then CASCADE TOTAL UTILIZATION derived
honestly — the number the "~93% utilization" doctrine has been waiting for. NO household
number appears in this stage (baseline enters at Stage 4 by protocol). Rows through 119
sealed and untouched; this row supersedes the MODEL only.

Script of record: ff3_alternator_conversion.py (py_compile-gated; MODE=dry printed before
live; receipt FF3_ALTCONV_receipt.json, sha256 a0cb505e187c372c…, blake2b-256 canonical
692fa6246c3c524f…). Frozen Stage-2 boundary (FF2_MECHUNCAPP_receipt.json, row 119): pool
79.22 kWh/d; machine-frame eta_C 0.18888; X_in(pool) 14.96 kWh-ex/d; grades hot 0.1889 /
condenser-cold 0.0170; shaft bands A 0.74–1.20 kWh/d (window 0.149–0.239 kW), B
5.55–8.71 (1.109–1.743 kW), conventions carried UNRESOLVED since Stage 2.

NO STAGE-4 CONTENT APPEARS IN THIS REPORT (process gate honored).

==========================================================================
1. CONVERSION MODEL (basis labels throughout)
==========================================================================

Alternator per-unit loss model eta_alt(l) = l/(l + p0 + p1·l²) with p0 = 0.035 no-load
(iron+windage), p1 = 0.045 copper-at-rated; bands p0 ∈ [0.025,0.05], p1 ∈ [0.03,0.06]
printed as sensitivity. Model-PRIOR literature shape (GAP → cheater pod:
alternator-efficiency-curve-measured). Drivetrain eta_drive = 0.96 (belt/gearbox band
0.95–0.97; locator unified_business_plan.md:132/:140 — PROSE-only factors, so the band is
MODEL-PRIOR too, GAP'd site-specific).

Curve (script-printed): l=0.05→eta_chain 0.564 · 0.10→0.709 · 0.20→0.811 · 0.30→0.849 ·
0.50→0.879 · 0.65→0.886 · 0.80→0.889 · 1.00→0.889; peak-efficiency load l* = √(p0/p1) =
0.882. The chain sags gracefully into part-load — no cliff — which is what makes small
nighttime RMH operation viable at reduced throughput.

==========================================================================
2. REAL OPERATING POINT (sized against the CURVE, not a nameplate)
==========================================================================

Two sizing decisions printed side by side (decision-relevant, not buried):
  - SINGLE MACHINE S = 2.179 kW (1.25 × B-max window 1.743 kW) — the only rational choice
    while the Stirling convention conflict stands, because one machine must serve both
    brackets until reconciliation collapses them.
  - A-MATCHED S = 0.299 kW alternative, shown to expose the sizing sensitivity.

Operating points (x=1.0 mid-edge unless noted):
  day solar full   [B] shaft 1.426 kW → l = 0.655, eta_chain = 0.8865 → 6.32 kWh/d electric
  day solar full   [A] shaft 0.194 kW → l = 0.089, eta_chain = 0.6873 → 0.67 kWh/d electric
  night RMH @ 50% throughput [B] shaft 0.713 kW → l = 0.327, eta_chain = 0.8559
  night RMH @ 25% throughput [B] shaft 0.356 kW → l = 0.164, eta_chain = 0.7861
  night idle → zero everywhere (engine off; no phantom generation claimed)
Night DAILY kWh depends on RMH burn schedule + storage discharge timing — a household-time-
domain question DEFERRED to Stage 4 by protocol; this stage reports conversion efficiency
per throughput ratio only, and says so rather than inventing a burn pattern.

MAX DAILY GENERATED ELECTRICITY (both conventions carried):
  A-band: 0.87 kWh/d on the single machine (hi edge, l=0.11) — or 1.06 on an A-matched
    0.299 kW machine (+22%: at the low bracket, SIZING moves output more than physics does;
    printed as decision-relevant).
  B-band: 7.75 kWh/d (hi edge, l=0.80, eta_chain 0.889) on either rating — at the top
    bracket both machines sit near the loss-model knee, so sizing stops mattering.
  Range honest summary: the alternator delivers between ~0.9 and ~7.8 kWh/day electric
  depending on which sealed corpus convention is real; that spread IS the Stage-2
  reconciliation flag's economic price.

==========================================================================
3. ALTERNATOR REJECTION HEAT — RULE C-1 DISPOSITION
==========================================================================

Worst-case rejection (B-hi edge, single machine): 0.97 kWh/d ≈ 1.2% of pool, rejected at
winding/iron temperature ~55–90 °C above the sink (small PM-machine band, MODEL-PRIOR;
GAP'd). Capturable at useful temperature? IN PRINCIPLE YES: the reject band sits BELOW hot-
storage top (84.01 °C) and ABOVE the cold register (16.55 °C), so a check-valved tap into
the storage TOP loop is thermodynamically legal. Engineering call, stated plainly: credit
it ONLY IF the plumbing exists anyway; otherwise vent to compartment (summer: negligible;
winter: minor compartment heat). It is NOT counted in any Section-4 numerator below —
conservative counting, disclosed. Falsifiers: ALT-1 load-bank electrical measurement vs
predicted ±10% at each l; ALT-2 loss calorimetry (compartment ΔT × airflow) verifying the
disposition magnitude; ALT-3 winding/iron RTD pair confirming the reject-temperature band
(the capture-legality test).

==========================================================================
4. CASCADE TOTAL UTILIZATION — THE DOCTRINE NUMBER, DERIVED
==========================================================================

Counting variants computed across x ∈ {0…1} × both brackets (full surface in receipt;
none silently preferred):

x    band  W_elec   V1 loose    V2 strict   V3 exergy
0.00  B    0.000    100.00%     100.00%     100.00%*
0.25  B    1.401     99.52%      76.77%      86.41%
0.50  B    3.051     99.35%      53.85%      74.48%
0.75  B    4.695     99.18%      30.93%      62.51%
1.00  A    0.667     99.62%       0.84%      13.33%
1.00  B    6.320     98.98%       7.98%      50.41%

  V1 LOOSE FIRST LAW (all products credited incl. low-grade condenser cold): 99.0–100.0%.
    The machine's internal first-law closure is essentially total — the Stage-2 identity
    leaves only the uncredited alternator parasitic as leakage.
  V2 STRICT FIRST LAW (low-grade cold credit EXCLUDED): collapses to 0.8% at full A-routing
    and 7.98% at full B-routing — this variant quantifies exactly how much the cold-product
    credit is worth (~91 pts at B-full). At x=0 there is no engine and V2=100% trivially.
  V3 SECOND LAW (exergy basis, T0 = cold register 16.55 °C): ranges 13.3–100%, with the
    *disclosed* caveat that x=0 rows sit near 100% TAUTOLOGICALLY (no destruction occurred;
    stored heat credited at full work potential). The honest ENGINE-RUNNING sub-range is
    13–86% depending on bracket and routing depth.

DOCTRINE RECONCILIATION ("~93% utilization"): our derived V1 lands 99.0–100.0% under
FULL-CREDIT counting — ABOVE the doctrine number. Therefore 93% is reproducible ONLY under
a stricter chargeback convention (real storage self-discharge + duct/routing losses — never
measured here; GAP → cheater pod: storage-self-discharge-rate), i.e., V1 minus a named
chargeback term. Under second-law accounting the machine delivers 13–86% quality-adjusted.
CONCLUSION, printed as the standing rule this row proposes: quote "~93%" ONLY as a first-
law captured-fraction claim WITH its chargeback convention named; NEVER as a quality or
utilization measure. The doctrine number is now DERIVED with every complement dispositioned
— not asserted, not killed, located.

==========================================================================
VERDICT / ISSUES / NEXT ACTIONS
==========================================================================

VERDICT: Sized against Stage 2's curve (loss model p0=0.035/p1=0.045, MODEL-PRIOR bands
printed; drivetrain 0.96), the real operating point is l≈0.66 day-full B-mid (eta_chain
0.887), sagging gracefully to 0.856/0.786 at night RMH half/quarter throughput. Max daily
generated electric spans ~0.87–7.75 kWh/d ACROSS THE TWO UNRESOLVED CORPUS CONVENTIONS
(A-band low end up to B-band hi edge) — that spread is the economic price of the Stage-2
reconciliation flag and cannot be narrowed by computation, only by measurement (M2
dynamometer) or operator word. Alternator rejection worst case 0.97 kWh/d at ~55–90 °C is
capturable in principle via a storage-top check-valve tap but deliberately NOT credited
(conservative). Cascade total utilization: V1 loose-first-law 99.0–100.0%, V2 strict
0.8–100%, V3 second law (engine-running) 13–86%; the ~93% doctrine is reproduced-as-first-
law-with-named-chargebacks and REFUTED as a quality measure. Basis labels: temperatures and
pool SCRIPT-BACKED (rows 118/119 receipts); curves and loss constants MODEL-PRIOR GAP'd;
locators cited where SEEN (business-plan :132/:140 prose).

ISSUES:
- The Stirling convention conflict (A-harsh vs B-generator, ~7× apart) now prices directly
  into electricity: the honest daily-generation statement is a SPAN (≈0.9–7.8 kWh/d), not
  a point. One dynamometer measurement or one operator word collapses it; until then every
  downstream number travels bracketed.
- Nighttime daily kWh was deliberately NOT fabricated: conversion efficiency per throughput
  ratio is reported, and the burn-schedule/dispatch mapping is Stage 4's household-domain
  problem by protocol.
- V3's near-100% at x=0 is disclosed as tautological (no destruction when no engine runs);
  quoting the full V3 range without that caveat would mislead — the caveat travels with the
  number in the sealed text.

NEXT ACTIONS (max 3):
1. AUTHORIZE STAGE 4 (electrical, full-system view): frozen inputs are this stage's
   span-bounded generation, rejection disposition, and V1/V2/V3 tables; the household
   baseline (row-112 D-2 breakdown) enters HERE as a downstream consumer, excess cold gets
   its alternate-use list, and battery sizes against the actual production curve.
2. Close the convention flag if possible: M2 dynamometer/Prony-brake test settles A-vs-B
   empirically AND closes the row-112 4.10-elec bridge (two flags, one measurement).
3. Adopt the proposed standing rule for 93%-class claims (first-law captured fraction with
   named chargebacks; never quality) into SEMANTIC_CHAIN_SPEC v2 alongside Rule C-1.

STAGE COMPLETE — AWAITING OPERATOR AUTHORIZATION FOR STAGE 4
