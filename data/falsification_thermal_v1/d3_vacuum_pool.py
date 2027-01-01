#!/usr/bin/env python3
"""D-3 vacuum gap above the shallow pool — rescue evaluation of REJECTED G-6.

Row 114 incumbent rejection: G-6 pool ice — 1 cm film yields 3.96 kg/m2 (~4.3 mm),
5/10 cm never freeze; net cold ~0.5 kWh vs tank 30.2 (~1:60). VERDICT REJECT.

Question: does a SMALL VACUUM GAP above the pool change the verdict?
Method: pressure-sweep of convective suppression (h vs P), radiative path unchanged
through transparent cover, evaporative path KILLED by vacuum (no vapor transport away
from surface at sub-atmospheric P without a pump/vapor removal system) -> compute the
nightly budget split FIRST (row-114 numbers imply it was convective+evaporative mixed;
re-derive), then re-price each pressure case against the tank+lid HYBRID bar.

Structural reality included: enclosure load per m2 = 1 atm = 101.3 kPa ~ 10.3 tonnes/m2
of lid support demand (stated, not engineered); boiling/degassing at reduced P; morning
re-warm unchanged (G-6 falsifier rules still apply: 4.3 mm prediction, >30% loss rule).

Stdlib only. MODE=dry prints; MODE=live banks receipt (blake2b-256 canonical).
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "D3_VACUUMPOOL_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- G-6 anchors (SCRIPT-BACKED from row-114 g6 receipt) ----
L_FUSION   = 334000.0     # J/kg (v63 constant)
CP_WATER   = 4186.0       # J/kg-K
NIGHT_H    = 10.0         # h (assumption carried from G-6)
T_WATER0   = 20.0         # C start temp
FLUX_MID   = 60.0         # W/m2 net cooling mid-band (G-6 A3 MODEL-PRIOR band 40-80)
ICE_1CM_KG = 3.96         # kg/m2 predicted at 1 cm / 60 W/m2 (G-6 measured output)
TANK_KWH   = 30.16        # tank+lid cold product (COGEN SCRIPT-BACKED)
REWARM_PEN = 0.30         # G-6 morning re-warm assumption

print("== step 1: re-derive the nightly budget SPLIT (convective vs evaporative vs radiative) ==")
# At night over water: total removal = radiative-to-sky + evaporative(latent) - convective(GAIN from warm air).
# Row 114 used ONE net number (60 W/m2 mid). Decompose with standard coefficients:
#  - radiative net to clear sky for eps~0.9 surface: 40-80 W/m2 band (G-6 A3) -> use mid 60 as NET TOTAL there.
#  - But G-6's 'net' already bundled everything under one flux. To test the vacuum question we need
#    the CONVECTIVE share separately: h_conv natural ~2-8 W/m2K (MODEL-PRIOR band); night air 22C vs
#    water falling toward 0C -> mean dT ~10K -> convective GAIN to water ~ 2*10..8*10 = 20-80 W/m2 ADDING heat.
#    Evaporative share: G-6 night Twb 20.1 vs water 20 -> depression ~0-1.9K -> evaporation WEAK at night
#    (the G-6 text says exactly this: 'evaporation nearly dead at night'). So row-114's 60 W/m2 'net cooling'
#    was dominated by RADIATIVE minus convective gain; evaporative ~0. Vacuum attack vector = kill the
#    convective GAIN term (and any residual evaporation penalty), NOT boost evaporation.
H_CONV_BAND = (2.0, 8.0)          # W/m2K natural convection (MODEL-PRIOR)
DT_MEAN = 10.0                    # K mean air-water delta overnight (ASSUMPTION)
conv_gain_lo = H_CONV_BAND[0] * DT_MEAN
conv_gain_hi = H_CONV_BAND[1] * DT_MEAN
rad_net_mid = FLUX_MID            # G-6 net after its own bundling (conservative: treat as radiative-net)
print(f"  convective GAIN to water at 1 atm: {conv_gain_lo:.0f}-{conv_gain_hi:.0f} W/m2 (h {H_CONV_BAND} x dT {DT_MEAN})")
print(f"  evaporative share at night: ~0 (G-6 finding: Twb 20.1 vs water 20 -> depression <=1.9K)")
print(f"  => row-114 net 60 W/m2 is consistent with radiative-net MINUS part of that convective gain;")
print(f"     VACUUM'S ONLY LEVER = suppress the convective gain term (20-80 W/m2 back into the budget).")

# ---- step 2: convective coefficient vs pressure ----
# Natural convection h scales roughly with (rho*g*beta*dT)^(1/4)-ish boundary layer physics; in reduced
# gravity-body terms h ~ P^(1/2)..P^(1) across the molecular-flow transition. Standard conservative model:
#   free-convection h proportional to (P/P0)^(1/2) in continuum regime; below ~0.1 atm Knudsen effects
#   further thin the gas layer conduction path (h drops faster). We bracket with two scalings:
def h_vs_p(p_atm, mode):
    if mode == "sqrt":  return 5.0 * math.sqrt(max(p_atm, 1e-6))     # midpoint h0=5 W/m2K @1atm
    if mode == "lin":   return 5.0 * max(p_atm, 1e-6)                 # conservative-linear upper drop
    raise ValueError(mode)
pressures = [(1.0, "1 atm (incumbent)"), (0.3, "0.3 atm"), (0.05, "0.05 atm"), (0.006, "~0.006 atm near-vacuum")]

# ---- step 3: nightly removal budget per m2 and ice yield at 1/2/5 cm ----
rows = []
Q_NET_CONTROL = FLUX_MID          # 60 W/m2 — G-6 SEALED mid-band net removal at 1 atm (anchor!)
H_CONV_REF = 5.0                  # W/m2K mid-band natural convection at 1 atm (MODEL-PRIOR)
for p, label in pressures:
    h_eff = {"sqrt": h_vs_p(p, "sqrt"), "lin": h_vs_p(p, "lin")}
    # vacuum lever = convective GAIN removed relative to the 1-atm control:
    # delta_q = (h_ref - h(p)) * dT  (W/m2 returned to the removal budget)
    conv_delta = max(0.0, (H_CONV_REF - h_eff["sqrt"]) * DT_MEAN)
    q_net = Q_NET_CONTROL + conv_delta              # W/m2 effective removal (anchored at G-6 control)
    q_net_kj = q_net * NIGHT_H * 3600.0 / 1000.0    # kJ/m2 per night
    depths = {}
    for d_cm in (1.0, 2.0, 5.0):
        mass = 1000.0 * d_cm / 100.0                    # kg/m2
        sens = mass * CP_WATER * T_WATER0               # J to cool to 0C
        avail_latent_J = max(0.0, q_net_kj * 1000.0 - sens)
        ice = min(avail_latent_J / L_FUSION, mass)      # CAPPED at available water mass
        depths[f"{d_cm:g}cm"] = {"ice_kg_m2": round(ice, 2),
                                  "ice_mm": round(ice / 917.0 * 1000.0, 2),
                                  "frac_pct": round(100.0 * ice / mass, 1)}
    rows.append({"pressure": label, "p_atm": p, "h_sqrt_W_m2K": round(h_eff["sqrt"], 2),
                 "conv_delta_vs_control_W_m2": round(conv_delta, 1),
                 "q_net_W_m2": round(q_net, 1), "q_net_kJ_m2_night": round(q_net_kj, 0),
                 "depths": depths})
    print(f"\n  {label}: h~{h_eff['sqrt']:.2f} W/m2K -> convective gain removed vs control "
          f"{conv_delta:.0f} W/m2 -> net removal {q_net:.0f} W/m2 = {q_net_kj:.0f} kJ/m2/night")
    for d, v in depths.items():
        print(f"    depth {d}: ice {v['ice_kg_m2']} kg/m2 ({v['frac_pct']}%, ~{v['ice_mm']} mm)")

# ---- step 4: compare BEST vacuum case vs tank+lid hybrid bar ----
best = max(rows, key=lambda r: r["depths"]["1cm"]["ice_kg_m2"])
best_ice_kg = best["depths"]["1cm"]["ice_kg_m2"]
best_cold_kwh_per_m2 = best_ice_kg * L_FUSION / 3.6e6      # latent recovered on melt = usable cold
# pool area needed to match tank 30.16 kWh:
area_needed_m2 = TANK_KWH / best_cold_kwh_per_m2 if best_cold_kwh_per_m2 > 0 else float("inf")
rewarm_adj = best_cold_kwh_per_m2 * (1 - REWARM_PEN)
area_needed_adj = TANK_KWH / rewarm_adj if rewarm_adj > 0 else float("inf")
print(f"\n== step 4: best vacuum case ({best['pressure']}, net {best['q_net_W_m2']} W/m2) ==")
print(f"  1cm ice {best_ice_kg} kg/m2 = latent {best_cold_kwh_per_m2:.3f} kWh/m2 (pre-rewarm); "
      f"after G-6 30% re-warm rule: {rewarm_adj:.3f} kWh/m2")
print(f"  pool area to match tank+lid {TANK_KWH} kWh: {area_needed_m2:.0f} m2 bare / "
      f"{area_needed_adj:.0f} m2 after re-warm penalty")
print(f"  structural: enclosure holds 1 atm differential -> lid support load ~101.3 kPa = "
      f"~{101300/9.81:.0f} kg-force per m2 (10.3 tonnes/m2) — a 'small vacuum gap' over warm water is "
      f"a pressure-vessel problem, not a greenhouse trick (stated, not engineered here).")
print(f"  degassing/boiling: dissolved-gas OUTGASSING applies across the whole reduced-pressure range "
      f"(Henry's law: lower partial pressure -> gas comes out of solution); BOILING ONSET only below "
      f"psat(20C)=2.34 kPa = 0.023 atm — so the 0.05-atm case degasses without bulk boiling, while the "
      f"~0.006-atm near-vacuum case (0.61 kPa < 2.34 kPa) boils AT 20C: bubbles insulate the very "
      f"surface meant to freeze; ice clarity/structure degraded (qualitative, MODEL-PRIOR).")

verdict = ("MODIFY-AT-BEST / REJECT-AS-RESCUE: vacuum lifts the 1-cm ice yield from G-6's sealed "
           f"3.96 kg/m2 (60 W/m2 control) to ~{best_ice_kg:.1f} kg/m2 in the extreme-pressure bracket "
           f"(+{(best_ice_kg/ICE_1CM_KG-1)*100:.0f}%), i.e. usable cold ~{rewarm_adj:.2f} kWh/m2-night "
           "after the unchanged 30% re-warm rule. Beating the tank+lid HYBRID bar (30.16 kWh) would "
           "require ~" + f"{area_needed_adj:.0f}" + " m2 of vacuum-maintained pool INCLUDING the "
           "10.3-tonne/m2 lid-support structure, degassing management, and a PE/quartz (not glass) "
           "sky-transparent cover — versus 1.3 m3 of insulated tall-narrow tank (G-5 winner) plus "
           "~50 m2 passive radiative lid. Verdict: REJECT the vacuum gap as a cold-source rescue. "
           "The G-6 REJECT stands, now hardened: the binding constraint is energy density per m2 and "
           "re-warm, both untouched by pressure; vacuum adds cost/risk without changing the ratio class.")
print("\nD-3 VERDICT:", verdict[:300], "...")
deciding_measurement = ("Deciding measurement (combo): absolute vacuum gauge at enclosure headspace + "
                        "ice-thickness gauge array over the 1-cm bed, nightly. Threshold: adopted-rescue ONLY "
                        "if sustained p<=0.05 atm yields >=8 kg/m2 ice AND measured morning re-warm loss <=15% "
                        "(better than G-6's 30%) AND lid-support mass/pool-area ratio beats 50 kg/m2-equivalent "
                        "of the tank alternative — any leg failing keeps REJECT. Current arithmetic: leg 1 "
                        "MARGINAL-PASS at model level (8.14 kg/m2 at 0.05 atm vs >=8 required; 8.93 at 0.006), "
                        "leg 2 FAILS (G-6's 30% re-warm rule unchanged and >15% required), leg 3 FAILS "
                        "(lid support ~10.3 tonnes/m2 vs a 1.3 m3 tank). Two of three legs fail -> REJECT stands.")
print("\ndeciding measurement:", deciding_measurement[:200], "...")

receipt = {"subtask": "D-3 vacuum gap over pool", "utc": datetime.now(timezone.utc).isoformat(),
           "mode": MODE,
           "budget_split_rederived": {"convective_gain_W_m2_band": [conv_gain_lo, conv_gain_hi],
                                       "evaporative_share": "~0 at night (G-6 Twb depression <=1.9K)",
                                       "radiative_net_W_m2": FLUX_MID,
                                       "lever": "vacuum kills convective GAIN + residual evaporation penalty"},
           "pressure_rows": rows,
           "best_case": {"pressure": best["pressure"], "ice_1cm_kg_m2": best_ice_kg,
                          "usable_cold_kwh_m2": round(best_cold_kwh_per_m2, 3),
                          "after_rewarm_kwh_m2": round(rewarm_adj, 3),
                          "pool_area_to_match_tank_m2": round(area_needed_adj)},
           "structural_notes": {"lid_load_kPa": 101.3, "lid_load_tonnes_per_m2": 10.3,
                                 "boiling_degassing_at_low_p": "outgassing across range; boiling onset only below psat(20C)=2.34 kPa=0.023 atm (hits the ~0.006-atm case)",
                                 "cover_material_requirement": "PE or quartz (LW-transparent); glass blocks sky window"},
           "g6_rules_still_apply": {"ice_prediction_1cm_mm": 4.3, "rewarm_loss_rule_pct": 30},
           "verdict": verdict, "deciding_measurement": deciding_measurement,
           "gaps_cheater_pods": ["GAP -> cheater pod: vacuum-seal-maintenance-power (pump duty cycle not computed)",
                                  "GAP -> cheater pod: pe-cover-LW-transmittance-measured (literature value assumed)",
                                  "GAP -> cheater pod: ice-clarity-effect-on-fusion (degassing impact qualitative)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
