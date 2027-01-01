#!/usr/bin/env python3
"""COGEN_ACCOUNTING_v1 build script — simultaneous co-production accounting.

Operator design intent (SPEC, 2026-12-31): heat and cold produced SIMULTANEOUSLY
from one stack-effect system; controlled differential (damper, fraction f)
separates streams. Accounting is stream/exergy-based (cogenerator pattern):
heat-to-storage and cold-from-labyrinth are TWO PRODUCTS OF SEPARATE PARALLEL
AIR LOOPS driven by one stack; evaporative inputs counted on the INPUT side.

Stdlib only. MODE=dry default (print); MODE=live banks JSON receipt.
py_compile-gated before execution. No bare percentages: every ratio printed
as num/den = pct. Basis tags in comments.
"""
import json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
OUT_DIR = "/home/jesse/openroot/data/falsification_thermal_v1"
def pct(num, den): return f"{num:.2f}/{den:.2f} = {100.0*num/den:.1f}%"

# ============ SCRIPT-BACKED INPUTS (thermal_frontier_v2_water.json top1,
# sha fd796fd1...5707a; generator reconstructed+reconciled 10/10) ============
Q_WATER_W   = 15844.0        # W to water at top1
M_DOT       = 0.636          # kg/s collector-loop airflow (banked flow_kgs)
SUN_H       = 5.0            # equiv sun-hours (capacity-basis ASSUMPTION per v1 note)
T_COL_OUT_C = 83.0526        # collector air exit (banked temp_C 83.1)
T_HX_IN_C   = 20.0           # v63 compute_flow inlet convention (script)
CP_AIR      = 1.005          # kJ/kg-K (standard)

# DERIVED: post-HX exhaust air temperature (energy balance on collector loop)
Q_COL_DAY   = Q_WATER_W * SUN_H / 1000.0                 # kWh/day to water = 79.22
T_HX_OUT_C  = T_COL_OUT_C - (Q_WATER_W/1000.0)/(M_DOT*CP_AIR)   # 83.05 - 24.79 = 58.26

# ============ DESIGN DAY + PSYCHROMETRICS (ASSUMPTION: Missouri summer) ======
T_AMB, RH = 35.0, 40.0       # ASSUMPTION (GAP: no fetched climate cell this pass)
P_ATM = 101.325
def stull_wb(T, rh):          # Stull 2011, RADIANS form (verified: 35C/40% -> 24.52C)
    return (T*math.atan(0.151977*math.sqrt(rh+8.313659)) + math.atan(T+rh)
            - math.atan(rh-1.676331) + 0.00391838*rh**1.5*math.atan(0.023101*rh)
            - 4.686035)
def psat(T): return 0.61094*math.exp(17.625*T/(T+243.04))   # Magnus (model-prior)
def w_ratio(T, rh_frac): pv = rh_frac*psat(T); return 0.62198*pv/(P_ATM-pv)

TW        = stull_wb(T_AMB, RH)                 # 24.52 C wet-bulb (derived)
W_IN      = w_ratio(T_AMB, RH/100.0)            # 0.01412 kg/kg intake
EPS_LABY  = 0.90                                # ASSUMPTION (GAP: cheater pod registered)
T_SUP     = TW + (1-EPS_LABY)*(T_AMB - TW)      # labyrinth supply temp = 25.57 C

# outlet humidity from ADIABATIC ENTHALPY BALANCE (not an RH guess):
h_in  = 1.006*T_AMB + W_IN*(2501 + 1.86*T_AMB)          # kJ/kg moist air
W_OUT = (h_in - 1.006*T_SUP) / (2501 + 1.86*T_SUP)      # enthalpy-constant outlet
# adiabatic closure check: sensible removed vs latent added
Q_SENS_KW = M_DOT*CP_AIR*(T_AMB - T_SUP)                # kW sensible removed from supply air
Q_LAT_KW  = M_DOT*(W_OUT-W_IN)*2440.0                   # kW latent (evaporative input)
CLOSED_PCT = Q_LAT_KW/Q_SENS_KW                         # should approach ~1.0

