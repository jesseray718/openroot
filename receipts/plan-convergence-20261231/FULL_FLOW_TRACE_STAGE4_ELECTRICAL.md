# FULL-FLOW TRACE — STAGE 4 of 4: ELECTRICAL, FULL SYSTEM VIEW (FINAL REPORT)

Directive executed: NOW bring the household in, as a DOWNSTREAM CONSUMER — never as a
production governor. Rows through 120 sealed and untouched; this row supersedes the MODEL
only. Script of record: ff4_household_coupling.py (py_compile-gated; MODE=dry printed and
hand-reviewed before live; receipt FF4_HOUSEHOLDCOUPLING_receipt.json, sha256
b9f2c550fa8e7f9a…, blake2b-256 canonical 1f1bfe571ee6683b…). Frozen input chain loaded
PROGRAMMATICALLY from the banked receipts (not hardcoded — provenance auditable):
FF1_THERMALUNCAPP_receipt.json (row 118) · FF2_MECHUNCAPP_receipt.json (row 119) ·
FF3_ALTCONV_receipt.json (row 120). Household baseline INHERITED from row 112 verbatim
(SEEN locators COGEN_ACCOUNTING_v1.md:214-216 end-use lines, :234-237 AC cap; NOT re-fetched
per standing directive): 61.64 site kWh/d = heat 26.17 + water-heat 11.29 (thermal services
37.46) + AC 5.63 site-elec @COP 3.5 (=19.71 thermal) + refrigerators 2.29 + other 16.26;
unmatched electric 18.55. v63 constants SCRIPT-BACKED (L_fusion 334 kJ/kg, vendor line 20).

DRY-REVIEW DISCLOSURE (append-only culture — every fix named): first draft computed the
electric span from the MINIMUM A-band row (0.47 kWh/d, a suboptimally-sized machine case)
instead of Stage 3's sealed definition (best single-machine output per band: 0.87–7.75);
caught in dry review, fixed with an ASSERTION codifying the sealed span so no later stage
can silently redefine it; two hardcoded table numbers replaced with dynamic recomputation
(3.16x → 3.17x). No live number ever derived from the defective variant.

==========================================================================
1. COLD REGISTER vs THE AC LINE — THE CAP APPEARS HERE AS DEMAND
==========================================================================

  AC thermal absorption line = 5.63 × 3.5 = 19.705 kWh_th/d   [INHERITED row-112]
  Cold supply (enthalpy basis, FF1 frozen) = 101.73 kWh_th/d → AC-line coverage 100.0%
  SURPLUS COLD = 82.03 kWh_th/d — alternate uses, per the directive's named list:
    - ICE RESERVE: theoretical max freeze rate 884 kg/d at L_fusion 334 kJ/kg (v63 line 20,
      SCRIPT-BACKED); realistic capture fraction GAP'd (cheater pod:
      ice-maker-capture-efficiency). Illustrative arithmetic: a 200 kg reserve consumes
      18.6 kWh_th = 22.6% of one night's surplus draw — the surplus dwarfs any residential
      reserve strategy.
    - CONDENSATION FROM THE HUMID VENT STREAM: double-count guard printed explicitly —
      the 49.3 kg/d condensate IS the water side of the enthalpy-basis cold register
      (latent harvest), NOT an additional product. It cannot be credited twice.
    - AQUAPONICS CHILL: tank-volume-dependent; no corpus/site number for this household →
      GAP (cheater pod: aquaponics-load-site-specific). Qualitative reading only: surplus
      82 kWh_th/d exceeds any plausible grow-tent chill load by orders of magnitude.
    - FOOD PRESERVATION: small continuous load → GAP (cheater pod:
      incremental-refrigeration-load); same qualitative reading: trivially served.

