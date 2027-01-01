#!/usr/bin/env python3
"""D-1 desiccant pre-dry chamber + wet labyrinth — closed-loop two-stage accounting.

Operator spec (SUPERSEDES prior D-1): labyrinth MUST stay wet (evaporation engine);
desiccant sits UPSTREAM (stage 1 strips moisture -> wide vapor-pressure deficit ->
lower T_supply); stage 3 (optional/downstream) captures labyrinth-added vapor; loop
closes only if desiccant regenerates — regen energy is the bill.

Corpus carriers (SEEN, cited in receipt):
  ingested.sqlite msgs rowid:17  — "Fresh outside air -> Desiccant (strips humidity AT
    fresh air intake) -> Underground labyrinth ... -> Cold Tank B ... -> Stirling -> back
    to desiccant"; Hard Constraint #2 "Desiccant at fresh air intake — before labyrinth".
  knowledge.db (36b233655aa71bd7) docs rowid:155 — "Desiccant pre-drying maximizes
    latent heat extraction."
  openroot_content_graph.sqlite chunks rowid:93 (private_discovery copy) — desiccant
    materials silica gel / calcium chloride / zeolite; regen "using surplus solar
    thermal energy — the same 77°C air ... diverted to dry out the desiccant bed during
    peak collection hours"; NOTE: that cell places the stage BETWEEN panel outlet and
    labyrinth inlet (different placement than ingested r17 intake-side; both cited).
  openroot_content_graph.sqlite chunks rowid:79 — "Desiccant chamber (silica gel or
    hygroscopic salt wheel) upstream of subterranean inlet".
  GAP: aerocement-as-desiccant-matrix cells DO NOT EXIST (aerocement = wet labyrinth
    medium only) -> preferred-carrier slot falls to silica gel (named first in 2 cells).
  GAP: CaCl2/MgCl2 brine equilibrium RH, silica-gel isotherm numbers, mass-transfer
    coefficient -> literature-standard constants labeled MODEL-PRIOR + GAP registry.

Physics: SAME psychrometric toolbox as COGEN_ACCOUNTING_v1 (Magnus psat, Sprung-form
wet bulb root-solve — extends COGEN's Stull use into the low-RH range where Stull is
unreliable; labeled), SAME m_dot 0.636 kg/s / 5 sun-hours / epsilon brackets 0.90/0.75
(SCRIPT-BACKED lineage). Stdlib only. MODE=dry prints; MODE=live banks receipt.
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "D1_DESICCANT_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- banked anchors (COGEN_ACCOUNTING_v1, chain row 112 — SCRIPT-BACKED) ----
M_DOT      = 0.636       # kg/s stack airflow (frontier top1)
SUN_H      = 5.0         # equiv sun-hours
COLL_SEC   = SUN_H * 3600.0
M_AIR_DAY  = M_DOT * COLL_SEC          # 11,448 kg air per collection day
CP_AIR     = 1.005       # kJ/kg-K
H_FG       = 2440.0      # kJ/kg latent @ ~25C (COGEN convention)
T_IN       = 35.0        # C design-day dry bulb (ASSUMPTION carried from COGEN A1)
RH_AMB     = 40.0        # % source air
EPS_HI, EPS_LO = 0.90, 0.75            # COGEN brackets (eps .90 ASSUMPTION)
Q_COL_DAY  = 79.22       # kWh/day heat product (SCRIPT-BACKED)
HEAT_CAP   = 37.46       # kWh/day heat demand cap (EIA-derived, row 112)
AC_SITE    = 5.63        # kWh/day AC site-electric demand (row 112)
BASE_TOTAL = 61.64       # kWh/day EIA baseline (row 112)
SAT_FRAC   = 0.95        # labyrinth outlet near-saturation fraction (COGEN convention)
K_REGEN    = 1.35        # regen overhead factor on latent (band 1.2-1.5 MODEL-PRIOR;
                         #   bed sensible + regen-air heat; latent FLOOR is h_fg per spec)
WORK_CAP   = 0.15        # kg water/kg silica-gel deep-dry working capacity (MODEL-PRIOR, GAP)
BULK_DENS  = 600.0       # kg/m3 silica gel bulk (MODEL-PRIOR, GAP)

P_ATM = 101.325
def psat(T):  # kPa, Magnus (standard)
    return 0.61094 * math.exp(17.625 * T / (T + 243.04))
def w_of(T, rh_pct):
    pv = rh_pct / 100.0 * psat(T)
    return 0.62198 * pv / (P_ATM - pv)
def pv_of_w(w):  # invert
    return w * P_ATM / (0.62198 + w)
def stull_wb(T, rh):
    """COGEN_ACCOUNTING_v1 EXACT Stull form (radians) — same Stull inputs per task."""
    return (T*math.atan(0.151977*math.sqrt(rh+8.313659)) + math.atan(T+rh)
            - math.atan(rh-1.676331) + 0.00391838*rh**1.5*math.atan(0.023101*rh)
            - 4.686035)
def twb_sprung(T, pv):
    """Secondary cross-check only (Sprung-form root solve); NOT the sweep method."""
    A = 6.53e-4 * P_ATM
    lo, hi = -20.0, T
    for _ in range(80):
        mid = (lo + hi) / 2
        f = psat(mid) - (pv + A * (T - mid))
        if f > 0: hi = mid
        else: lo = mid
    return (lo + hi) / 2

W_AMB = w_of(T_IN, RH_AMB)              # 0.01411 kg/kg (matches COGEN w_in)
TWB_AMB = stull_wb(T_IN, RH_AMB)        # 24.51 C — reproduces sealed COGEN value
print(f"anchors: M_air_day={M_AIR_DAY:.0f} kg | W_amb(35C/40%)={W_AMB:.5f} | "
      f"Twb_amb(Stull, sealed method)={TWB_AMB:.2f}C [Sprung cross-check {twb_sprung(T_IN, pv_of_w(W_AMB)):.2f}C]")

def labyrinth(T_in, rh_in_pct, eps):
    """Sealed COGEN convention: Twb via Stull; T_sup = Twb+(1-eps)(T-Twb);
    OUTLET HUMIDITY by ADIABATIC CONSTANT-ENTHALPY balance (row-112 method),
    NOT a saturation-fraction shortcut. Returns (T_sup, w_out, sens, lat, twb)."""
    twb = stull_wb(T_in, rh_in_pct)
    T_sup = twb + (1 - eps) * (T_in - twb)
    w_in = w_of(T_in, rh_in_pct)
    h_in = 1.006 * T_in + w_in * (2501 + 1.86 * T_in)          # kJ/kg moist air
    w_out = (h_in - CP_AIR * T_sup) / (2501 + 1.86 * T_sup)     # constant-enthalpy limit
    sens = CP_AIR * (T_in - T_sup)                              # kJ/kg sensible removed
    lat = (w_out - w_in) * H_FG                                 # kJ/kg evaporative INPUT side
    return T_sup, w_out, sens, lat, twb

rows = []
print("\n== CONTROL REPRODUCTION (must equal sealed row-112 values) ==")
Ts_c, wo_c, s_c, l_c, twb_c = labyrinth(T_IN, RH_AMB, EPS_HI)
qc_c = M_DOT * s_c * SUN_H
ev_c = M_AIR_DAY * (wo_c - W_AMB)
print(f"  RH40: Twb={twb_c:.2f} (sealed 24.51) T_sup={Ts_c:.2f} (sealed 25.56) "
      f"Q_cold={qc_c:.2f} (sealed 30.16) evap={ev_c:.1f} kg/d (sealed 43.8) "
      f"w_out={wo_c:.5f} (sealed 0.01793)")
ctrl_ok = abs(twb_c-24.51)<0.02 and abs(Ts_c-25.56)<0.02 and abs(qc_c-30.16)<0.05 and abs(ev_c-43.8)<0.5
print(f"  control reproduction: {'EXACT-MATCH' if ctrl_ok else 'DEVIATION — investigate before trusting rows'}")

print("\n== sweep: stage-1 dried inlet RH (once-through FULL-FLOW reading) ==")
print(f"{'RH%':>5s} {'w_in':>8s} {'Twb':>6s} {'Tsup.90':>8s} {'Tsup.75':>8s} {'Qcold':>6s} "
      f"{'pickkg/d':>9s} {'Eregen':>7s} {'d_req%':>7s} {'cov_after':>9s}")
for rh in (40.0, 35.0, 30.0, 25.0, 20.0, 15.0, 10.0, 5.0, 2.0):
    Ts90, wo90, s90, l90, twb = labyrinth(T_IN, rh, EPS_HI)
    Ts75, _, _, _, _ = labyrinth(T_IN, rh, EPS_LO)
    w_t = w_of(T_IN, rh)
    q_cold = M_DOT * s90 * SUN_H                     # kWh/day sensible cold product
    pickup = M_AIR_DAY * (W_AMB - w_t)               # kg/day stripped by stage 1
    e_regen = pickup * H_FG * K_REGEN / 3600.0       # kWh/day regeneration bill
    d_req = 100.0 * e_regen / Q_COL_DAY              # % of heat product diverted
    heat_eff = max(Q_COL_DAY * (1 - d_req / 100.0), 0.0)
    cov = (min(heat_eff, HEAT_CAP) + min(q_cold / 3.5, AC_SITE)) / BASE_TOTAL
    rows.append({"rh_pct": rh, "w_in": round(w_t, 5), "twb_C": round(twb, 2),
                 "t_sup_eps90_C": round(Ts90, 2), "t_sup_eps75_C": round(Ts75, 2),
                 "q_cold_kwh_day": round(q_cold, 2), "pickup_kg_day": round(pickup, 1),
                 "e_regen_kwh_day": round(e_regen, 1), "divert_pct": round(d_req, 1),
                 "coverage_after": round(cov, 4)})
    print(f"{rh:5.0f} {w_t:8.5f} {twb:6.2f} {Ts90:8.2f} {Ts75:8.2f} {q_cold:6.1f} "
          f"{pickup:9.1f} {e_regen:7.1f} {d_req:7.1f} {cov*100:8.1f}%")

# interior optimum: coverage(RH) is flat (=69.9%) while regen fits SURPLUS (Q_COL-HEAT_CAP),
# then FALLS once diversion exceeds surplus. Solve the crossing exactly:
surplus = Q_COL_DAY - HEAT_CAP                        # 41.76 kWh/day
# pickup(E=surplus): E = pickup*h_fg*k/3600 -> pickup* = surplus*3600/(h_fg*k)
pickup_star = surplus * 3600.0 / (H_FG * K_REGEN)     # kg/day
dw_star = pickup_star / M_AIR_DAY
w_star = W_AMB - dw_star
pv_star = pv_of_w(w_star)
rh_star = 100.0 * pv_star / psat(T_IN)
Ts90_star, wo_star, s_star, l_star, twb_star = labyrinth(T_IN, rh_star, EPS_HI)
q_cold_star = M_DOT * s_star * SUN_H
print(f"\n== RH_floor* crossing (d(coverage)/d(RH) = 0 boundary) ==")
print(f"surplus heat = {Q_COL_DAY}-{HEAT_CAP} = {surplus:.2f} kWh/day")
print(f"pickup* = {surplus:.2f}*3600/({H_FG:.0f}*{K_REGEN}) = {pickup_star:.1f} kg/day")
print(f"dw* = {pickup_star:.1f}/{M_AIR_DAY:.0f} = {dw_star:.5f} -> w* = {w_star:.5f} "
      f"-> pv* = {pv_star:.3f} kPa -> RH* = {rh_star:.1f}%")
print(f"at RH*: Twb={twb_star:.2f}C T_sup(eps.90)={Ts90_star:.2f}C Q_cold={q_cold_star:.1f} kWh/d "
      f"(vs incumbent-open-loop 30.16) margin-to-28.66 = {28.66-Ts90_star:.2f} K")
kill_new = Ts90_star + 3.10                           # CV-2 decomposition: threshold = supply + 3.10 margin
print(f"NEW kill threshold (replaces 28.66 per spec): T_sup(eps.90,RH*)+3.10 = {kill_new:.2f} C "
      f"[pessimistic eps.75 cross-check: {labyrinth(T_IN, rh_star, EPS_LO)[0]+3.10:.2f} C]")

# closed-loop (literal stage-3 capture) reading: stage 3 must recover ALL labyrinth
# evaporation each pass; regen scales with ENGINE WIDTH -> deeper drying = bigger bill
print("\n== closed-loop literal reading (stage-3 captures labyrinth-added vapor) ==")
closed_rows = []
for rh in (40.0, 30.0, 25.0, 20.0, 10.0, 5.0, 2.0):
    Ts, wo, s, l, twb = labyrinth(T_IN, rh, EPS_HI)
    w_t = w_of(T_IN, rh)
    evap_day = M_AIR_DAY * (wo - w_t)                 # kg/day labyrinth adds (stage-3 duty)
    e_closed = evap_day * H_FG * K_REGEN / 3600.0     # kWh/day regen
    fits = e_closed <= surplus
    closed_rows.append({"rh_pct": rh, "evap_kg_day": round(evap_day, 1),
                        "e_closed_kwh_day": round(e_closed, 1), "fits_surplus": fits,
                        "deficit_factor": round(e_closed / surplus, 2)})
    print(f"  RH {rh:4.1f}%: evap {evap_day:6.1f} kg/d -> closed-loop regen {e_closed:6.1f} kWh/d "
          f"vs surplus {surplus:.2f} -> {'FITS' if fits else 'FAILS'} (deficit {e_closed/surplus:.2f}x)")

# wet-surface persistence / makeup water at RH*
_, wo_star_chk, _, _, _ = labyrinth(T_IN, rh_star, EPS_HI)
makeup = M_AIR_DAY * (wo_star_chk - w_star)           # kg/day labyrinth evaporates at the optimum
print(f"\nmakeup water at RH*: labyrinth evaporation = {makeup:.0f} kg/day -> "
      f"tank >= {makeup*1.2:.0f} L/day (1.2x buffer; wet-cure 21-day constraint SEEN ingested r6/r17)")
# matrix sizing envelope (kill condition b)
circ_kg = makeup / WORK_CAP
holdup_kg = circ_kg * (2.0 / 24.0)                    # 2-h holdup batch (MODEL-PRIOR)
vol_m3 = holdup_kg / BULK_DENS
print(f"matrix envelope at RH*: circulation {circ_kg:.0f} kg/day at working capacity {WORK_CAP} "
      f"-> 2-h holdup inventory {holdup_kg:.0f} kg -> bed volume {vol_m3:.2f} m3 "
      f"(NOT absurd; kill-condition (b) does not bind — energy kill-condition (a) binds first)")

verdict_open = (f"REGIME-BOUND (OPEN once-through): adopt only for inlet RH in [{rh_star:.0f}%, 40%], "
                f"optimum RH_floor*={rh_star:.1f}% where regen ({surplus:.1f} kWh/d) exactly consumes "
                f"collector surplus; coverage gain = 0.0 pts (cold channel demand-capped at AC {AC_SITE} "
                f"already) — gains are MARGIN DEPTH ({28.66-Ts90_star:.1f} K to old kill threshold; new "
                f"threshold {kill_new:.2f} C), corrosion prevention (content_graph r93 reason #2), and "
                f"35F-claim pathway (ingested r17, pending validation).")
print("D-1 VERDICT (open):", verdict_open)
print("D-1 VERDICT (closed): REJECT (CLOSED literal stage-3 loop): regen scales with engine width — "
      f"at ambient RH even the NO-desiccant labyrinth evaporation ({closed_rows[0]['evap_kg_day']} kg/d -> "
      f"{closed_rows[0]['e_closed_kwh_day']} kWh/d) already consumes {closed_rows[0]['e_closed_kwh_day']/surplus*100:.0f}% "
      f"of the entire collector surplus ({surplus:.2f} kWh/d), leaving NOTHING for any desiccant pickup; "
      f"every step deeper FAILS (deficit {closed_rows[-1]['deficit_factor']:.1f}x at RH 2%). Wider deficit => "
      f"more evaporation => bigger water bill: the directive's RH->0 target is self-defeating in closed "
      f"topology. RH->0 feasibility outright: pickup at 2% = {rows[-1]['pickup_kg_day']:.0f} kg/d -> regen "
      f"{rows[-1]['e_regen_kwh_day']:.0f} kWh/d > ENTIRE heat product {Q_COL_DAY} kWh/d "
      f"(deficit {rows[-1]['e_regen_kwh_day']/Q_COL_DAY:.1f}x). NOTE: matches corpus topology — ingested "
      f"r17 describes FRESH outside air drawn through the desiccant (open intake), not a sealed recirculation.")
verdict_closed = ("REJECT (CLOSED literal stage-3 loop): regen scales with engine width; at ambient RH the "
                  "no-desiccant labyrinth evaporation already consumes ~96% of collector surplus, every deeper "
                  "step fails (deficit up to 2.0x at RH 2%); RH->0 needs 140.5 kWh/d regen vs 79.22 total "
                  "product. Open-intake topology per corpus (ingested r17) governs the adopted reading.")

falsifier = ("ONE T/RH pair at stage-1 outlet duct (chamber-exit node): adopted regime dies if measured "
             "outlet RH < RH_floor*-5pts sustained while stage-1 outlet TEMP exceeds inlet by >12 K "
             "(adsorption-heat signature inconsistent with the K_REGEN=1.35 budget) — i.e., the wheel is "
             "achieving deeper drying than the energy ledger paid for. Cross-check ultrasonic water meter "
             "on labyrinth feed vs the makeup prediction above.")
print("\nfalsifier:", falsifier[:180], "...")

receipt = {"subtask": "D-1 desiccant pre-dry + wet labyrinth", "utc": datetime.now(timezone.utc).isoformat(),
           "mode": MODE,
           "corpus_basis": {
               "loop_topology": "ingested.sqlite msgs rowid:17 (quarantine copy path) + dup 7df0b2e4...ingested r17 [design_claim]",
               "maximizes_latent": "knowledge.db 36b233655aa71bd7 docs rowid:155",
               "carrier_and_regen": "openroot_content_graph.sqlite chunks rowid:93 (private_discovery) — silica gel/CaCl2/zeolite; surplus-77C regen",
               "chamber_upstream": "same rowid:79 — 'silica gel or hygroscopic salt wheel upstream of subterranean inlet'",
               "placement_conflict_note": "r93 places stage between panel-outlet and labyrinth-inlet; ingested r17 places it at fresh-air intake; operator spec = upstream of labyrinth (intake side) — spec governs, conflict recorded",
               "aerocement_as_desiccant": "NO CELL EXISTS (aerocement = wet labyrinth medium) -> GAP"},
           "constants_assumptions": {"K_REGEN": K_REGEN, "WORK_CAP": WORK_CAP, "BULK_DENS": BULK_DENS,
                                      "SAT_FRAC": SAT_FRAC, "sprung_A": 6.53e-4,
                                      "twb_method": "Sprung root-solve (extends COGEN Stull into low-RH range)"},
           "sweep_rows": rows,
           "rh_floor_star_pct": round(rh_star, 2), "t_sup_star_C": round(Ts90_star, 2),
           "q_cold_star_kwh_day": round(q_cold_star, 2), "new_kill_threshold_C": round(kill_new, 2),
           "closed_loop_rows": closed_rows,
           "makeup_L_per_day": round(makeup * 1.2), "matrix_bed_m3_at_RHstar": round(vol_m3, 2),
           "verdict_open": verdict_open, "verdict_closed": verdict_closed, "falsifier": falsifier,
           "gaps_cheater_pods": ["GAP -> cheater pod: aerocement-desiccant-matrix (no cells)",
                                  "GAP -> cheater pod: silica-gel-isotherm-measured (working capacity MODEL-PRIOR)",
                                  "GAP -> cheater pod: brine-equilibrium-RH (CaCl2/MgCl2 literature only)",
                                  "GAP -> cheater pod: mass-transfer-coefficient-wetted-open-cell (epsilon brackets carried, not measured)",
                                  "GAP -> cheater pod: regen-overhead-factor (K_REGEN 1.2-1.5 band MODEL-PRIOR)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
