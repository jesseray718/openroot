#!/usr/bin/env python3
"""S-5 earth-coupling: the labyrinth is UNDERGROUND (operator spec supersedes the
air-only frame). Its heat source is SOIL, not airstream enthalpy.

Computed, not asserted:
  (1) NEW SUPPLY FLOOR: T_supply bounded by ground temp (site basis ~13-16 C @1m SE
      Missouri — corpus citations below; exact value OPERATOR-SPEC + GAP pending RTD).
      Recompute serial path: how much colder than 25.56 (row-112) / 23.17 (D-1) can the
      tank-HX tap run? Cold product per the SAME 0.636 kg/s stream.
  (2) EARTH AS LATENT PAYER: ground heat flux to sustain design-rate evaporation
      (latent demand kW) + conduction geometry (wetted wall area, soil diffusivity,
      moisture content). Wet vs dry soil conductivity quantified ('kept wet' is what
      makes soil conductive; dry soil is an insulator).
  (3) MASSIVE-AREA REVISITED under the new floor: cold product vs wetted area
      (50/150/300/600 m2), diminishing-returns point. KEY CONTRAST with S-2: with soil
      paying latent, area DOES scale cold capture toward a LOWER bound (ground floor),
      because the bound itself moved — S-2's air-frame verdict stands in its frame.
  (4) RESERVOIR CHECK: annual summer extraction vs winter withdrawal (state what
      withdraws heat), multi-year soil drift for one home-scale acre, saturation
      timing, mitigations (field enlargement / shade / winter venting — honest sign
      analysis of each).
  (5) UPDATED KILL THRESHOLD replacing 26.27 C for the earth-coupled regime + the
      falsifier sensor spec (undisturbed-soil RTD at channel depth + supply T/RH pair).

Stdlib only. MODE=dry prints; MODE=live banks receipt (blake2b-256 canonical).
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "S5_EARTHCoupling_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

M_DOT, SUN_H = 0.636, 5.0
CP_AIR = 1.005          # kJ/kg-K
M_AIR_DAY = M_DOT * SUN_H * 3600.0     # 11,448 kg/day
EPS_HI = 0.90
T_IN, RH_AMB = 35.0, 40.0
# ---- (1) supply floor ----
T_G_ROUND_LO, T_G_ROUND_HI = 13.0, 16.0      # OPERATOR-SPEC site basis (SE Missouri @1m)
T_G_MID = 14.5                                # working midpoint (same as S-1 carry)
# corpus basis for ground coupling (SEEN, cited in receipt):
#   fts_index.db rowid:118  "Air exits at near-ground temperature (35F achievable)..."
#   openroot_content_graph.sqlite rowid:10 (THESIS.md) "Ground temperature at 2m depth
#     varies only +-2-3C seasonally"
# NOTE: 35F=1.7C implies DEEP ground, not 1m — recorded as corpus tension, exact 1m value
# stays OPERATOR-SPEC until RTD (GAP registered).
print("== (1) NEW SUPPLY FLOOR (ground-coupled) ==")
floor_rows = []
for Tg in (T_G_ROUND_LO, T_G_MID, T_G_ROUND_HI):
    Ts = Tg + (1-EPS_HI)*(T_IN - Tg)               # effectiveness approach to ground floor
    qc_sens = M_DOT*CP_AIR*(T_IN - Ts)*SUN_H        # kWh/d sensible cold (row-112 convention)
    qsite = qc_sens/3.5                              # site-equiv @COP3.5
    floor_rows.append({"T_ground_C": Tg, "T_supply_C": round(Ts,2),
                        "cold_kwh_day_sensible": round(qc_sens,1), "site_equiv_kwh_day": round(qsite,2),
                        "vs_row112_25p56_K": round(25.56-Ts,2), "vs_D1_23p17_K": round(23.17-Ts,2)})
    print(f"  T_ground {Tg:4.1f}C -> T_supply {Ts:5.2f}C (eps {EPS_HI}) | cold {qc_sens:5.1f} kWh/d "
          f"(site-eq {qsite:5.2f}) | {25.56-Ts:+.2f}K colder than row-112 25.56C, {23.17-Ts:+.2f}K vs D-1 23.17C")
# perfect-area limit: eps->1 => T_out -> T_ground
print(f"  AREA LIMIT (eps->1): T_supply -> T_ground; at {T_G_MID}C floor the absolute cold "
      f"ceiling = {M_DOT*CP_AIR*(T_IN-T_G_MID)*SUN_H:.1f} kWh/d sensible (vs S-2 air-frame bound 44.8)")

print("\n== (2) EARTH AS LATENT PAYER ==")
EVAP_DESIGN = 43.9                                   # kg/d design-rate evap (sealed lineage)
latent_avg_kw = EVAP_DESIGN*2440.0/86400.0           # 24h-average
latent_window_kw = EVAP_DESIGN*2440.0/(SUN_H*3600.0) # in-window average
print(f"  latent demand at design rate {EVAP_DESIGN} kg/d: {latent_avg_kw:.2f} kW 24h-avg, "
      f"{latent_window_kw:.2f} kW in-window (5h)")
# conduction geometry: flux = U_eff * A_wetted * dT_soil_to_surface
K_WET, K_DRY = 2.0, 0.4        # W/m-K moist vs dry sand band midpoints (MODEL-PRIOR literature)
U_REF = 4.532                  # W/m2K effective, G-4 direct-burial winner (row 114, script-backed)
dT_avail = 4.0                 # K soil-far-field to wet-surface during draw (ASSUMPTION band 3-6)
A_req_window = latent_window_kw*1000.0/(U_REF*dT_avail)
print(f"  conduction: wet k~{K_WET} vs dry k~{K_DRY} W/m-K ({K_WET/K_DRY:.0f}x) — 'kept wet' IS the")
print(f"  conductivity mechanism; dry soil turns the field into an insulator and the latent")
print(f"  payer collapses to radiation-only (~10x worse flux).")
print(f"  wetted-wall area to pay in-window latent at U={U_REF} (G-4 winner), dT={dT_avail}K: "
      f"A >= {A_req_window:.0f} m2 (24h-avg basis: {latent_avg_kw*1000/(U_REF*dT_avail):.0f} m2)")

print("\n== (3) MASSIVE-AREA REVISITED (ground pays -> bound MOVES) ==")
A_CHAR = 100.0                # same characteristic-area ASSUMPTION as S-2 (consistency, GAP)
BOUND_T = T_G_MID             # new bound = ground floor (soil pays latent)
area_rows = []
for A in (50.0, 150.0, 300.0, 600.0):
    eps_A = 1.0 - math.exp(-A/A_CHAR)
    T_out = T_IN - eps_A*(T_IN - BOUND_T)
    cold = M_DOT*CP_AIR*(T_IN - T_out)*SUN_H
    pct = cold/(M_DOT*CP_AIR*(T_IN-BOUND_T)*SUN_H)*100
    area_rows.append({"wetted_area_m2": A, "effectiveness": round(eps_A,3),
                       "T_out_C": round(T_out,2), "cold_kwh_day": round(cold,1),
                       "pct_of_ground_bound": round(pct,1)})
    print(f"  A={A:5.0f} m2: eps={eps_A:.3f} -> T_out {T_out:5.2f}C, cold {cold:5.1f} kWh/d "
          f"({pct:4.1f}% of ground-floor bound)")
print("  DIMINISHING RETURNS: past ~300 m2 (3x A_CHAR) each doubling buys <5%; bound is the")
print("  GROUND STATE now — unlike S-2's air frame, area CAN buy real cold here, but only up")
print("  to T_ground, and only if the soil reservoir keeps paying (see 4).")

print("\n== (4) RESERVOIR CHECK (seasonal battery honesty) ==")
COOL_DAYS = 150                                   # cooling-season extraction days (ASSUMPTION)
# S-1 ground pull 51.77 kWh-eq/d -> MJ/d -> GJ over the cooling season (unit-checked):
E_summer_mj_day = 51.77 * 3.6                      # MJ/day
E_summer_gj = E_summer_mj_day * COOL_DAYS / 1000.0 # GJ extracted per summer
FIELD_M2 = 4047.0                                 # one home-scale acre (task basis)
ACTIVE_DEPTH_M = 2.0
RHOC_SOIL = 2.5e6                                  # J/m3-K moist soil volumetric heat capacity (MODEL-PRIOR band 2.0-3.0)
mass_cp_gj_k = FIELD_M2*ACTIVE_DEPTH_M*RHOC_SOIL/1e9
drift_per_summer_K = E_summer_gj/mass_cp_gj_k      # COOLING drift if unrecharged
recovery_band = (0.5, 0.8)                         # diffuse+lateral+precip recharge fraction (ASSUMPTION)
net_drift_lo = drift_per_summer_K*(1-recovery_band[1])   # best-case residual cooling
net_drift_hi = drift_per_summer_K*(1-recovery_band[0])   # worst-case residual cooling
print(f"  summer extraction ~{E_summer_gj:.1f} GJ ({COOL_DAYS} d x S-1 ground pull 51.77 kWh/d "
      f"= {E_summer_mj_day:.0f} MJ/d);")
print(f"  winter withdrawal: NOTHING in this design extracts heat from the field in winter")
print(f"  (heating arm is solar/RMH-to-storage; labyrinth idles or vents) — stated plainly.")
print(f"  field thermal mass (acre x {ACTIVE_DEPTH_M}m x rhoC {RHOC_SOIL/1e6:.1f} MJ/m3K) = {mass_cp_gj_k:.1f} GJ/K")
print(f"  raw drift if unrecharged: {drift_per_summer_K:.2f} K COOLING per summer (extraction-dominant);")
print(f"  with {recovery_band[0]:.0%}-{recovery_band[1]:.0%} recharge: net {net_drift_lo:.2f}-{net_drift_hi:.2f} K/yr")
sat_years = (T_G_MID-10.0)/max(net_drift_hi,1e-9)
print(f"  saturation horizon (field reaching ~10C, design margin eroded): ~{sat_years:.0f} yr at upper-drift;")
print(f"  MITIGATIONS with honest signs: field enlargement (drift rate ~ 1/footprint — doubling")
print(f"  area halves drift); shade/reduced summer load (cuts extraction directly); WINTER VENTING")
print(f"  WITH COLD AIR *ADDS* cooling — it does NOT reset a cooling drift; the true reset is")
print(f"  periodic HEAT REJECTION (RMH/storage-top surplus dumped into the field off-season) or")
print(f"  accepting the cooling trend while it stays inside the 13-16C band. Recorded, not argued.")

print("\n== (5) UPDATED KILL THRESHOLD + falsifier ==")
margin_rule = 3.10       # CV-2 decomposition: threshold = design supply + 3.10 K margin (sealed lineage)
Ts_design = floor_rows[1]["T_supply_C"]
kill_new = Ts_design + margin_rule
Ts_pess = T_G_ROUND_HI + (1-0.75)*(T_IN - T_G_ROUND_HI)
kill_pess = Ts_pess + margin_rule
print(f"  earth-coupled design supply {Ts_design}C + {margin_rule}K margin (CV-2 rule) -> "
      f"NEW T_supply KILL THRESHOLD {kill_new:.2f}C (replaces 26.27C prospectively; sealed rows untouched)")
print(f"  pessimistic bracket (T_ground {T_G_ROUND_HI}C, eps 0.75): supply {Ts_pess:.2f}C -> threshold {kill_pess:.2f}C")
falsifier = ("Sensor spec: ONE RTD in UNDISTURBED soil at channel depth (1.0m, >=1m lateral offset) "
             f"logged against the existing labyrinth-supply T/RH pair. Kill regime if: supply T "
             f"sustains >{kill_new:.2f}C under design irradiance, OR soil RTD leaves the "
             f"[{T_G_ROUND_LO},{T_G_ROUND_HI}]C band sustained >2 weeks (reservoir degraded/drift "
             f"outside design basis), OR measured evap >1.3x the {EVAP_DESIGN} kg/d design rate "
             f"while soil RTD falls faster than {abs(net_drift_hi):.2f}K/yr equivalent (over-extraction).")
print(" ", falsifier[:220], "...")

verdict = (f"EARTH-COUPLING VERDICT: the operator's underground frame CHANGES THE BOUND ITSELF — "
           f"T_supply floor moves from ambient-wet-bulb physics (25.56C row-112 / 23.17C D-1) to "
           f"ground temperature: {Ts_design}C at eps .90 on a {T_G_MID}C floor (band {floor_rows[0]['T_supply_C']}-"
           f"{floor_rows[-1]['T_supply_C']}C across 13-16C site basis). Cold product per the same stream: "
           f"{floor_rows[1]['cold_kwh_day_sensible']} kWh/d sensible at midpoint (+{floor_rows[1]['vs_row112_25p56_K']}K "
           f"colder than row-112 tap). Area NOW buys cold toward T_ground (600m2 -> "
           f"{area_rows[3]['pct_of_ground_bound']}% of bound) BECAUSE the soil pays latent — no "
           f"contradiction with S-2: S-2 tested the air-enthalpy frame where the bound was fixed; "
           f"S-5 moves the bound by changing who pays. Costs: latent demand {latent_window_kw:.1f} kW "
           f"in-window requires >=~{A_req_window:.0f} m2 wetted wall at G-4 U with {dT_avail}K driving "
           f"dT; reservoir drifts {net_drift_lo:.2f}-{net_drift_hi:.2f}K/yr COOLING (extraction-dominant; "
           f"nothing withdraws heat in winter), saturation ~{sat_years:.0f} yr to 10C on an acre — "
           f"mitigations priced honestly (winter cold-venting ADDS cooling, it does not reset). "
           f"New kill threshold {kill_new:.2f}C replaces 26.27C prospectively.")
print("\nS-5:", verdict[:300], "...")

receipt = {"subtask": "S-5 earth coupling", "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "corpus_basis": {"near_ground_exit_claim": "fts_index.db rowid:118 (35F achievable — DEEP-ground tension noted)",
                             "stability_claim": "openroot_content_graph.sqlite rowid:10 THESIS.md (2m depth +-2-3C seasonal)",
                             "site_value_status": "13-16C @1m = OPERATOR-SPEC; exact value GAP pending RTD"},
           "floor_rows": floor_rows, "latent_payer": {"evap_design_kg_d": EVAP_DESIGN,
           "latent_avg_kw": round(latent_avg_kw,2), "latent_window_kw": round(latent_window_kw,2),
           "k_wet_model_prior": K_WET, "k_dry_model_prior": K_DRY, "wet_dry_ratio": round(K_WET/K_DRY,1),
           "u_ref_G4_script_backed": U_REF, "dT_assumption_K": dT_avail,
           "wetted_area_required_m2_window": round(A_req_window)},
           "area_rows": area_rows, "bound_T_C": BOUND_T, "a_char_assumption_m2": A_CHAR,
           "reservoir": {"cool_days_assumption": COOL_DAYS, "summer_extraction_gj": round(E_summer_gj,1),
                          "winter_withdrawal": "none in current design (stated)",
                          "field_mass_gj_per_k": round(mass_cp_gj_k,1),
                          "raw_drift_k_per_summer": round(drift_per_summer_K,2),
                          "recovery_band_assumption": recovery_band,
                          "net_drift_k_yr": [round(net_drift_lo,2), round(net_drift_hi,2)],
                          "saturation_horizon_yr_to_10C": round(sat_years)},
           "kill_threshold_new_C": round(kill_new,2), "kill_pessimistic_C": round(kill_pess,2),
           "margin_rule_K_sealed_lineage": margin_rule, "falsifier": falsifier, "verdict": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: soil-rtd-site-1m (13-16C OPERATOR-SPEC until instrumented)",
                                  "GAP -> cheater pod: soil-volumetric-heat-capacity-measured (2.5 MJ/m3K MODEL-PRIOR)",
                                  "GAP -> cheater pod: recharge-fraction-measured (50-80% ASSUMPTION)",
                                  "GAP -> cheater pod: cooling-season-length-site (150 d ASSUMPTION)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