COLL_SEC = SUN_H*3600.0
M_AIR_DAY = M_DOT*COLL_SEC                              # kg labyrinth air per day

# ============ LABYRINTH LEDGER (input side counted, per operator rule) ======
Q_COLD_DAY  = Q_SENS_KW*SUN_H                           # kWh/day cold product (ventilation cooling)
M_EVAP_DAY  = M_DOT*(W_OUT-W_IN)*COLL_SEC               # kg water evaporated/day (INPUT)
Q_LAT_DAY   = M_EVAP_DAY*2440.0/3600.0                  # kWh/day latent input (should ~ Q_COLD)
T_GROUND    = 13.0                                      # buried mass temp (ASSUMPTION, GAP)
# ground sink: residual after adiabatic closure (small); reported, not double-used

# ============ EIA RECS 2020 BASELINE (CITED — replaces uncited 116.8) =======
# Source pages (fetched via search-rendered EIA PDFs 2026-12-31; eia.gov 403'd urllib):
#  - CE2.1: avg 76.8 MMBtu/household/yr site energy; electricity 10,566 kWh/yr
#    (eia.gov/consumption/residential/data/2020/c&e/pdf + press535.php 2023-06-15)
#  - CE3.1ST end-use totals (trillion Btu, 123.53M homes): heat 4025.6 (42%),
#    water 1736.9 (18%), AC 866.1 (9%), refrigerators 351.8 (4%), other 2500.9 (26%)
MMBTU_KWH = 293.071; HOMES = 123.53
EU = {"space_heating":4025.6,"water_heating":1736.9,"ac":866.1,"refrigerators":351.8,"other":2500.9}
# v trillion Btu -> MMBtu/home/yr = v*1e6/HOMES ; -> kWh/day = /1e6*MMBTU_KWH/365
BASE = {k: round((v*1e6/HOMES)/1e6*MMBTU_KWH/365.0, 2) for k,v in EU.items()}
BASE_TOTAL = round(sum(BASE.values()),2)                                    # ~61.6
EIA_TOTAL_MMBTU_CHECK = round(sum(EU.values())/HOMES, 1)                    # must equal 76.8
ELEC_DAY = round(10566.0/365.0, 2)                                          # 28.95
LEGACY_1168 = 116.8                                                         # §14 uncited — SUPERSEDED
COP_AC = 3.5                                                                # model-prior (§14 parity)
AC_THERM = round(BASE["ac"]*COP_AC, 2)                                      # AC thermal demand
HEAT_DEMAND = round(BASE["space_heating"]+BASE["water_heating"],2)
UNMATCHED_ELEC = round(BASE["refrigerators"]+BASE["other"],2)

# ============ PRODUCTS (Arm 1 base; Stirling optional inline) ===============
STIR_SHAFT, STIR_ELEC = 4.9, 4.1        # §14.2 corrected chain (model-prior)
STIR_REJECT = 70.0                      # §14.2: ~88% of collected -> low-grade reject re-enters storage
MECH_LEGACY = 8.0                       # §14 legacy mechanical line (no EIA residential analog)

heat_prod   = Q_COL_DAY                 # 79.22 to storage (Stirling OFF) or 70.0 reject (ON) — demand-capped either way
heat_capped = min(heat_prod, HEAT_DEMAND)
cool_site   = Q_COLD_DAY/COP_AC         # ventilation cooling expressed as AC site-electric equivalent
cool_capped = min(cool_site, BASE["ac"])
cov_no_stir = (heat_capped + cool_capped)
cov_stir    = heat_capped + cool_capped + min(STIR_ELEC, UNMATCHED_ELEC)

