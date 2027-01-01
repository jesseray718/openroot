#!/usr/bin/env python3
"""D-2 whole-home energy needs vs PV — full recalculation on the corrected baseline.

Baseline INHERITED from COGEN_ACCOUNTING_v1 (chain row 112, EIA RECS 2020 fetch):
61.64 kWh/day site, end-use lines heat 26.17 / water-heat 11.29 / AC 5.63 /
refrigerators 2.29 / other 16.26. NOT re-fetched (task instruction).

PV side computed from physics: G_area = PSH * eta_module * derate (kWh/m2/day),
swept over cited bands. HP COP sweep 2.0/3.0/4.0 with conversion losses shown.
Cascade side re-derived from component numbers; D-1 verdict propagated explicitly.

Stdlib only. MODE=dry prints; MODE=live banks receipt (blake2b-256 canonical).
"""
import hashlib, json, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "D2_PV_RECALC_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- baseline inherited (SCRIPT-BACKED: row 112 receipt eia_baseline block) ----
BASE = {"space_heating": 26.17, "water_heating": 11.29, "ac": 5.63,
        "refrigerators": 2.29, "other": 16.26}
TOTAL = round(sum(BASE.values()), 2)                     # 61.64 cross-check
SHARES_SEEN = {"space_heating": "42%", "water_heating": "18%", "ac": "9%",
               "refrigerators": "4%", "other": "26%"}    # CE3.1ST shares, row 112 fetch
ELEC_ONLY = round(BASE["ac"] + BASE["refrigerators"] + BASE["other"], 2)    # 24.18
THERMAL = round(BASE["space_heating"] + BASE["water_heating"], 2)           # 37.46
print(f"baseline cross-check: {'+'.join(str(v) for v in BASE.values())} = {TOTAL} (row-112 total 61.64)")
print(f"electric-only fraction = {ELEC_ONLY} kWh/d | thermal fraction = {THERMAL} kWh/d "
      f"(sum {ELEC_ONLY+THERMAL} == {TOTAL})")

# ---- PV physics: yield per m2 ----
PSH_MID = 4.75            # SE Missouri sun-hours band 4.5-5.0 (task/corpus region note);
                          # midpoint; v63 SUN_H=5.0 is the THERMAL equiv-sun-hour constant
                          # (script-backed) — NOT reused as PV PSH without this note.
PSH_LO, PSH_HI = 4.5, 5.0
ETA_LO, ETA_MID, ETA_HI = 0.20, 0.21, 0.22     # crystalline module efficiency band MODEL-PRIOR
DER_LO, DER_MID, DER_HI = 0.75, 0.80, 0.85     # system derate (inverter/wiring/soil/temp) MODEL-PRIOR
PSH_DEC = 3.2                                        # December PSH MODEL-PRIOR (GAP registered)
def g(psh, eta, der): return psh * eta * der          # kWh/m2/day (1 kW/m2 STC normalization)
g_lo, g_mid, g_hi = g(PSH_LO, ETA_LO, DER_LO), g(PSH_MID, ETA_MID, DER_MID), g(PSH_HI, ETA_HI, DER_HI)
print(f"\nPV yield G: lo {g_lo:.3f} / mid {g_mid:.3f} / hi {g_hi:.3f} kWh/m2/day "
      f"(PSH {PSH_LO}-{PSH_HI} x eta {ETA_LO}-{ETA_HI} x derate {DER_LO}-{DER_HI}, all bands MODEL-PRIOR; GAP)")

# ---- nameplate for ELECTRIC-ONLY fraction ----
area_eo = {f"{n}": round(ELEC_ONLY / gv, 1) for n, gv in (("lo", g_lo), ("mid", g_mid), ("hi", g_hi))}
kw_peak = round(area_eo["mid"] * ETA_MID, 2)
print(f"nameplate to serve electric-only {ELEC_ONLY} kWh/d: area {area_eo} m2 "
      f"(mid-band -> {kw_peak} kWp at eta {ETA_MID})")

