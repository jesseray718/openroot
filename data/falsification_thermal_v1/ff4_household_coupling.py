#!/usr/bin/env python3
"""FULL-FLOW ENERGY TRACE — STAGE 4 of 4: ELECTRICAL, FULL SYSTEM VIEW (final report).

The household enters HERE, as a DOWNSTREAM CONSUMER — never as a production governor.
Rows 112-120 sealed and untouched; this row supersedes the MODEL only.

Frozen input chain (read programmatically from the banked receipts, NOT hardcoded, so the
provenance chain is auditable):
  FF1_THERMALUNCAPP_receipt.json  (chain row 118): cold 101.7 kWh-eq/d enth [65.4 sens];
    hot 79.22; regen 0.0; condensate -49.3 kg/d; stack rejection 397.3; RMH parity 79.2.
  FF2_MECHUNCAPP_receipt.json     (chain row 119): eta_C 0.18888 machine frame; shaft
    ceilings A 0.75-1.20 / B 5.55-8.71 kWh/d; Carnot ceiling 14.96; identity max|r|=0.
  FF3_ALTCONV_receipt.json        (chain row 120): generated-electric SPAN 0.87-7.75
    kWh/d single machine (A-lo..B-hi); V1 99.0-100.0% / V3 engine-running 13-86%.

Household baseline INHERITED from row 112 (SEEN locators: COGEN_ACCOUNTING_v1.md:214-216
end-use lines, :234-237 AC cap; NOT re-fetched per standing directive):
  baseline 61.64 site kWh/d = heat 26.17 + water-heat 11.29 (thermal services 37.46)
  + AC 5.63 site-elec @COP3.5 (=19.71 thermal) + refrigerators 2.29 + other 16.26.
  Unmatched electric 18.55 (= 2.29 + 16.26).
v63 constants SCRIPT-BACKED: L_fusion 334 kJ/kg (vendor file line 20).

Stdlib only. MODE=dry prints; MODE=live banks receipt (blake2b-256 canonical).
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "FF4_HOUSEHOLDCOUPLING_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- frozen receipts (fail loudly if the chain is broken) ----
def load(tag):
    p = os.path.join(BANK, tag)
    d = json.load(open(p))
    assert d.get("mode") == "live", f"{tag}: not a live receipt"
    return d
ff1, ff2, ff3 = load("FF1_THERMALUNCAPP_receipt.json"), \
               load("FF2_MECHUNCAPP_receipt.json"), \
               load("FF3_ALTCONV_receipt.json")

COLD_ENTH = ff1["ledger"]["cold_enth_kwh_d"]      # 101.7
COLD_SENS = ff1["ledger"]["cold_sens_kwh_d"]       # 65.4
HOT_REG   = ff1["ledger"]["hot_register_kwh_d"]    # 79.22
COND_KG   = abs(ff1["ledger"]["water_kg_d"])       # 49.3
SHAFT_A_LO = ff2["conventions"]["A"]["abs_band"][0] * ff1["anchors"]["useful_kwh_d"]
# Span definition FROZEN to Stage 3's sealed report (§2/§4: "between ~0.9 and ~7.8"):
# best single-machine output per band (hi edge). Coding the assertion prevents any
# later stage from silently redefining the span (cross-stage integrity guard).
def _best_single(band):
    rows = [r["elec_kwh_d"] for r in ff3["max_electric_rows"]
             if r["band"] == band and r["rating"] == "single-machine (B-max)"]
    return max(rows)
ELEC_SPAN_LO, ELEC_SPAN_HI = _best_single("A"), _best_single("B")
assert abs(ELEC_SPAN_LO - 0.87) < 0.02 and abs(ELEC_SPAN_HI - 7.75) < 0.02, \
    f"span drift vs sealed Stage 3: got {ELEC_SPAN_LO}/{ELEC_SPAN_HI}, expected 0.87/7.75"
print(f"frozen chain OK: cold {COLD_ENTH} enth [{COLD_SENS} sens] | hot {HOT_REG} | "
      f"condensate {COND_KG} kg/d | elec span {ELEC_SPAN_LO:.2f}-{ELEC_SPAN_HI:.2f} kWh/d "
      f"(Stage-3 sealed definition asserted)")

# ---- household constants (INHERITED row 112; SEEN locators in docstring) ----
BASELINE = 61.64
HEAT_THERMAL_DEMAND = 37.46          # heat 26.17 + water-heat 11.29 (thermal services)
AC_SITE = 5.63                       # site-electric AC line
COP_AC = 3.5                         # sealed anchor (row 112 lineage)
AC_THERMAL_DEMAND = AC_SITE * COP_AC # 19.705
FRIG = 2.29; OTHER = 16.26; UNMATCHED_ELEC = FRIG + OTHER   # 18.55
L_FUSION_KJ_KG = 334.0               # v63 line 20 SCRIPT-BACKED

print("\n== (1) COLD REGISTER vs AC CONSUMPTION LINE (cap appears HERE as demand, not governor) ==")
ac_cover = min(COLD_ENTH, AC_THERMAL_DEMAND)
cold_surplus = COLD_ENTH - AC_THERMAL_DEMAND
print(f"  AC thermal absorption line = 5.63 x {COP_AC} = {AC_THERMAL_DEMAND:.3f} kWh_th/d")
print(f"  cold supply (enthalpy basis) {COLD_ENTH} -> AC line coverage "
      f"{ac_cover/AC_THERMAL_DEMAND*100:.1f}% | SURPLUS COLD = {cold_surplus:.2f} kWh_th/d")
print(f"  ALTERNATE USES of surplus (named per directive):")
ice_max = cold_surplus * 3600.0 / L_FUSION_KJ_KG
print(f"   - ICE RESERVE: theoretical max freeze rate {ice_max:.0f} kg/d at L_fusion "
      f"{L_FUSION_KJ_KG} kJ/kg (v63 line 20, SCRIPT-BACKED); realistic capture fraction "
      f"GAP'd (cheater pod: ice-maker-capture-efficiency). Illustrative: a 200 kg reserve "
      f"consumes {200*L_FUSION_KJ_KG/3600:.1f} kWh_th = {200*L_FUSION_KJ_KG/3600/cold_surplus*100:.1f}% "
      f"of surplus over one night's draw.")
print(f"   - CONDENSATION FROM HUMID VENT STREAM: already inside the cold ledger — the "
      f"{COND_KG} kg/d condensate IS the water side of the enthalpy-basis cold (latent "
      f"harvest). Double-count guard: NOT added again as a separate product.")
print(f"   - AQUAPONICS CHILL: tank-volume-dependent load; no corpus/site number for this "
      f"household -> GAP (cheater pod: aquaponics-load-site-specific). Qualitative only: "
      f"surplus {cold_surplus:.0f} kWh_th/d dwarfs any plausible residential grow-tent chill load.")
print(f"   - FOOD PRESERVATION: small continuous load; GAP (cheater pod: incremental-"
      f"refrigeration-load). Same qualitative reading: trivially served from surplus.")

print("\n== (2) ELECTRICITY vs BASELINE LINES + BATTERY SIZING ON THE ACTUAL PRODUCTION CURVE ==")
for denom_name, denom in (("16.26 'other' line (directive)", OTHER),
                           ("18.55 unmatched-electric (fridge+other)", UNMATCHED_ELEC)):
    cov_lo = ELEC_SPAN_LO/denom*100; cov_hi = ELEC_SPAN_HI/denom*100
    print(f"  generated span {ELEC_SPAN_LO:.2f}-{ELEC_SPAN_HI:.2f} kWh/d vs {denom_name}: "
          f"coverage {cov_lo:.1f}%-{cov_hi:.1f}%  <-- conventions carry the width (FF2 flag)")
gap_lo, gap_hi = UNMATCHED_ELEC - ELEC_SPAN_HI, UNMATCHED_ELEC - ELEC_SPAN_LO
print(f"  residual gap to full unmatched-electric service: {gap_lo:.2f}-{gap_hi:.2f} kWh/d "
      f"(grid, or RMH Arm-2 dispatch — FF2 §6 alternative-source row, fuel 113.2 kWh/d parity)")
print(f"  BATTERY SIZING on the production curve (generation sits INSIDE the 5 h collection "
      f"window; the gap is nocturnal):")
NS_BAND = (0.4, 0.5, 0.6)          # nocturnal share of appliance load, MODEL-PRIOR GAP'd
DOD, ETA_INV = 0.8, 0.95           # lithium usable-DoD + inverter, MODEL-PRIOR bands
SHIFT_BAND = (0.0, 0.25, 0.5)      # load-shifting fraction runnable inside the sun window
bat_rows = []
print(f"  {'gap':>6s} {'night-share':>11s} {'shift':>5s} {'usable kWh':>11s} {'nameplate~':>11s}")
for g in (gap_lo, gap_hi):
    for ns in NS_BAND:
        for sh in SHIFT_BAND:
            usable = g * ns * (1 - sh) / (DOD * ETA_INV)
            bat_rows.append({"gap_kwh_d": round(g,2), "night_share": ns, "shift_frac": sh,
                              "usable_kwh": round(usable,2), "nameplate_kwh": round(usable/DOD,2)})
            if ns == 0.5 and sh == 0.0:
                print(f"  {g:6.2f} {ns:11.2f} {sh:5.2f} {usable:11.2f} {usable/DOD:11.2f}")
print(f"  full band: usable {min(r['usable_kwh'] for r in bat_rows):.2f}-"
      f"{max(r['usable_kwh'] for r in bat_rows):.2f} kWh; nameplate ~{min(r['usable_kwh'] for r in bat_rows)/DOD:.1f}-"
      f"{max(r['usable_kwh'] for r in bat_rows)/DOD:.1f} kWh. Load-shifting appliances into the sun "
      f"window cuts the top of the band by up to {max(SHIFT_BAND)*100:.0f}% — strategy printed, "
      f"optimum NOT chosen (dispatch policy is the operator's). Self-discharge chargeback folded "
      f"into DoD band nominally; GAP (cheater pod: battery-cycle-audit-measured).")

print("\n== (3) FULL-SYSTEM LEDGER — NO CAPS ANYWHERE (total captured / total needed / surplus) ==")
hot_cov = min(HOT_REG, HEAT_THERMAL_DEMAND)
hot_surplus = HOT_REG - HEAT_THERMAL_DEMAND
elec_cov_lo = ELEC_SPAN_LO/UNMATCHED_ELEC*100; elec_cov_hi = ELEC_SPAN_HI/UNMATCHED_ELEC*100
print(f"  THERMAL-HOT : captured {HOT_REG} vs needed {HEAT_THERMAL_DEMAND} -> coverage "
      f"{hot_cov/HEAT_THERMAL_DEMAND*100:.1f}% | surplus {hot_surplus:.2f} kWh/d")
print(f"     closure echo: banked collection 79.22 was ALWAYS the natural flow; the old "
      f"'cap' merely redistributed it (37.46 stored + 41.76 routed). Uncapped, the SAME "
      f"{hot_surplus:.2f} surplus exists with NO routing obligation — it is free optionality "
      f"(storage losses, expansion, winter export), dispositioned by policy not physics.")
print(f"  THERMAL-COLD: captured {COLD_ENTH} (enth basis) vs AC-line needed {AC_THERMAL_DEMAND:.2f} "
      f"-> coverage {ac_cover/AC_THERMAL_DEMAND*100:.1f}% | surplus {cold_surplus:.2f} kWh_th/d "
      f"(alternate uses §1; condensate {COND_KG} kg/d disclosed as its water side)")
print(f"  ELECTRIC    : generated {ELEC_SPAN_LO:.2f}-{ELEC_SPAN_HI:.2f} vs unmatched {UNMATCHED_ELEC} "
      f"-> coverage {elec_cov_lo:.1f}%-{elec_cov_hi:.1f}% (SPAN, conventions unresolved) | "
      f"residual {gap_lo:.2f}-{gap_hi:.2f} kWh/d to grid/storage/RMH")
print(f"  DISPLACEMENT READING (alternative ledger, printed not chosen): thermal cold serving "
      f"the AC line REMOVES the 5.63 kWh/d site-elec AC draw entirely; under that reading the "
      f"electric-services problem shrinks to fridge+other {UNMATCHED_ELEC} against the same "
      f"{ELEC_SPAN_LO:.2f}-{ELEC_SPAN_HI:.2f} span — identical conclusion, different bookkeeping.")
total_services = BASELINE
total_supply_thermal = HOT_REG + COLD_ENTH
print(f"  TOTAL picture: services {total_services} site kWh/d (row-112 inherited); machine "
      f"uncapped supply = {total_supply_thermal:.1f} kWh_th/d thermal + {ELEC_SPAN_LO:.1f}-"
      f"{ELEC_SPAN_HI:.1f} kWh/d electric. Thermal services (37.46 + 19.71 = 57.17 kWh_th) are "
      f"covered {total_supply_thermal/57.17:.2f}x OVER; the binding constraint is NO LONGER the "
      f"demand cap — it is (i) the Stirling convention reconciliation setting the electric span "
      f"width, (ii) S-5 reservoir drift pricing longevity, (iii) battery/dispatch logistics for "
      f"the electric residual. That is the honest full-system verdict of the uncapped trace.")

print("\n== (4) STAGE-GATE SUMMARY TABLE ==")
table = [
 ("1", "Peak total useful 180.9 kWh/d: cold 101.7 enth [65.4 sens] + hot 79.22; regen 0.0 "
       "(desiccant idle); condensate 49.3 kg/d recovered; solar ledger closes +0.0000",
  "SCRIPT-BACKED: patched v63 + sealed psychrometric toolbox; receipt FF1 blake2b 2eaa6275…",
  "N0 anemometer traverse + pyranometer >=800 W/m2 gating; N1 stage-1 outlet T/RH pair"),
 ("2", "Shaft ceilings: Carnot-theoretic 14.96 (unreachable) / A-harsh 0.75-1.20 / B-gen "
       "5.55-8.71 kWh/d; eta_C machine frame 0.18888; conservation identity closes EXACTLY",
  "SCRIPT-BACKED temps (FF1) + CORPUS-SEEN conventions (CORRECTIONS:49; Breathing:77); "
  "receipt FF2 sha256 b0fc48b4…",
  "M2 dynamometer/Prony-brake +/-20% settles A-vs-B empirically"),
 ("3", "Generated-electric SPAN 0.87-7.75 kWh/d single machine; op point l=0.655 eta_chain "
       "0.8865 day-full; rejection 0.97 kWh/d dispositioned NOT credited; V1 99.0-100.0% / "
       "V3 engine-running 13-86%; 93% doctrine located (first-law w/ chargebacks ONLY)",
  "MODEL-PRIOR loss bands GAP'd; SCRIPT-BACKED frozen chain; receipt FF3 blake2b 692fa624…",
  "ALT-1 load bank +/-10%; ALT-2 loss calorimetry; ALT-3 winding RTD pair"),
 ("4", f"Full-system uncapped ledger: thermal services covered {total_supply_thermal/57.17:.2f}x OVER "
       f"(hot surplus {hot_surplus:.2f}, cold surplus {cold_surplus:.1f}); electric coverage "
       f"{elec_cov_lo:.1f}-{elec_cov_hi:.1f}% of unmatched {UNMATCHED_ELEC} (span); battery "
       f"band usable {min(r['usable_kwh'] for r in bat_rows):.1f}-"
       f"{max(r['usable_kwh'] for r in bat_rows):.1f} kWh; constraints relocated to convention/"
       f"reconciliation + reservoir + dispatch",
  "INHERITED row-112 baseline (SEEN COGEN:214-216/:234-237, not re-fetched); receipts FF1-3 "
  "chained programmatically; this row receipt below",
  "Household submeter audit vs predicted spans; ice/aquaponics loads measured before credit"),
]
for st, out, basis, fals in table:
    print(f"  STAGE {st} | OUTPUT: {out[:95]}...")
    print(f"          | BASIS: {basis[:95]}")
    print(f"          | FALSIFIER: {fals}")

verdict = (f"STAGE-4 FINAL VERDICT: with the household admitted strictly as a downstream "
           f"consumer and NO cap imposed anywhere, the uncapped serial+earth machine covers "
           f"THERMAL services completely and generously — hot register {HOT_REG} vs 37.46 needed "
           f"(surplus {hot_surplus:.2f}, identical in value to the old routed surplus because "
           f"collection was always the natural flow) and cold {COLD_ENTH} vs {AC_THERMAL_DEMAND:.2f} "
           f"AC-line thermal (surplus {cold_surplus:.2f} kWh_th/d feeding ice/condensation/"
           f"aquaponics/preservation alternate uses) — a {total_supply_thermal/57.17:.2f}x "
           f"thermal over-supply. ELECTRIC service is the binding frontier: generated span "
           f"{ELEC_SPAN_LO:.2f}-{ELEC_SPAN_HI:.2f} kWh/d covers {elec_cov_lo:.1f}%-{elec_cov_hi:.1f}% "
           f"of the unmatched {UNMATCHED_ELEC} line, with nocturnal battery needs of "
           f"{min(r['usable_kwh'] for r in bat_rows):.1f}-{max(r['usable_kwh'] for r in bat_rows):.1f} kWh "
           f"usable depending on night-share/load-shift policy. The demand-cap framing of rows "
           f"112-116 is hereby SUPERSEDED IN THIS TRACE'S MODEL: caps were bookkeeping, not "
           f"physics; the true constraints are the unresolved Stirling convention (setting the "
           f"electric span width), reservoir drift (S-5), and dispatch logistics. Baseline "
           f"numbers INHERITED from row 112 verbatim (not re-fetched); every household-facing "
           f"figure carries its locator or GAP.")
print("\nSTAGE-4 VERDICT:", verdict[:320], "...")

receipt = {"subtask": "FF Stage 4 — electrical/full-system (FINAL)",
           "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "frozen_chain": {"FF1": "row 118 (cold/hot/condensate)", "FF2": "row 119 (eta_C/shaft/identity)",
                             "FF3": "row 120 (electric span/utilization variants)",
                             "loaded_programmatically": True},
           "household_inherited_row112": {"baseline": BASELINE, "heat_thermal_demand": HEAT_THERMAL_DEMAND,
                                           "ac_site": AC_SITE, "cop_ac": COP_AC,
                                           "ac_thermal_demand": round(AC_THERMAL_DEMAND,3),
                                           "fridge": FRIG, "other": OTHER,
                                           "unmatched_electric": UNMATCHED_ELEC,
                                           "locators": "COGEN_ACCOUNTING_v1.md:214-216, :234-237 (SEEN); NOT re-fetched"},
           "cold_vs_ac": {"ac_coverage_pct": round(ac_cover/AC_THERMAL_DEMAND*100,1),
                           "surplus_cold_kwh_th_d": round(cold_surplus,2),
                           "ice_reserve_theoretical_kg_d": round(ice_max),
                           "alternate_uses_gaps": ["ice-maker-capture-efficiency",
                                                    "aquaponics-load-site-specific",
                                                    "incremental-refrigeration-load"],
                           "condensate_double_count_guard": "condensate is the water side of enthalpy-basis cold; not additive"},
           "electric_vs_baseline": {"span_kwh_d": [round(ELEC_SPAN_LO,2), round(ELEC_SPAN_HI,2)],
                                     "coverage_other_line_pct": [round(ELEC_SPAN_LO/OTHER*100,1), round(ELEC_SPAN_HI/OTHER*100,1)],
                                     "coverage_unmatched_pct": [round(elec_cov_lo,1), round(elec_cov_hi,1)],
                                     "residual_gap_kwh_d": [round(gap_lo,2), round(gap_hi,2)]},
           "battery_sizing": {"params_model_prior": {"night_share_band": NS_BAND, "dod": DOD,
                                                      "eta_inv": ETA_INV, "shift_band": SHIFT_BAND},
                               "rows": bat_rows,
                               "usable_range_kwh": [min(r["usable_kwh"] for r in bat_rows),
                                                     max(r["usable_kwh"] for r in bat_rows)]},
           "full_system_ledger": {"hot_coverage_pct": round(hot_cov/HEAT_THERMAL_DEMAND*100,1),
                                   "hot_surplus_kwh_d": round(hot_surplus,2),
                                   "cold_coverage_pct": round(ac_cover/AC_THERMAL_DEMAND*100,1),
                                   "thermal_over_supply_factor": round(total_supply_thermal/57.17,2),
                                   "displacement_reading_disclosed": True},
           "stage_gate_table": [{"stage": t[0], "output": t[1], "basis": t[2], "falsifier": t[3]} for t in table],
           "verdict": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: ice-maker-capture-efficiency",
                                  "GAP -> cheater pod: aquaponics-load-site-specific",
                                  "GAP -> cheater pod: incremental-refrigeration-load",
                                  "GAP -> cheater pod: nocturnal-load-profile-measured (night-share band MODEL-PRIOR)",
                                  "GAP -> cheater pod: battery-cycle-audit-measured (self-discharge chargeback nominal)",
                                  "GAP -> cheater pod: stirling-convention-reconciliation (carried — sets span width)",
                                  "GAP -> cheater pod: soil-rtd-site-1m (carried S-5 — prices reservoir longevity)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