# ============ DAMPER SWEEP (controlled differential, operator item 3) =======
# f = fraction of cross-conductance allowed hot->cold. Mixed supply temp:
#   T_c(f) = T_SUP + f*(T_HX_OUT - T_SUP)
# Cross-heat Q_x(f) leaves the HOT ledger and warms the supply (double loss):
#   Q_x(f) = M_DOT*CP_AIR*f*(T_HX_OUT - T_c(f))*SUN_H  [kWh/day]
F_BE = (T_AMB - T_SUP)/(T_HX_OUT_C - T_SUP)            # break-even: cooling -> 0
sweep = []
for f in (0.0, 0.1, 0.25, 0.5, 1.0):
    T_c   = T_SUP + f*(T_HX_OUT_C - T_SUP)              # mixed supply temp
    qcold = M_DOT*CP_AIR*(T_AMB - T_c)*SUN_H            # kWh/day (neg = heating penalty)
    # cross-loss from HOT ledger: enthalpy of crossed fraction above the cold
    # supply target — full leak at f=1, zero at f=0 (corrected valve model)
    qx    = M_DOT*CP_AIR*f*(T_HX_OUT_C - T_SUP)*SUN_H
    heat_eff = max(Q_COL_DAY - qx, 0.0)
    hc    = min(heat_eff, HEAT_DEMAND)
    cc    = min(max(qcold,0.0)/COP_AC, BASE["ac"])
    cov   = (hc+cc)/BASE_TOTAL
    sweep.append({"f":f, "T_supply_C":round(T_c,2), "Q_cold_kwh_day":round(qcold,2),
                  "Q_crossloss_hot_ledger":round(qx,2), "heat_effective":round(heat_eff,2),
                  "coverage_site_basis":round(cov,4), "coverage_pct_str":pct(hc+cc, BASE_TOTAL)})
# zero-control equilibrium (streams mix freely, equal mass flows):
T_MIX = (T_HX_OUT_C + T_SUP)/2.0

# ============ ARM 2: BLACK LOCUST RMH (fuel values FETCHED+verified on-page) =
# K-State Extension (extension.k-state.edu/news-and-publications/news/stories/2025/12/winter-safety-buying-firewood.html):
#   black locust 28.3 MMBtu/cord  [fetched 2026-12-31, text confirmed on page]
# Builderology firewood BTU chart (builderology.com/wood-species/firewood-btu-chart,
#   USDA FPL methodology: ovendry 8600 Btu/lb, seasoned 77% usable):
#   SG 0.66 | 28.3 MMBtu/cord gross | 21.8 usable seasoned | 4120 lb seasoned cord
#   [fetched 2026-12-31, row text confirmed on page]
# Royce WNC chart (corroborating): 27.1 MBtu/cord @20%MC, 4203 lb/cord
# Corpus (SEEN): core-docs-v2 pod rowid:64 "85-95% combustion efficiency";
#   black-locust-v1 pod cells 1-2 (RMH prime mover, interchangeable w/ solar,
#   carbon-negative claim basis=design_intent); knowledge.db rowid:122
#   (coppice 35-45 t/ac/yr; 16 ac per 100-home community)
CORD_USABLE_MMBTU = 21.8; CORD_LB = 4120.0
MJ_KG_USABLE = CORD_USABLE_MMBTU*1055.0/(CORD_LB*0.453592)     # 12.31 MJ/kg
ETA_COMB = (0.85, 0.95)                                        # corpus band (design_claim)
ETA_CAPTURE = 0.80                                             # ASSUMPTION (GAP: cheater pod)
ETA_SYS = 0.70                                                 # mid (band 0.68-0.76)
FUEL_KWH_DAY = Q_COL_DAY/ETA_SYS                               # 113.2 kWh fuel/day
FUEL_KG_DAY  = FUEL_KWH_DAY*3.6/MJ_KG_USABLE                   # 33.1 kg/day
FUEL_CORD_DAY= FUEL_KWH_DAY*3.6/1055.0/CORD_USABLE_MMBTU       # 0.0177 cords/day
BURN_DAYS    = 300                                             # ASSUMPTION (GAP: no season cell)
FUEL_CORD_YR = FUEL_CORD_DAY*BURN_DAYS                         # 5.31 cords/yr
FUEL_T_YR    = FUEL_KG_DAY*BURN_DAYS/1000.0                    # 9.93 t/yr
ACRES = (FUEL_T_YR/45.0, FUEL_T_YR/35.0)                       # 0.22-0.28 ac (vs corpus 0.16 ac/home)
CO2_BAND = (FUEL_T_YR*1.5, FUEL_T_YR*1.8)                      # t CO2/yr stack (model-prior EF; regrowth offset = design_claim)
# RMH arm coverage: SAME products under same-flow ASSUMPTION (geometry parity)