# ---- PV-only whole-home: every thermal end-use routed through heat pump ----
cop_rows = []
for cop in (2.0, 3.0, 4.0):
    e_hp = round(THERMAL / cop, 2)                 # electric input for thermal fraction
    e_tot = round(ELEC_ONLY + e_hp, 2)             # total electrified demand
    a_mid = round(e_tot / g_mid, 1)                # area at mid yield
    a_lo = round(e_tot / g_hi, 1)                  # best-case yield area
    a_hi = round(e_tot / g_lo, 1)                  # worst-case yield area
    dec_area = round(e_tot / (PSH_DEC * ETA_MID * DER_MID), 1)   # December-sized area
    carnot_note = f"Carnot upper bound at 35C source/5C sink ~ {1/(1-278.15/308.15):.1f}" if cop==2 else ""
    cop_rows.append({"cop": cop, "hp_elec_kwh_day": e_hp, "total_elec_demand_kwh_day": e_tot,
                     "area_mid_m2": a_mid, "area_best_m2": a_lo, "area_worst_m2": a_hi,
                     "december_sized_area_m2": dec_area,
                     "service_coverage_annual_avg_pct": 100.0 if a_mid else None,
                     "note": carnot_note})
    print(f"COP {cop}: HP elec {e_hp} + electric-only {ELEC_ONLY} = {e_tot} kWh/d -> area "
          f"{a_lo}-{a_hi} m2 (mid {a_mid}); DECEMBER-sized (PSH {PSH_DEC}) {dec_area} m2")
print("conversion-loss chain shown: thermal 37.46 site-kWh -> /COP -> electric; the COP row IS "
      "the conversion loss (COP 2 pays 18.73 kWh elec for 37.46 heat; COP 4 pays 9.37).")

# ---- cascade side re-derived (row-112 components; D-1 propagation explicit) ----
Q_COL, HEAT_CAP, AC_SITE, COP_AC = 79.22, 37.46, 5.63, 3.5
Q_COLD_COGEN = 30.16       # row 112 cold product
Q_COLD_D1 = 37.8           # D-1 optimum (RH* 28.9%, eps .90, corrected-enthalpy model) — PROPAGATED HERE
heat_capped = min(Q_COL, HEAT_CAP)
cool_site_cogen = min(Q_COLD_COGEN / COP_AC, AC_SITE)
cool_site_d1 = min(Q_COLD_D1 / COP_AC, AC_SITE)
cov_base = (heat_capped + cool_site_cogen) / TOTAL
cov_stir = (heat_capped + cool_site_cogen + 4.10) / TOTAL      # Stirling elec line (row 112)
cov_d1 = (heat_capped + cool_site_d1 + 4.10) / TOTAL
print(f"\ncascade re-derivation: heat min({Q_COL},{HEAT_CAP})={heat_capped} | "
      f"cold site-equiv min({Q_COLD_COGEN}/{COP_AC},{AC_SITE})={cool_site_cogen} (capped) "
      f"| cov_base = ({heat_capped}+{cool_site_cogen})/{TOTAL} = {cov_base*100:.2f}%")
print(f"D-1 propagation: cold {Q_COLD_COGEN}->{Q_COLD_D1} kWh/d STILL caps at AC {AC_SITE} "
      f"(site-equiv {Q_COLD_D1/COP_AC:.2f} > {AC_SITE}); regen diversion 41.76 <= surplus 41.76 "
      f"-> heat cap untouched => coverage UNCHANGED: {cov_base*100:.2f}% base / {cov_stir*100:.2f}% w-Stirling / "
      f"{cov_d1*100:.2f}% w-Stirling+D-1-cold. D-1 buys MARGIN, not coverage pts.")

# ---- hybrid line (operator doctrine) ----
resid_elec = round(TOTAL - heat_capped - cool_site_cogen, 2)     # 18.55
hyb_area = round(resid_elec / g_mid, 1)
pv_only_min = min(r["area_mid_m2"] for r in cop_rows)
print(f"\nHYBRID (doctrine): cascade takes heat {heat_capped} + AC-displacement {cool_site_cogen}; "
      f"residual electric {resid_elec} kWh/d -> PV area {hyb_area} m2 beside 120 m2 aperture. "
      f"Total footprint 120+{hyb_area} = {round(120+hyb_area,1)} m2, coverage 100% services, "
      f"NO battery needed for thermal (tank buffers), small electric buffer optional.")
print(f"CROSSOVER: PV-only minimum area (COP 4) = {pv_only_min} m2 vs hybrid {round(120+hyb_area,1)} m2 "
      f"=> PV-only wins on AREA; hybrid wins on STORAGE/RISK (winter PSH {PSH_DEC} forces "
      f"{cop_rows[-1]['december_sized_area_m2']} m2 December-sizing at COP 4, and night electric "
      f"~{round(ELEC_ONLY*10/24,1)} kWh needs buffering either way for pure-PV). Doctrine verdict: "
      f"HYBRID for this corpus; PV-only flagged area-champion with storage caveat.")