==========================================================================
2. ELECTRICITY vs BASELINE LINES + BATTERY SIZING ON THE ACTUAL PRODUCTION CURVE
==========================================================================

  Generated span (Stage-3 sealed definition, asserted): 0.87–7.75 kWh/d electric.
  vs the 16.26 "other" line (directive denominator): coverage 5.3%–47.7%.
  vs the 18.55 unmatched-electric line (fridge + other):            coverage 4.7%–41.8%.
  The SPAN WIDTH is the unresolved Stirling convention conflict carried since Stage 2 —
  coverage cannot honestly be stated as a point until M2 dynamometer measurement or one
  operator word collapses it. Residual gap to full unmatched-electric service:
  10.80–17.68 kWh/d → grid, or RMH Arm-2 dispatch (fuel 113.2 kWh/d parity row, FF2 §6).

  BATTERY SIZING on the production curve (not a nameplate guess): generation sits INSIDE
  the 5 h collection window; the electric gap is nocturnal. Band computation over
  night-share ∈ {0.4,0.5,0.6} (MODEL-PRIOR, GAP'd: nocturnal-load-profile-measured) ×
  load-shift ∈ {0,0.25,0.5} (appliances runnable inside the sun window) ÷ (DoD 0.8 ×
  η_inv 0.95, MODEL-PRIOR):
    usable band 2.84–13.96 kWh; nameplate ~3.5–17.4 kWh.
  Load-shifting cuts the TOP of the band by up to 50% — strategy printed, optimum NOT
  chosen: dispatch policy is the operator's, and choosing it here would pre-empt Stage 4's
  own consumer framing. Self-discharge chargeback folded into the DoD band nominally only
  (GAP: battery-cycle-audit-measured).

==========================================================================
3. FULL-SYSTEM LEDGER — NO CAPS ANYWHERE (total captured / total needed / surplus)
==========================================================================

  THERMAL-HOT : captured 79.22 vs needed 37.46 → coverage 100.0% | surplus 41.76 kWh/d.
    Closure echo (the interpretive payoff of the whole exercise): the old "cap" never
    destroyed energy — collection was ALWAYS 79.22, and the cap merely redistributed it
    (37.46 stored + 41.76 routed). Uncapped, the SAME 41.76 surplus exists with NO routing
    obligation: free optionality (storage-loss headroom, expansion, winter export),
    dispositioned by policy, not by physics.
  THERMAL-COLD: captured 101.73 (enthalpy basis; sensible variant 65.35 disclosed in FF1)
    vs AC-line needed 19.71 → coverage 100.0% | surplus 82.03 kWh_th/d (alternate uses §1;
    condensate 49.3 kg/d disclosed as its water side, never additive).
  ELECTRIC    : generated 0.87–7.75 vs unmatched 18.55 → coverage 4.7%–41.8% (SPAN) |
    residual 10.80–17.68 kWh/d to grid/storage/RMH.
  DISPLACEMENT READING (alternative ledger, printed not chosen): thermal cold serving the
    AC line removes the 5.63 kWh/d site-electric AC draw ENTIRELY; under that bookkeeping
    the electric problem is fridge+other 18.55 against the same 0.87–7.75 span — identical
    conclusion, different accounting. Both readings travel; neither is silently preferred.
  TOTAL PICTURE: services 61.64 site kWh/d (row-112 inherited); uncapped machine supply =
    180.9 kWh_th/d thermal + 0.9–7.7 kWh/d electric. Thermal services (37.46 + 19.71 =
    57.17 kWh_th) are covered 3.17× OVER. THE BINDING CONSTRAINT IS NO LONGER THE DEMAND
    CAP. It is (i) the Stirling convention reconciliation setting the electric span width,
    (ii) S-5 reservoir drift pricing longevity (~7 yr horizon on an acre, mitigations
    sign-checked), (iii) battery/dispatch logistics for the electric residual. That is the
    honest full-system verdict of the uncapped trace: the demand-cap framing of rows
    112–116 was BOOKKEEPING, NOT PHYSICS — superseded in this trace's model, sealed rows
    untouched. Corollary for the open policy question: with thermal services covered 3.17×
    over and zero regen spend at the peak configuration, adopting the row-116 desiccant
    margin-regime is purely OPTIONAL — it buys falsification depth (kill threshold 19.65 °C)
    at a 41.76 kWh/d diversion cost the household does not need spent. Operator's call,
    now fully informed by both ledgers.

==========================================================================
4. STAGE-GATE SUMMARY TABLE (output contract)
==========================================================================

Stage | Output                                                              | Basis                                                        | Falsifier
1     | Peak total useful 180.9 kWh/d: cold 101.7 enth [65.4 sens] + hot 79.22; regen 0.0 (desiccant idle = net liability for cold-max); condensate 49.3 kg/d recovered; solar ledger closes +0.0000 | SCRIPT-BACKED: patched v63 + sealed psychrometric toolbox; receipt FF1 blake2b 2eaa6275… | N0 anemometer traverse + pyranometer ≥800 W/m² gating; N1 stage-1 outlet T/RH pair
2     | Shaft ceilings: Carnot-theoretic 14.96 (unreachable) / A-harsh 0.75–1.20 / B-gen 5.55–8.71 kWh/d; eta_C machine frame 0.18888 (+2.37 pts vs ambient contrast); conservation identity closes EXACTLY (max|r| = 0) | SCRIPT-BACKED temps (FF1) + CORPUS-SEEN conventions (CORRECTIONS:49; Breathing:77); receipt FF2 sha256 b0fc48b4… | M2 dynamometer/Prony-brake ±20% settles A-vs-B empirically
3     | Generated-electric SPAN 0.87–7.75 kWh/d single machine; op point l=0.655 eta_chain 0.8865 day-full; rejection 0.97 kWh/d dispositioned NOT credited; V1 99.0–100.0% / V3 engine-running 13–86%; "~93%" doctrine LOCATED (first-law-with-named-chargebacks ONLY) | MODEL-PRIOR loss bands GAP'd; SCRIPT-BACKED frozen chain; receipt FF3 blake2b 692fa624… | ALT-1 load bank ±10%; ALT-2 loss calorimetry; ALT-3 winding RTD pair
4     | Full-system uncapped ledger: thermal services covered 3.17× OVER (hot surplus 41.76, cold surplus 82.0); electric coverage 4.7–41.8% of unmatched 18.55 (span); battery band usable 2.8–14.0 kWh; constraints relocated to convention-reconciliation + reservoir + dispatch | INHERITED row-112 baseline (SEEN COGEN:214-216/:234-237, not re-fetched); receipts FF1–3 chained programmatically; receipt FF4 blake2b 1f1bfe57… | Household submeter audit vs predicted spans; ice/aquaponics loads measured BEFORE credit

==========================================================================
VERDICT / ISSUES / NEXT ACTIONS
==========================================================================

VERDICT: With the household admitted strictly as a downstream consumer and no cap imposed
anywhere, the uncapped serial+earth machine covers THERMAL services completely and
generously — hot 79.22 vs 37.46 needed (surplus 41.76, identical in value to the old routed
surplus because collection was always the natural flow) and cold 101.73 vs 19.71 AC-line
thermal (surplus 82.03 feeding ice/condensation/aquaponics/preservation alternates) — a
3.17× thermal over-supply. ELECTRIC service is the binding frontier: generated span
0.87–7.75 kWh/d covers 4.7–41.8% of the unmatched 18.55 line, with nocturnal battery needs
of 2.8–14.0 kWh usable depending on night-share/load-shift policy. The demand-cap framing
of rows 112–116 is SUPERSEDED IN THIS TRACE'S MODEL: caps were bookkeeping, not physics;
the true constraints are the unresolved Stirling convention (span width), reservoir drift
(longevity), and dispatch logistics (electric residual). Baseline numbers inherited from
row 112 verbatim; every household-facing figure carries its locator, basis label, or GAP.

ISSUES:
- The electric answer is a SPAN until the A-vs-B convention conflict resolves; quoting a
  point estimate would launder an unresolved ~7× corpus conflict into false precision.
- All battery/sizing parameters beyond the frozen chain (night-share band, DoD, η_inv,
  shift fractions) are MODEL-PRIOR and GAP'd — the band is honest about its inputs, and
  the dispatch OPTIMUM was deliberately not chosen (operator policy domain).
- Three earlier-stage disclosures travel with this final report: Stage 2's M4 echo defect
  (receipt terms correct), Stage 3's tautological-V3 caveat (x=0 ≈100% means "no
  destruction occurred"), and this stage's dry-review span-definition fix (assertion now
  codifies the sealed Stage-3 span so future stages cannot drift).

NEXT ACTIONS (max 3):
1. Resolve the Stirling convention with ONE measurement (M2 dynamometer/Prony-brake ±20%)
   or one operator word — it collapses the 0.87–7.75 span AND closes the row-112 4.10-elec
   bridge simultaneously; every downstream electric number tightens when it does.
2. Push authorization now covers eight commits (f3a6eb6 … this row's); a single "push"
   word ships the full pending set fast-forward-only with ls-remote verification.
3. Instrumentation build-order if adopted: soil RTD + supply T/RH pair (S-5 falsifier)
   first — they price the reservoir longevity that now bounds the whole system; then the
   household submeter audit validating the §3 ledger against real draws.

FULL-FLOW TRACE COMPLETE — ALL FOUR STAGES SEALED (chain rows 118–121); no further stages
exist under this directive. Chain verified INTACT at rows=121.
