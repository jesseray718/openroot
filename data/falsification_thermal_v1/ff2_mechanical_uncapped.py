#!/usr/bin/env python3
"""FULL-FLOW ENERGY TRACE — STAGE 2 of 4: MECHANICAL, UNCAPPED (stop-and-report).

Inputs are FROZEN Stage-1 outputs (receipt FF1_THERMALUNCAPP_receipt.json, chain row 118):
  hot register Q = 79.22 kWh/d; storage-top tap T_h = 84.01 C (band-restoring n_ch15);
  cold register T_c = 16.55 C (tank-HX pinch state); window 5 h (mean 15.844 kW);
  NO household numbers appear anywhere in this stage (baseline enters at Stage 4).

Directive: Stirling/expander at FULL AVAILABILITY; honest Carnot bracket between STORAGE
temps and the COLD REGISTER (the cold tank is part of the machine — not against ambient);
Rule C-1 mandatory on every efficiency figure (complement-disposition line); flow/exergy
map with remainder-at-temperature and its destination.

Corpus-first conventions (SEEN, cited):
  A-harsh : "Stirling 5-8% of Carnot"            — CORRECTIONS_cascade_vs_pv_coverage.md:49
  B-gen   : "practical Stirling 7-11% of through-flux" — docs/Breathing_Cascade_Spec_v1.1.md:77
  Bridge  : row-112 Stirling-ELEC line 4.10 kWh/d + motor/drive/alternator/belt factors
           (unified_business_plan.md:132/:140) — reconciliation flag NEEDS-CITE, NOT asserted.
  Alt tap : v63 TARGET_TEMP=264 C (line 115, script-backed) for the RMH/steam alternative row.
CONFLICT FINDING: conventions A and B differ ~7x at these temperatures; BOTH are sealed
lineage -> this stage reports BOTH brackets and flags for operator reconciliation. No
silent harmonization.

Stdlib only. MODE=dry prints; MODE=live banks receipt (blake2b-256 canonical).
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "FF2_MECHUNCAPP_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- frozen Stage-1 boundary conditions (SCRIPT-BACKED via FF1 receipt, row 118) ----
Q_HOT_KWH_DAY = 79.22          # hot register (uncapped)
TH_TOP_C      = 84.01          # storage-top tap (n_ch15 band-restoring, FF1 N4 cross-check)
TC_REG_C      = 16.55          # cold register (tank-HX pinch state, FF1 N3)
TEARTH_C      = 14.55          # raw ground-floor variant (printed for contrast)
SUN_H         = 5.0
MEAN_QW       = Q_HOT_KWH_DAY / SUN_H     # 15.844 kW (banked q-form consistency)
COND_APPROACH_K = 5.0          # condenser approach above cold register (ASSUMPTION)
DT_APPROACH_ENGINE_K = 5.0     # hot-side finite-delta-T approach option (ASSUMPTION)
RMH_ALT_TAP_C = 264.0          # v63 TARGET_TEMP (script-backed, line 115) — alternative row only
K_TO_C = 273.15

def eta_carnot(th_c, tc_c):
    return 1.0 - (tc_c + K_TO_C) / (th_c + K_TO_C)

print("== (1) HONEST CARNOT BRACKET — storage temps vs COLD REGISTER (directive frame) ==")
eta_base = eta_carnot(TH_TOP_C, TC_REG_C)
eta_earth = eta_carnot(TH_TOP_C, TEARTH_C)
eta_amb_contrast = eta_carnot(TH_TOP_C, 25.0)     # legacy ambient-sink contrast, NOT adopted
eta_killthr = eta_carnot(TH_TOP_C, 19.65)         # cold-register drift to S-5 kill threshold
eta_pess = eta_carnot(TH_TOP_C, 23.85)            # pessimistic bracket drift
sens_th_pm1 = (eta_carnot(TH_TOP_C+1, TC_REG_C) - eta_carnot(TH_TOP_C-1, TC_REG_C)) / 2
print(f"  eta_C(Th={TH_TOP_C}C, Tc={TC_REG_C}C register)      = {eta_base:.5f}  <- ADOPTED (machine frame)")
print(f"  eta_C vs raw earth floor {TEARTH_C}C              = {eta_earth:.5f} (+{(eta_earth-eta_base)*100:.2f} pts)")
print(f"  CONTRAST eta_C vs ambient 25C sink            = {eta_amb_contrast:.5f} (legacy frame; REJECTED for")
print(f"    this stage: the cold tank IS part of the machine — using it RAISES available work")
print(f"    by {(eta_base-eta_amb_contrast)*100:.2f} pts vs the ambient contrast; sink choice is a resource decision)")
print(f"  sensitivity: d(eta_C)/dT_h ~= {sens_th_pm1*100:.3f} pts per +/-1 K storage-top stratum")
print(f"  drift to S-5 kill threshold 19.65C            = {eta_killthr:.5f} ({(eta_killthr-eta_base)*100:+.2f} pts)")
print(f"  drift to pessimistic 23.85C                   = {eta_pess:.5f} ({(eta_pess-eta_base)*100:+.2f} pts)")
W_carnot_ceiling = Q_HOT_KWH_DAY * eta_base
print(f"  Carnot-theoretic shaft ceiling at full availability: 79.22 x {eta_base:.5f} "
      f"= {W_carnot_ceiling:.2f} kWh/d shaft (UNREACHABLE label: finite-delta-T transfer required)")

print("\n== (2) CORPUS CONVENTION BRACKETS (conflict flagged, both reported) ==")
brA = {"name": "A-harsh: 5-8% OF CARNOT (CORRECTIONS_cascade_vs_pv_coverage.md:49 SEEN)",
        "abs_lo": 0.05*eta_base, "abs_hi": 0.08*eta_base}
brB = {"name": "B-gen: 7-11% OF THROUGH-FLUX (Breathing_Cascade_Spec_v1.1.md:77 SEEN)",
        "abs_lo": 0.07, "abs_hi": 0.11}
for br in (brA, brB):
    print(f"  {br['name']}: absolute shaft efficiency band "
          f"{br['abs_lo']*100:.2f}%-{br['abs_hi']*100:.2f}% of heat through")
print(f"  CONFLICT: A implies {brA['abs_lo']/brB['abs_lo']:.3f}x...{brA['abs_hi']/brB['abs_hi']:.3f}x B at these temps")
print(f"  Bridge flag (NEEDS-CITE, not asserted): row-112 Stirling-ELEC line 4.10 kWh/d vs")
print(f"  Bracket-B shaft {Q_HOT_KWH_DAY*brB['abs_lo']:.2f}-{Q_HOT_KWH_DAY*brB['abs_hi']:.2f} minus motor/drive/")
print(f"  alternator/belt factors (business-plan:132/:140) — plausible bridge, reconciliation owed.")

print("\n== (3) SHAFT-POWER SURFACE W(x, f) + CONSERVATION IDENTITY (Rule C-1 on every row) ==")
print(f"{'conv':4s} {'f_abs':>7s} {'x routed':>8s} {'W kWh/d':>8s} {'W kW(5h)':>8s} "
      f"{'hot rem':>8s} {'cold inc':>8s} {'sum-Q chk':>9s}")
rows = []
for conv_name, br, fs in (("A", brA, (brA["abs_lo"], (brA["abs_lo"]+brA["abs_hi"])/2.0, brA["abs_hi"])),
                          ("B", brB, (brB["abs_lo"], (brB["abs_lo"]+brB["abs_hi"])/2.0, brB["abs_hi"]))):
    for f in fs:
        for x in (0.25, 0.5, 0.75, 1.0):
            W = x * Q_HOT_KWH_DAY * f
            hot_rem = (1-x) * Q_HOT_KWH_DAY
            cold_inc = x * Q_HOT_KWH_DAY - W       # condenser rejection -> cold register
            ident = hot_rem + cold_inc + W - Q_HOT_KWH_DAY
            rows.append({"conv": conv_name, "f_abs": round(f,5), "x": x, "W_kwh_d": round(W,3),
                         "W_kw_window": round(W/SUN_H,3), "hot_remaining": round(hot_rem,3),
                         "cold_increment": round(cold_inc,3), "identity_residual": round(ident,9)})
            if x == 1.0 or conv_name == "B":
                print(f"{conv_name:4s} {f*100:6.2f}% {x:8.2f} {W:8.2f} {W/SUN_H:8.3f} "
                      f"{hot_rem:8.2f} {cold_inc:8.2f} {ident:+9.4f}")
print("  (table shows x=1.0 rows for both convs + all B rows; full surface in receipt)")
print(f"  IDENTITY: hot_rem + cold_inc + W = Q_hot EXACTLY at every (x,f) — closure residuals")
print(f"  max |r| = {max(abs(r['identity_residual']) for r in rows):.2e}. Routing heat through the engine")
print(f"  CONSERVES total products; it converts HEAT->SHAFT option value, never creates energy.")
print(f"  => 'full availability' answers HOW MUCH SHAFT, not a bigger total.")

print("\n== (4) FINITE-DT DERATING OPTION (assumption band, printed not buried) ==")
eta_derated = eta_carnot(TH_TOP_C - DT_APPROACH_ENGINE_K, TC_REG_C + COND_APPROACH_K)
print(f"  engine-side approaches: hot tap {TH_TOP_C}->{TH_TOP_C-DT_APPROACH_ENGINE_K}C, sink "
      f"{TC_REG_C}->{TC_REG_C+COND_APPROACH_K}C -> eta_C' = {eta_derated:.5f} "
      f"({(eta_derated-eta_base)*100:+.2f} pts); W ceiling -> {Q_HOT_KWH_DAY*eta_derated:.2f} kWh/d")

print("\n== (5) FLOW/EXERGY MAP — nodes, kW, remainder-at-temperature + destination (Rule C-1) ==")
# reporting point: x=1.0, convention midpoints (A-mid, B-mid)
map_rows = []
for tag, f_abs in (("A-mid(6.5%C)", 0.065*eta_base), ("B-mid(9% flux)", 0.09)):
    W = Q_HOT_KWH_DAY * f_abs
    Qin = MEAN_QW                                # kW through engine (window)
    Win = W / SUN_H
    Qrej = Qin - Win
    T_rej = TC_REG_C + COND_APPROACH_K
    X_in = Q_HOT_KWH_DAY * eta_base              # exergy carried by routed heat (kWh/d)
    X_w = W                                      # shaft = pure exergy
    X_rej_grade = (Q_HOT_KWH_DAY - W) * (1 - (TC_REG_C+K_TO_C)/(T_rej+K_TO_C))
    destr = X_in - X_w - X_rej_grade             # exergy destroyed inside engine CV (approx, T0=register)
    map_rows.append({"tag": tag, "f_abs": round(f_abs,5), "W_kwh_d": round(W,2),
                      "nodes_kW": {"M0_tap": round(Qin,3),
                                    "M1_inlet": round(Qin,3), "M2_shaft": round(Win,3),
                                    "M3_cond_rej": round(Qrej,3), "M4_bypass": 0.0},
                      "exergy_kwh_d": {"X_in": round(X_in,2), "X_shaft": round(X_w,2),
                                        "X_rej_lowgrade": round(X_rej_grade,2),
                                        "destruction_engine": round(destr,2)},
                      "restamp": True})
    print(f"\n  --- {tag}: f_abs={f_abs*100:.3f}% of heat-through ---")
    print(f"  M0 hot-tank tap      : {Qin:6.3f} kW at {TH_TOP_C}C (stratified top zone; RTD string audit)")
    print(f"  M1 engine inlet      : {Qin:6.3f} kW at ~{TH_TOP_C-DT_APPROACH_ENGINE_K:.1f}C effective "
          f"(manifold T probe + flowmeter vs x*{MEAN_QW:.2f} kW +/-15%)")
    print(f"  M2 SHAFT OUTPUT      : {Win:6.3f} kW ({W:.2f} kWh/d) — dynamometer/Prony-brake "
          f"calorimetry vs predicted +/-20% (bracket width absorbs convention spread)")
    print(f"  M3 condenser rejection: {Qrej:6.3f} kW at ~{T_rej:.1f}C -> DISPOSITION (Rule C-1): cold-tank")
    print(f"     copper-coil circuit (ingested r17 cold-tank-B concept SEEN; coupling = PROPOSAL pending")
    print(f"     hydraulic-separation design) — captured as LOW-GRADE cold, exergy grade "
          f"{X_rej_grade/max(Qrej*SUN_H,1e-9)*100:.1f}%")
    print(f"  M4 bypass remainder  : 0.000 kW at x=1.0 (if x<1: {(1-x)*Qin:.3f} kW straight to storage/hot draw)")
    print(f"  exergy balance: X_in {X_in:.2f} = shaft {X_w:.2f} + low-grade retained {X_rej_grade:.2f} "
          f"+ destroyed-in-engine {destr:.2f} kWh/d (T0 = cold register {TC_REG_C}C — machine frame)")

print("\n== (6) ALTERNATIVE-SOURCE ROW (not additive): hot tap at RMH/steam reach ==")
eta_hot = eta_carnot(RMH_ALT_TAP_C, TC_REG_C)
w_a_lo, w_a_hi = Q_HOT_KWH_DAY*0.05*eta_hot, Q_HOT_KWH_DAY*0.08*eta_hot
print(f"  eta_C({RMH_ALT_TAP_C:.0f}C v63 TARGET_TEMP, {TC_REG_C}C register) = {eta_hot:.5f} "
      f"({eta_hot/eta_base:.2f}x the 84C tap) -> Carnot ceiling {Q_HOT_KWH_DAY*eta_hot:.1f} kWh/d shaft")
print(f"  applying the A-harsh FRACTIONS (5%/8% of Carnot) at the hotter tap: "
      f"{w_a_lo:.2f}-{w_a_hi:.2f} kWh/d shaft (vs {Q_HOT_KWH_DAY*brA['abs_lo']:.2f}-"
      f"{Q_HOT_KWH_DAY*brA['abs_hi']:.2f} at the 84C solar tap)")
print(f"  SOURCE CHANGE (fuel 113.2 kWh/d Arm-2 row) — recorded for completeness; Stage 2 boundary")
print(f"  remains the SOLAR arm per directive. Not additive; never blended with Section (3) rows.")

verdict = (f"STAGE-2 UNCAPPED VERDICT: honest machine-frame Carnot bracket eta_C = {eta_base:.4f} "
           f"(Th {TH_TOP_C}C storage top vs Tc {TC_REG_C}C COLD REGISTER — integrating the tank RAISES "
           f"available work {(eta_base-eta_amb_contrast)*100:.2f} pts vs the legacy ambient contrast). "
           f"Full-availability shaft ceilings: Carnot-theoretic {W_carnot_ceiling:.2f} kWh/d (unreachable); "
           f"A-harsh convention (5-8% of Carnot) {Q_HOT_KWH_DAY*brA['abs_lo']:.2f}-{Q_HOT_KWH_DAY*brA['abs_hi']:.2f} kWh/d; "
           f"B-generator convention (7-11% of through-flux) {Q_HOT_KWH_DAY*brB['abs_lo']:.2f}-{Q_HOT_KWH_DAY*brB['abs_hi']:.2f} kWh/d. "
           f"Convention conflict ~7x FLAGGED for reconciliation (both SEEN lineage; row-112's 4.10 elec line "
           f"bridges plausibly to B-minus-drivetrain, NEEDS-CITE). Conservation identity hot_rem + cold_inc + W "
           f"= Q EXACTLY at every routing point (max residual {max(abs(r['identity_residual']) for r in rows):.1e}): "
           f"the engine converts heat to shaft OPTION VALUE without creating total — so 'full availability' "
           f"prices the shaft, and the x-choice is a policy mix deferred to Stage 4 with household numbers. "
           f"Rule C-1 honored: every efficiency row carries its complement disposition (condenser rejection "
           f"captured as low-grade cold into the tank coil circuit — PROPOSAL-labeled coupling).")
print("\nSTAGE-2 VERDICT:", verdict[:300], "...")

receipt = {"subtask": "FF Stage 2 — mechanical uncapped", "utc": datetime.now(timezone.utc).isoformat(),
           "mode": MODE,
           "stage1_frozen_inputs": {"Q_hot_kwh_d": Q_HOT_KWH_DAY, "Th_top_C": TH_TOP_C,
                                     "Tc_register_C": TC_REG_C, "T_earth_variant_C": TEARTH_C,
                                     "source": "FF1_THERMALUNCAPP_receipt.json (chain row 118)"},
           "carnot": {"eta_adopted": round(eta_base,5), "eta_earth_floor": round(eta_earth,5),
                       "eta_ambient_contrast_rejected": round(eta_amb_contrast,5),
                       "eta_killthr_drift": round(eta_killthr,5), "eta_pess_drift": round(eta_pess,5),
                       "d_eta_per_K_th": round(sens_th_pm1*100,4),
                       "W_carnot_ceiling_kwh_d": round(W_carnot_ceiling,2)},
           "conventions": {"A": {"locator": "CORRECTIONS_cascade_vs_pv_coverage.md:49 (SEEN)",
                                   "abs_band": [round(brA['abs_lo'],5), round(brA['abs_hi'],5)]},
                            "B": {"locator": "docs/Breathing_Cascade_Spec_v1.1.md:77 (SEEN)",
                                   "abs_band": [brB['abs_lo'], brB['abs_hi']]},
                             "conflict_flagged": True,
                             "bridge_needs_cite": "row-112 Stirling-elec 4.10 kWh/d vs B-shaft minus drivetrain"},
           "shaft_surface": rows,
           "derating_option": {"eta_derated": round(eta_derated,5),
                                "W_ceiling_derated_kwh_d": round(Q_HOT_KWH_DAY*eta_derated,2),
                                "approaches_assumed_K": [DT_APPROACH_ENGINE_K, COND_APPROACH_K]},
           "exergy_map": map_rows,
           "rmh_alternative_row": {"tap_C": RMH_ALT_TAP_C, "eta_C": round(eta_hot,5),
                                    "carnot_ceiling_kwh_d": round(Q_HOT_KWH_DAY*eta_hot,1),
                                    "status": "alternative source, not additive"},
           "conservation_identity_max_residual": max(abs(r["identity_residual"]) for r in rows),
           "falsifiers": {"M0": "stratified RTD string top-zone >= predicted-2K else eta_C overstated",
                           "M1": "manifold T probe + flowmeter vs x*15.844 kW +/-15%",
                           "M2": "dynamometer/Prony-brake calorimetry vs predicted W +/-20%",
                           "M3": "cold-loop flowmeter+dT vs predicted Q_rej +/-10%; reject T >= 21.5+-1.5C",
                           "M4": "duct T/RH traverse vs (1-x) share +/-10% (x<1 rows only)"},
           "verdict": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: stirling-convention-reconciliation (A vs B ~7x conflict; row-112 4.10 elec bridge NEEDS-CITE)",
                                  "GAP -> cheater pod: condenser-coupling-hydraulics (cold-tank coil coupling is PROPOSAL)",
                                  "GAP -> cheater pod: finite-dt-approaches-measured (5K/5K ASSUMPTION band)",
                                  "GAP -> cheater pod: drivetrain-losses-site-specific (motor/belt factors from business-plan prose only)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