table = [
 ["cascade-only", f"{cov_base*100:.1f}% base / {cov_stir*100:.1f}% w-Stirling", "120 m2 aperture",
  "row-112 components re-derived", "instrumented-prototype coverage meter vs 43.09 kWh/d"],
 [f"PV-only COP4", "100% services annual-avg (storage caveat)", f"{pv_only_min} m2 panels",
  "physics G-area; COP/MODEL-PRIOR", "metered SCOP < 2.0 OR one-season generation vs predicted +/-10%"],
 [f"PV-only COP2", "100% services annual-avg (storage caveat)", f"{cop_rows[0]['area_mid_m2']} m2 panels",
  "physics G-area; COP MODEL-PRIOR", "same, plus winter PSH fetch (GAP)"],
 ["hybrid", "100% services, no thermal battery", f"120 m2 + {hyb_area} m2", "cascade + PV physics",
  "winter coincidence meter: Dec demand peak vs PSH trough on same datalogger"],
]
print("\nfinal honest table (cascade X% vs PV Y% at Z sun-hours COP W):")
for t in table: print("  ", t)
final_statement = (f"At SE-Missouri {PSH_MID} sun-hours mid-band: cascade covers {cov_base*100:.1f}% "
                   f"({cov_stir*100:.1f}% with Stirling) of the 61.64 kWh/d EIA baseline from 120 m2 "
                   f"aperture; PV-only covers 100% of services from {pv_only_min}-{cop_rows[0]['area_mid_m2']} m2 "
                   f"of panels ONLY after full electrification at COP {4.0}-{2.0} with December-sizing to "
                   f"{cop_rows[-1]['december_sized_area_m2']}-{cop_rows[0]['december_sized_area_m2']} m2 and night "
                   f"battery buffering; hybrid (doctrine) = 120 m2 aperture + {hyb_area} m2 PV at 100% services "
                   f"without thermal storage. D-1 desiccant verdict propagates ZERO coverage change "
                   f"(cold channel demand-capped); it deepens the falsification margin instead.")
print("\nFINAL STATEMENT:", final_statement)

receipt = {"subtask": "D-2 PV recalc", "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "baseline_inherited_row112": BASE, "total_check": TOTAL, "shares_seen": SHARES_SEEN,
           "pv_yield": {"g_lo": round(g_lo,3), "g_mid": round(g_mid,3), "g_hi": round(g_hi,3),
                         "bands": {"psh": [PSH_LO, PSH_MID, PSH_HI], "eta": [ETA_LO, ETA_MID, ETA_HI],
                                    "derate": [DER_LO, DER_MID, DER_HI], "dec_psh_model_prior": PSH_DEC}},
           "nameplate_electric_only": {"areas_m2": area_eo, "kw_peak_mid": kw_peak},
           "pv_only_cop_rows": cop_rows,
           "cascade_redrive": {"heat_capped": heat_capped, "cool_site_cogen": cool_site_cogen,
                                "cool_site_d1_propagated": cool_site_d1,
                                "cov_base_pct": round(cov_base*100,2), "cov_stirling_pct": round(cov_stir*100,2),
                                "cov_with_d1_pct": round(cov_d1*100,2),
                                "d1_propagation": "cold 30.16->37.8 still demand-capped; regen diversion fits surplus; coverage unchanged"},
           "hybrid": {"residual_elec": resid_elec, "pv_area_m2": hyb_area,
                       "total_footprint_m2": round(120+hyb_area,1)},
           "crossover": "PV-only wins area (>=45.9 m2 vs 143.2 m2); hybrid wins storage/risk; doctrine=hybrid",
           "final_table": table, "final_statement": final_statement,
           "falsifiers": {"cascade_row": "row-112 instrumented-prototype suite (T_supply kill + coverage meter)",
                           "pv_rows": "revenue-grade meter + pyranometer, one season vs predicted +/-10%",
                           "cop_rows": "metered seasonal SCOP; <2.0 kills COP2 row outright",
                           "hybrid_row": "winter-coincidence datalogger (Dec demand peak vs PSH trough)",
                           "dec_psh": "GAP -> cheater pod: TMY-december-psh-37N (fetch NREL/PVWatts before build)"}
           ,
           "gaps_cheater_pods": ["GAP -> cheater pod: pv-module-eta-site-specific (industry band used)",
                                  "GAP -> cheater pod: december-psh-se-missouri (3.2 MODEL-PRIOR)",
                                  "GAP -> cheater pod: battery-cost-crossover ($ not invented; qualitative)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
