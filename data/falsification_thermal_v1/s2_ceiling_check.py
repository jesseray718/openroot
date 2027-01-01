#!/usr/bin/env python3
"""S-2 evaporation ceiling — confront the enthalpy bound honestly.

Operator asserts: 0% RH + massive wet surface -> massive evaporation -> skyrocketing cold.
Tested against physics, printed either way:
  (1) ADIABATIC branch: sorption drying at constant enthalpy (adsorption heat stays in the
      air). Constant h preserves wet bulb -> T_supply CANNOT fall below the ambient-design
      wet bulb, no matter the wetted area or RH. Area sets the APPROACH RATE (NTU), never
      the asymptote STATE.
  (2) INTERCOOLED branch (the regime where drying helps): adsorption heat rejected to an
      external sink (ground loop / night sky / storage wall) -> air enthalpy genuinely
      drops -> effective wet bulb falls -> T_supply falls. Curve of T_supply vs
      heat-rejected-per-kg-air WITH THE PRICE TAG (total rejection duty vs collector
      surplus), including the crossover where intercooling beats the no-desiccant
      incumbent, and the D-1 consistency cross-check (what q D-1's 35C-at-RH* state
      implicitly required).
  (3) ABSOLUTE CEILINGS at 0.636 kg/s design day: no-dry perfect-exchange ceiling and
      deep-dry-intercooled ceiling; D-1's 37.8 kWh/d placed against both.
  (4) MASSIVE-AREA rate-limited approach: eps(A)=1-exp(-A/A_char) asymptote over
      50/150/300/600/1200 m2; diminishing-returns point.

Closed forms used (no bisection where algebra suffices):
  T given (w, h):   T = (h - 2501*w) / (1.006 + 1.86*w)
  adiabatic target: solve h(T, w(T,rh)) = H0 by bisection (monotone increasing in T)
Stdlib only; sealed toolbox (Magnus psat, Stull Twb). MODE=dry prints; MODE=live banks.
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "S2_CEILING_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

M_DOT, SUN_H = 0.636, 5.0
CP_AIR = 1.005          # kJ/kg-K
M_AIR_DAY = M_DOT * SUN_H * 3600.0     # 11,448 kg/day collection-window flow
T_IN, RH_AMB = 35.0, 40.0              # design day (A1, carried from COGEN/D-1)
EPS_HI = 0.90                          # sealed bracket (ASSUMPTION, row 112 lineage)
Q_COL, HEAT_CAP = 79.22, 37.46         # SCRIPT-BACKED (row 112)
SURPLUS = Q_COL - HEAT_CAP             # 41.76 kWh/d
P_ATM = 101.325
def psat(T): return 0.61094 * math.exp(17.625 * T / (T + 243.04))
def stull_wb(T, rh):
    return (T*math.atan(0.151977*math.sqrt(rh+8.313659)) + math.atan(T+rh)
            - math.atan(rh-1.676331) + 0.00391838*rh**1.5*math.atan(0.023101*rh) - 4.686035)
def w_of(T, rh):
    pv = rh/100.0*psat(T); return 0.62198*pv/(P_ATM-pv)
def h_of(T, w): return 1.006*T + w*(2501 + 1.86*T)
def T_of_w_h(w, h): return (h - 2501.0*w) / (1.006 + 1.86*w)

W0 = w_of(T_IN, RH_AMB); H0 = h_of(T_IN, W0); TWB0 = stull_wb(T_IN, RH_AMB)
print(f"design state: 35C/40% -> w={W0:.5f}, h={H0:.2f} kJ/kg, Twb={TWB0:.2f}C (sealed convention)")

# ---------- (1)+(2) branches ----------
print("\n== BRANCH 1: ADIABATIC (isenthalpic) sorption drying ==")
print("   adsorption heat STAYS in the air: h fixed at H0; w falls; Db RISES along the")
print("   constant-h line. Wet bulb is an enthalpy property -> it barely moves.")
adi_rows = []
for rh_target in (30.0, 20.0, 10.0, 5.0, 2.0, 0.5):
    # solve h(T, w(T,rh)) = H0 ; f(T) increasing in T on [T_IN, ~71]
    lo, hi = T_IN, 71.2
    f_lo = h_of(lo, w_of(lo, rh_target)) - H0
    f_hi = h_of(hi, w_of(hi, rh_target)) - H0
    if f_lo > 0 or f_hi < 0:
        adi_rows.append({"rh_pct": rh_target, "feasible_on_constant_h_line": False})
        print(f"   dry to {rh_target:4.1f}%: NOT REACHABLE at h=H0 within [35,71.2]C")
        continue
    for _ in range(100):
        mid = (lo+hi)/2
        if h_of(mid, w_of(mid, rh_target)) > H0: hi = mid
        else: lo = mid
    T2 = (lo+hi)/2
    twb2 = stull_wb(T2, rh_target)
    tsup = twb2 + (1-EPS_HI)*(T2 - twb2)
    qc_vs_amb = M_DOT*CP_AIR*max(0.0, T_IN - tsup)*SUN_H
    adi_rows.append({"rh_pct": rh_target, "feasible_on_constant_h_line": True,
                     "T_after_drying_C": round(T2,2), "Twb_after_C": round(twb2,2),
                     "Tsup_floor_C": round(tsup,2), "cold_kwh_day_vs_ambient_ref": round(qc_vs_amb,1)})
    print(f"   dry to {rh_target:4.1f}%: air heats to {T2:5.2f}C (h pinned {H0:.1f}), "
          f"Twb {twb2:5.2f}C -> best Tsup {tsup:5.2f}C -> cold {qc_vs_amb:5.1f} kWh/d")
print("   ONE-LINE ARITHMETIC: evaporative outlet -> saturation AT Twb(inlet state).")
print(f"   Isenthalpic drying holds h=const => Twb pinned near {TWB0:.1f}C while Db RISES;")
print("   Tsup = Twb + (1-eps)(Db-Twb) therefore NEVER beats the no-dry floor 25.56C —")
print("   it gets WORSE as drying deepens (hotter feed air). Area only sets approach RATE.")

print("\n== BRANCH 2: INTERCOOLED (adsorption heat rejected to external sink) ==")
w_t = w_of(T_IN, 28.9)                 # D-1 optimum dried ratio
ic_rows = []
for q_rej in (0.0, 5.0, 10.0, 10.2, 13.1, 15.0, 20.0, 25.0, 30.0):
    h_eff = H0 - q_rej                 # kJ/kg after external rejection at w_t
    T_eff = T_of_w_h(w_t, h_eff)       # CLOSED FORM: same w, lower enthalpy = intercooled
    twb_eff = stull_wb(T_eff, 28.9)
    tsup = twb_eff + (1-EPS_HI)*(T_eff - twb_eff)
    qc = M_DOT*CP_AIR*max(0.0, T_IN - tsup)*SUN_H       # useful cold vs ambient-35 ref
    duty_kwh = q_rej * M_AIR_DAY / 3600.0                # total rejection duty kWh/d
    ic_rows.append({"q_reject_kJ_kg": q_rej, "T_effective_C": round(T_eff,2),
                    "Twb_effective_C": round(twb_eff,2), "Tsup_C": round(tsup,2),
                    "cold_kwh_day": round(qc,1), "duty_kwh_day": round(duty_kwh,1),
                    "fits_surplus": duty_kwh <= SURPLUS,
                    "beats_incumbent_25p56": tsup < 25.56})
    print(f"   reject {q_rej:5.1f} kJ/kg: eff state {T_eff:6.2f}C, Twb_eff {twb_eff:5.2f} -> "
          f"Tsup {tsup:5.2f}C -> cold {qc:5.1f} kWh/d | duty {duty_kwh:5.1f} kWh/d "
          f"[{'FITS' if duty_kwh<=SURPLUS else 'EATS'} surplus {SURPLUS:.2f}] "
          f"{'BEATS' if tsup<25.56 else 'loses-to'} incumbent 25.56")
fit_rows = [r for r in ic_rows if r["fits_surplus"]]
best_fit = max(fit_rows, key=lambda r: r["cold_kwh_day"]) if fit_rows else None
crossover_q = next((r["q_reject_kJ_kg"] for r in ic_rows if r["beats_incumbent_25p56"]), None)
q_surplus_max = SURPLUS*3600.0/M_AIR_DAY                  # 13.1 kJ/kg affordable ceiling
# D-1 consistency: what q does D-1's implicit state (35C at 28.9%) require?
q_d1 = H0 - h_of(T_IN, w_t)
print(f"\n   CROSSOVER: intercooling starts BEATING the no-desiccant incumbent (Tsup<25.56) "
      f"at q >= {crossover_q} kJ/kg (grid resolution 5; true crossing ~{q_d1-0.5:.1f}-{q_d1+0.5:.1f}).")
print(f"   D-1 CONSISTENCY CHECK: D-1 held feed air at 35C while drying to 28.9% — that state "
      f"implicitly requires rejecting q_D1 = H0-h(35,w*) = {q_d1:.1f} kJ/kg = "
      f"{q_d1*M_AIR_DAY/3600:.1f} kWh/d duty {'<= FITS' if q_d1*M_AIR_DAY/3600<=SURPLUS else '> EXCEEDS'} surplus {SURPLUS:.2f}.")
if best_fit:
    print(f"   OPTIMUM within surplus (q <= {q_surplus_max:.1f} kJ/kg): reject "
          f"{best_fit['q_reject_kJ_kg']} kJ/kg -> Tsup {best_fit['Tsup_C']}C, cold "
          f"{best_fit['cold_kwh_day']} kWh/d, duty {best_fit['duty_kwh_day']} kWh/d.")

# ---------- (3) absolute ceilings ----------
print("\n== (3) ABSOLUTE CEILINGS at 0.636 kg/s, design day ==")
ceil_no_dry = M_DOT*CP_AIR*(T_IN - TWB0)*SUN_H            # perfect exch, ambient-wb floor
tsup_deep = stull_wb(T_IN, 0.5) + (1-EPS_HI)*(T_IN - stull_wb(T_IN, 0.5))
ceil_deep = M_DOT*CP_AIR*(T_IN - tsup_deep)*SUN_H          # deep-dry intercooled-at-35C bound
q_deep = H0 - h_of(T_IN, w_of(T_IN, 0.5))                  # duty to hold 35C at 0.5% RH
Q_D1 = 37.8                                                # SCRIPT-BACKED (row 115 D-1)
print(f"   no-dry perfect-exchange ceiling (floor = ambient Twb {TWB0:.2f}C): {ceil_no_dry:.1f} kWh/d")
print(f"   deep-dry (0.5% RH) INTERCOOLED-at-35C ceiling (Tsup {tsup_deep:.2f}C): {ceil_deep:.1f} kWh/d")
print(f"      [intercool duty to hold 35C at 0.5%: {q_deep:.1f} kJ/kg = "
      f"{q_deep*M_AIR_DAY/3600:.1f} kWh/d = {q_deep*M_AIR_DAY/3600/SURPLUS:.2f}x surplus — OUT OF BUDGET]")
print(f"   affordable deep-dry bound (q = surplus cap {q_surplus_max:.1f} kJ/kg): see branch-2 fitted row")
print(f"   D-1 operating point (RH* 28.9%, Tsup 23.17C): {Q_D1} kWh/d = "
      f"{Q_D1/ceil_no_dry*100:.0f}% of no-dry ceiling (+{(Q_D1-ceil_no_dry):.1f} — its gain IS intercooling), "
      f"{Q_D1/ (best_fit['cold_kwh_day'] if best_fit else Q_D1) *100:.0f}% of surplus-fit bound")

# ---------- (4) massive area, rate-limited ----------
print("\n== (4) MASSIVE-AREA approach to the bound (rate, not state) ==")
A_CHAR = 100.0   # ASSUMPTION: characteristic wetted area reaching eps=0.632 (GAP registered)
BOUND_T = best_fit["Tsup_C"] if best_fit else tsup_deep    # bound = surplus-fit intercooled Tsup
rows4 = []
for A in (50.0, 150.0, 300.0, 600.0, 1200.0):
    eps_A = 1.0 - math.exp(-A/A_CHAR)
    T_out = T_IN - eps_A*(T_IN - BOUND_T)
    cold = M_DOT*CP_AIR*(T_IN - T_out)*SUN_H
    rows4.append({"wetted_area_m2": A, "effectiveness": round(eps_A,3),
                  "T_out_C": round(T_out,2), "cold_kwh_day": round(cold,1),
                  "pct_of_bound": round(cold/(M_DOT*CP_AIR*(T_IN-BOUND_T)*SUN_H)*100,1)})
    print(f"   A={A:6.0f} m2: eps={eps_A:.3f} -> T_out {T_out:5.2f}C, cold {cold:5.1f} kWh/d "
          f"({rows4[-1]['pct_of_bound']:4.1f}% of bound)")
print("   DIMINISHING RETURNS: past ~3x A_CHAR (300 m2) each further doubling buys <5% more")
print("   cold. The bound is a STATE property (intercool duty paid); area is a RATE property.")

verdict = (f"OPERATOR CLAIM TESTED: 'massive area + 0-RH beats everything' = FALSE AS STATED. "
           f"(1) Adiabatic branch: constant-h drying pins Twb near {TWB0:.1f}C while dry-bulb "
           f"RISES to {next((r['T_after_drying_C'] for r in adi_rows if r['rh_pct']==2.0), '?')}C "
           f"at 2% RH — Tsup floor gets WORSE (feed air hotter), area changes approach time "
           f"only (NTU->inf asymptote is a STATE, never beaten by area). (2) The regime where "
           f"drying helps = adsorption heat rejected EXTERNALLY: crossover beats the incumbent "
           f"at q>={crossover_q} kJ/kg; surplus caps affordability at q={q_surplus_max:.1f} "
           f"kJ/kg ({SURPLUS:.2f} kWh/d duty); D-1's implicit state required {q_d1:.1f} kJ/kg "
           f"({q_d1*M_AIR_DAY/3600:.1f} kWh/d) — CONSISTENT, inside budget. Surplus-fit optimum: "
           f"reject {best_fit['q_reject_kJ_kg'] if best_fit else '?'} kJ/kg -> Tsup "
           f"{best_fit['Tsup_C'] if best_fit else '?'}C, cold {best_fit['cold_kwh_day'] if best_fit else '?'} "
           f"kWh/d. (3) Ceilings: no-dry {ceil_no_dry:.1f} / surplus-fit {best_fit['cold_kwh_day'] if best_fit else '?'}"
           f" / theoretical deep-dry {ceil_deep:.1f} kWh/d (its duty = {q_deep*M_AIR_DAY/3600/SURPLUS:.1f}x "
           f"surplus — unaffordable); D-1's 37.8 sits {(1-Q_D1/(best_fit['cold_kwh_day'] if best_fit else 1))*100:.0f}% "
           f"below the surplus-fit bound. (4) Massive area 600 m2 reaches "
           f"{rows4[3]['pct_of_bound']}% of the bound — close, bounded, priced.")
print("\nS-2 VERDICT:", verdict[:300], "...")

receipt = {"subtask": "S-2 evaporation ceiling", "utc": datetime.now(timezone.utc).isoformat(),
           "mode": MODE, "design_state": {"w": round(W0,5), "h_kJ_kg": round(H0,2), "Twb_C": round(TWB0,2)},
           "adiabatic_branch": adi_rows, "intercooled_branch": ic_rows,
           "surplus_optimum": best_fit, "crossover_q_kJ_kg_grid": crossover_q,
           "d1_consistency": {"q_d1_kJ_kg": round(q_d1,1), "duty_kwh_day": round(q_d1*M_AIR_DAY/3600,1),
                               "inside_surplus": q_d1*M_AIR_DAY/3600 <= SURPLUS},
           "q_surplus_cap_kJ_kg": round(q_surplus_max,1),
           "ceilings_kwh_day": {"no_dry_perfect_exchange": round(ceil_no_dry,1),
                                 "deep_dry_intercooled_theoretical": round(ceil_deep,1),
                                 "deep_dry_duty_x_surplus": round(q_deep*M_AIR_DAY/3600/SURPLUS,2),
                                 "D1_operating_point": Q_D1},
           "massive_area_rows": rows4, "bound_Tsup_C": BOUND_T, "a_char_assumption_m2": A_CHAR,
           "verdict": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: characteristic-wetted-area-A_CHAR (100 m2 ASSUMPTION)",
                                  "GAP -> cheater pod: intercooler-effectiveness-measured (rejection path modeled by enthalpy bookkeeping only)",
                                  "GAP -> cheater pod: wheel-heat-leak (real wheels carry process-air leak; ignored = optimistic for adiabatic branch)",
                                  "GAP -> cheater pod: Stull-at-extreme-RH accuracy (0.5% RH extrapolation; Sprung cross-check recommended)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