report = {
 "derived_stream_ledger": {
   "collector_loop": {"Q_collected_kwh_day": round(Q_COL_DAY,2), "T_hx_out_C": round(T_HX_OUT_C,2),
                      "m_dot_kg_s": M_DOT, "sun_h": SUN_H},
   "labyrinth_loop": {"T_wetbulb_C": round(TW,2), "T_supply_C": round(T_SUP,2),
                      "w_in": round(W_IN,5), "w_out_adiabatic": round(W_OUT,5),
                      "eps_assumption": EPS_LABY,
                      "Q_cold_product_kwh_day": round(Q_COLD_DAY,2),
                      "adiabatic_closure_latent_over_sensible": round(CLOSED_PCT,3)},
   "input_side": {"water_evaporated_kg_day": round(M_EVAP_DAY,1),
                  "latent_input_kwh_day": round(Q_LAT_DAY,2),
                  "ground_temp_C_assumption": T_GROUND},
 },
 "eia_baseline": {"end_use_kwh_day": BASE, "total_kwh_day": BASE_TOTAL,
   "electricity_kwh_day": ELEC_DAY, "ac_thermal_at_cop35": AC_THERM,
   "heat_demand_kwh_day": HEAT_DEMAND, "unmatched_elec_kwh_day": UNMATCHED_ELEC,
   "eia_total_mmbtu_check_768": EIA_TOTAL_MMBTU_CHECK,
   "legacy_1168_status": "SUPERSEDED (uncited; EIA avg = 61.6 site kWh/day, ratio legacy/EIA = "+pct(LEGACY_1168,BASE_TOTAL)+")",
   "sources": ["EIA RECS 2020 CE2.1 (76.8 MMBtu/home/yr; 10,566 kWh elec/yr)",
               "EIA RECS 2020 CE3.1ST end-use totals; press535.php (2023-06-15)",
               "fetch route: eia.gov 403 to urllib -> search-rendered eia.gov PDFs + environmentdashboard.org CE2.1 mirror (2026-12-31)"]},
 "coverage_arm1": {
   "base_no_stirling": pct(cov_no_stir, BASE_TOTAL),
   "with_stirling_elec": pct(cov_stir, BASE_TOTAL),
   "heat": "delivered "+pct(Q_COL_DAY,HEAT_DEMAND)+" demand-capped; surplus "+pct(Q_COL_DAY-HEAT_DEMAND,HEAT_DEMAND)+" -> drying/aquaponics (note, not counted)",
   "cold": "site-equivalent "+pct(cool_site,BASE["ac"])+" of AC demand",
   "stirling_elec_vs_unmatched": pct(STIR_ELEC,UNMATCHED_ELEC),
   "mech_legacy_line_no_eia_analog": pct(STIR_SHAFT,MECH_LEGACY),
   "basis_note": "EIA heat lines are SITE (furnace efficiency embedded); cascade delivers heat directly — demand-capping avoids overclaim",
 },
 "damper_sweep": {"f_break_even_cooling_zero": round(F_BE,4),
   "zero_control_equilibrium_T_C": round(T_MIX,2),
   "rows": sweep},
 "arm2_rmh": {
   "eta_sys_assumption": ETA_SYS, "eta_band": [round(ETA_COMB[0]*ETA_CAPTURE,3), round(ETA_COMB[1]*ETA_CAPTURE,3)],
   "fuel_kwh_day": round(FUEL_KWH_DAY,1), "MJ_per_kg_usable": round(MJ_KG_USABLE,2),
   "fuel_kg_day": round(FUEL_KG_DAY,1), "fuel_cord_day": round(FUEL_CORD_DAY,5),
   "burn_days_assumption": BURN_DAYS, "fuel_cord_year": round(FUEL_CORD_YR,2),
   "fuel_ton_year": round(FUEL_T_YR,2), "coppice_acres_band": [round(ACRES[0],3), round(ACRES[1],3)],
   "corpus_acres_home_comparison": "knowledge.db r122: 16 ac / 100 homes = 0.16 ac/home (same order)",
   "co2_stack_t_year_band": [round(CO2_BAND[0],1), round(CO2_BAND[1],1)],
   "combustion_air_rule": "flue gas MUST NOT enter ventilation labyrinth; RMH couples via bench/mass HX — contamination path closed by design",
   "night_operation": "no sun != no stack: RMH drives stack at night; labyrinth output falls with cooler ambient (lower wet-bulb) but demand falls too; storage covers heat",
 },
 "falsification_single_measurement": {
   "sensors": ["T/RH duct probe @ labyrinth supply (node: supply duct)",
               "T probe @ post-HX exhaust duct (node: collector exhaust)",
               "ultrasonic water meter @ labyrinth feed (node: evaporation input)",
               "tank-loop RTD pair + hot-loop flow meter (node: storage charge rate)",
               "pyranometer (window gate: plane flux >= 800 W/m2)"],
   "threshold": "sustained >=30 min at >=800 W/m2: simultaneous-product ledger FALSIFIED if T_supply > "+str(round(T_SUP+3.1,2))+" C (implies eps<0.75) while storage charging rate >= "+pct(0.8*Q_COL_DAY/24, Q_COL_DAY/24)+" of banked daily rate; single-channel breach demotes that channel + erratum",
 },
 "gaps_cheater_pods": [
   "GAP -> cheater pod: labyrinth-effectiveness (eps=0.90 ASSUMPTION; no corpus cell)",
   "GAP -> cheater pod: ground-coupled-mass-temp (13C ASSUMPTION)",
   "GAP -> cheater pod: rmh-bench-capture-efficiency (corpus: combustion 85-95% only; capture 0.80 ASSUMPTION)",
   "GAP -> cheater pod: missouri-design-day-psychrometrics (35C/40% ASSUMPTION; climate table not fetched)",
   "GAP -> cheater pod: burn-season-length (300 d ASSUMPTION)",
   "GAP -> cheater pod: sorption-chiller-ledger (COP-0.4 variant needs explicit throughput lines before use)",
 ],
 "utc": datetime.now(timezone.utc).isoformat(),
}

if MODE == "live":
    os.makedirs(OUT_DIR, exist_ok=True)
    p = os.path.join(OUT_DIR, "COGEN_ACCOUNTING_v1_receipt.json")
    blob = json.dumps(report, sort_keys=True, separators=(',',':'), ensure_ascii=False)
    import hashlib
    rec = {"receipt": report, "receipt_sha256": hashlib.sha256(blob.encode()).hexdigest(),
           "blake2b256_canonical": hashlib.blake2b(blob.encode(), digest_size=32).hexdigest()}
    json.dump(rec, open(p,"w"), indent=1)
    print("WROTE", p, "blake2b-256:", rec["blake2b256_canonical"][:32])
else:
    print(json.dumps(report, indent=1))
print("MODE=", MODE)
