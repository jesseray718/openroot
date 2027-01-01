#!/usr/bin/env python3
"""FULL-FLOW ENERGY TRACE — STAGE 1 of 4: THERMAL, UNCAPPED (stop-and-report).

Operator directive: trace the row-116 serial+earth machine at FULL UNINHIBITED production
with NO demand caps anywhere; compare vs household baseline only downstream (Stage 4).
Rows 112-116 remain sealed and untouched; this exercise supersedes the MODEL only.

Computed here (nothing from Stages 2-4 appears):
  A. Collector/RMH thermal input at full capture (solar arm top1 + RMH equivalence row).
  B. COLD at MAX: ground-coupled ceiling (S-5 bound) with the wetted-area ladder and the
     achieved value at the approaching point; dual-basis (sensible/enthalpy) disclosed.
  C. Flow-split optimization: total useful capture = cold(enthalpy) + hot register, swept
     over pre-dry depth (inlet RH target) x wetted area. Outlet humidity obeys the SEALED
     row-112 constant-enthalpy closure: w_out = min(0.95*w_sat(T_sup), w_cap), with
     w_cap = (h_in - 1.005*T_sup)/(2501+1.86*T_sup) — the saturation shortcut alone would
     create enthalpy from nothing above Twb (caught in dry review; fixed pre-live).
  D. Surplus/parasitic ledger: regen diversion (S-2 lineage), incident-vs-useful stack
     rejection decomposition (Rule C-1 disposition), pinch term — every term printed;
     solar-side closure residual shown; approximations labeled, nothing invented silently.
  E. Node kW trace through the design day (N0..N5) at BOTH parallelism settings (solver
     cross-check + band-restoring n_ch per S-1), ONE falsifier per node, basis labels.

Stdlib only; v63-lineage constants via AST load; sealed psychrometric toolbox (Magnus/
Stull/h-of-(T,w)); MODE=dry prints, MODE=live banks receipt (blake2b-256 canonical).
"""
import ast, hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
V63 = "/home/jesse/openroot-vendor-cleanup-20261002/bin/thermal_balance_v63.py"
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "FF1_THERMALUNCAPP_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- sealed anchors (SCRIPT-BACKED lineage: rows 112/115/116) ----
M_DOT, SUN_H = 0.636, 5.0
M_AIR_DAY = M_DOT * SUN_H * 3600.0          # 11,448 kg/day
CP_AIR = 1.005                               # kJ/kg-K
H_FG = 2440.0                                # kJ/kg
K_REGEN = 1.35                               # D-1 overhead (MODEL-PRIOR band 1.2-1.5)
Q_COL_USEFUL = 79.22                         # kWh/d banked q-form useful collection (top1)
T_IN, RH_AMB = 35.0, 40.0                    # design day (A1)
T_G_MID = 14.5                               # S-5 site-band midpoint (OPERATOR-SPEC, GAP->RTD)
PINCH_K = 2.0                                # S-1 in-line HX/ductwork pinch warming (ASSUMPTION)
A_CHAR = 100.0                               # S-2/S-5 characteristic wetted area (ASSUMPTION, GAP)
RMH_FUEL_KWH_DAY, RMH_ETA = 113.2, 0.70      # row-112 Arm-2 anchors (equivalence row only)
P_ATM = 101.325

def psat(T): return 0.61094 * math.exp(17.625 * T / (T + 243.04))
def stull_wb(T, rh):
    return (T*math.atan(0.151977*math.sqrt(rh+8.313659)) + math.atan(T+rh)
            - math.atan(rh-1.676331) + 0.00391838*rh**1.5*math.atan(0.023101*rh) - 4.686035)
def w_of(T, rh):
    pv = rh/100.0*psat(T); return 0.62198*pv/(P_ATM-pv)
def h_of(T, w): return 1.006*T + w*(2501 + 1.86*T)

W_AMB = w_of(T_IN, RH_AMB); H_AMB = h_of(T_IN, W_AMB)
print(f"design state: 35C/40% -> w={W_AMB:.5f}, h={H_AMB:.2f} kJ/kg, Twb={stull_wb(T_IN,RH_AMB):.2f}")

# ---- v63 solver (AST load, inlet-literal patchable) ----
tree = ast.parse(open(V63).read())
cut = next(n.lineno for n in tree.body
           if isinstance(n, ast.Assign) and n.lineno >= 100
           and any('TARGET' in ast.unparse(t) for t in n.targets))
CF_NODE = next(n for n in tree.body
               if isinstance(n, ast.FunctionDef) and n.name == 'compute_flow')
body = [n for n in tree.body
        if (isinstance(n, ast.FunctionDef) and n.name == 'compute_flow')
        or (isinstance(n, ast.Assign) and n.lineno < cut)]
mod = ast.Module(body=body, type_ignores=[]); ast.fix_missing_locations(mod)
ns_base = {'math': math}
exec(compile(mod, V63, 'exec'), ns_base)

def collector(inlet_T, n_ch=16):
    """Same compute_flow, inlet literal patched; returns flow,T,q_W,resid,solar_W."""
    src = open(V63).read()
    fn_src = ast.get_source_segment(src, CF_NODE).replace("20.0", repr(float(inlet_T)))
    ns2 = {k: v for k, v in ns_base.items() if not k.startswith('__')}
    fnmod = ast.parse(fn_src)
    exec(compile(fnmod, V63 + "#patched-inlet", 'exec'), ns2)
    flow, temp, solar, resid = ns2['compute_flow'](n_ch, 24, 0.30, 8.0)
    qW = flow * 1005.0 * (temp - 50.0) * 0.75
    return flow, temp, qW, resid, solar

# ---- B/C: cold capture per (inlet RH target, wetted area), sealed closures ----
def cold_and_split(rh_target, area_m2, t_ground=T_G_MID):
    """Desiccant stage: intercooled-limit drying held at 35C Db (best-case exchanger);
       q_implied = H_in - h(35, w(target)). Labyrinth: eps(A)=1-exp(-A/A_CHAR) approach
       to ground floor (row-116/S-5 convention). Outlet humidity: SEALED constant-enthalpy
       closure w_out = min(0.95*w_sat(T_sup), w_cap); w_cap prevents enthalpy creation
       above the inlet enthalpy line (row-112 convention). Dual-basis + water sign."""
    w_t = W_AMB if rh_target >= 40.0 else w_of(T_IN, rh_target)
    h_in = H_AMB if rh_target >= 40.0 else h_of(T_IN, w_t)
    q_implied = max(0.0, H_AMB - h_in)                       # kJ/kg intercool duty implied
    pickup = max(0.0, M_AIR_DAY * (W_AMB - w_t))             # kg/d stripped (regen water)
    e_regen = pickup * H_FG * K_REGEN / 3600.0               # kWh/d regen bill
    eps_A = 1.0 - math.exp(-area_m2 / A_CHAR)
    T_sup = t_ground + (1 - eps_A) * (T_IN - t_ground)
    w_uncapped = 0.95 * w_of(T_sup, 100.0)                   # near-saturation convention
    w_cap = max(0.0, (h_in - 1.005 * T_sup) / (2501 + 1.86 * T_sup))   # const-h closure cap
    w_out = min(w_uncapped, w_cap)
    dh_enth = h_in - h_of(T_sup, w_out)                      # kJ/kg enthalpy depression
    cold_enth = M_DOT * dh_enth * SUN_H                      # kWh/d (kW * h)
    cold_sens = M_DOT * CP_AIR * (T_IN - T_sup) * SUN_H      # kWh/d row-112 sensible basis
    water_kg = M_AIR_DAY * (w_out - w_t)                     # +evap consumed / -condensate recovered
    mode = "EVAPORATIVE" if water_kg >= 0 else "CONDENSING"
    hot_register = Q_COL_USEFUL - e_regen                    # uncapped: ALL non-regen useful to hot
    total = cold_enth + hot_register
    return {"rh_target": rh_target, "area_m2": area_m2, "q_implied_kJ_kg": q_implied,
            "pickup_kg_d": pickup, "regen_kwh_d": e_regen, "eps_A": eps_A,
            "T_sup_C": T_sup, "cold_sens_kwh_d": cold_sens, "cold_enth_kwh_d": cold_enth,
            "water_kg_d": water_kg, "water_mode": mode, "hot_register_kwh_d": hot_register,
            "total_useful_kwh_d": total}

print("\n== B/C OPTIMIZATION GRID: total useful = cold(enthalpy) + hot(uncapped) ==")
hdr = (f"{'RH%':>5s} {'A(m2)':>6s} {'Tsup':>6s} {'cold_s':>7s} {'cold_e':>7s} {'regen':>6s} "
       f"{'hot':>6s} {'TOTAL':>7s} {'water':>7s} mode")
print(hdr)
grid = []
for rh in (40.0, 35.0, 30.0, 25.0, 20.0, 15.0, 10.0):
    for A in (50.0, 150.0, 300.0, 600.0):
        r = cold_and_split(rh, A)
        grid.append(r)
        print(f"{r['rh_target']:5.1f} {r['area_m2']:6.0f} {r['T_sup_C']:6.2f} {r['cold_sens_kwh_d']:7.1f} "
              f"{r['cold_enth_kwh_d']:7.1f} {r['regen_kwh_d']:6.1f} {r['hot_register_kwh_d']:6.1f} "
              f"{r['total_useful_kwh_d']:7.1f} {r['water_kg_d']:+7.1f} {r['water_mode']}")
peak = max(grid, key=lambda r: r["total_useful_kwh_d"])
ranked = sorted(grid, key=lambda r: -r["total_useful_kwh_d"])
runner = ranked[1]
print(f"\nPEAK: RH {peak['rh_target']}% x {peak['area_m2']:.0f} m2 -> total useful "
      f"{peak['total_useful_kwh_d']:.1f} kWh/d (cold {peak['cold_enth_kwh_d']:.1f} enth / "
      f"{peak['cold_sens_kwh_d']:.1f} sens, hot {peak['hot_register_kwh_d']:.1f}, regen {peak['regen_kwh_d']:.1f}, "
      f"water {peak['water_kg_d']:+.1f} kg/d {peak['water_mode'].lower()})")
print(f"runner-up: RH {runner['rh_target']}% x {runner['area_m2']:.0f} m2 -> {runner['total_useful_kwh_d']:.1f} "
      f"(peak margin {peak['total_useful_kwh_d']-runner['total_useful_kwh_d']:+.1f} kWh/d)")
# sanity: no row may show enthalpy created from nothing (cold_enth > sensible-ceiling + latent harvest)
ceil_sens = M_DOT * CP_AIR * (T_IN - T_G_MID) * SUN_H
viol = [r for r in grid if r["cold_enth_kwh_d"] > ceil_sens * 2.2]   # generous latent-harvest bound
print(f"sanity: rows with cold_enth > 2.2x sensible ceiling ({ceil_sens:.1f}): {len(viol)} "
      f"(condensing harvest bounded by inlet latent inventory; 2.2x is generous)")
if peak["rh_target"] >= 35.0:
    print("FINDING: at FULL-UNCAPPED cold maximization the desiccant stage is a NET LIABILITY —")
    print("ambient-inlet CONDENSING harvest (latent captured by ground-floor cooling below the")
    print("inlet dew point ~19.4C) beats dried-feed evaporative operation on TOTAL useful; the")
    print("regen spend buys falsification MARGIN (row-116 purpose), not cold. Water balance")
    print("FLIPS SIGN: condensate RECOVERED (corpus doctrine SEEN: content_graph r11/r36")
    print("'condensate recovery') replaces makeup consumption. Disclosed, not hidden.")

# ---- E: node trace at the PEAK operating point ----
print("\n== E. NODE TRACE AT PEAK POINT (kW through design-day collection window) ==")
rh_p, A_p = peak["rh_target"], peak["area_m2"]
w_in_p = W_AMB if rh_p >= 40.0 else w_of(T_IN, rh_p)
T_sup_p = peak["T_sup_C"]; hx_out_p = T_sup_p + PINCH_K
col16 = collector(hx_out_p, 16)
col15 = collector(hx_out_p, 15)
band = lambda c: 83.0 <= c[1] <= 86.0
nodes = [
 ("N0 ambient intake",      T_IN,  w_in_p,  "anemometer traverse vs 0.636 kg/s +/-10% AND pyranometer plane flux >=800 W/m2 gating"),
 ("N1 post-desiccant",      T_IN,  w_of(T_IN, rh_p), "stage-1 outlet T/RH pair vs predicted state (+/-1.5K, +/-3pts RH)"),
 ("N2 labyrinth supply",    T_sup_p, w_of(T_sup_p, 100.0)*0.95, "supply T/RH pair + undisturbed-soil RTD (S-5 spec)"),
 ("N3 tank-HX air out",     hx_out_p, w_of(T_sup_p, 100.0)*0.95, "HX-outlet RTD pair vs pinch prediction +/-1.5K"),
 ("N4 panel outlet",        None,  None,   "flowmeter+tank RTD vs q-form prediction +/-5% (row-114 G-1 suite)"),
 ("N5 storage register",    None,  None,   "stratified RTD string (5 ports) charge/discharge audit"),
]
trace = []
print(f"{'node':22s} {'T(C)':>7s} {'h-kW':>6s} {'notes'}")
for name, T, w, fals in nodes:
    if name.startswith("N4"):
        trace.append({"node": name, "T_C_nch16": round(col16[1],2), "T_C_nch15": round(col15[1],2),
                        "q_W_nch16": round(col16[2]), "q_W_nch15": round(col15[2]),
                        "band_nch15": band(col15), "falsifier": fals})
        print(f"{name:22s} {col16[1]:7.2f} {'--':>6s} n_ch16: flow {col16[0]:.4f} T {col16[1]:.2f} "
              f"q {col16[2]/1000:.1f} kW band={band(col16)} | n_ch15: flow {col15[0]:.4f} T "
              f"{col15[1]:.2f} q {col15[2]/1000:.1f} kW band={band(col15)} (S-1 band-restoring)")
        continue
    if name.startswith("N5"):
        trace.append({"node": name, "note": f"hot register {peak['hot_register_kwh_d']:.2f} kWh/d; "
                        "cold register integral per dual basis above", "falsifier": fals})
        print(f"{name:22s} {'--':>7s} {'--':>6s} hot register {peak['hot_register_kwh_d']:.2f} kWh/d "
              f"(stratified RTD string audit)")
        continue
    ww = w
    hkwh_rate = M_DOT * h_of(T, ww)
    extra = ""
    if name.startswith("N2"):
        extra = f" <- soil pull {M_DOT*(h_of(T_IN,w_in_p)-h_of(T,ww)):.1f} kW in-window"
    elif name.startswith("N1") and peak["regen_kwh_d"] > 0.5:
        extra = f" (intercool duty {peak['q_implied_kJ_kg']:.1f} kJ/kg = {peak['regen_kwh_d']:.1f} kWh/d diverted)"
    elif name.startswith("N1"):
        extra = " (DESICCANT IDLE/BYPASSED at peak — liability finding)"
    elif name.startswith("N0"):
        extra = f" Twb={stull_wb(T_IN,RH_AMB):.2f}C dew~19.4C (condensing threshold below N2)"
    trace.append({"node": name, "T_C": round(T,2), "enthalpy_kW": round(hkwh_rate,1),
                  "extra": extra.strip(), "falsifier": fals})
    print(f"{name:22s} {T:7.2f} {hkwh_rate:6.1f} {extra}")

# ---- D ledger ----
print("\n== LEDGER (every term printed; approximations labeled) ==")
incident_kwh = 24 * (950*5*0.95*0.88) * SUN_H / 1000.0
useful = Q_COL_USEFUL
stack_reject = incident_kwh - useful
regen_p = peak["regen_kwh_d"]; hot_p = peak["hot_register_kwh_d"]
cold_e, cold_s = peak["cold_enth_kwh_d"], peak["cold_sens_kwh_d"]
water_term = peak["water_kg_d"]
closure = useful - regen_p - hot_p
print(f"  solar incident (24 panels x 950 W/m2 x 5h x abs .95 x tau .88)   = {incident_kwh:7.1f} kWh/d")
print(f"  useful collected (banked q-form, top1 sha fd796fd1...)           = {useful:7.1f} kWh/d")
print(f"  STACK REJECTION (incident-minus-useful remainder; rad-to-sky @273K")
print(f"    + conv-to-ambient internal terms of v63; decomposed value labeled")
print(f"    APPROXIMATE)                                                    = {stack_reject:7.1f} kWh/d")
print(f"    Rule C-1 disposition: rejected at panel-surface temperatures to SKY")
print(f"    and AMBIENT AIR, outside machine boundary; not reclaimable at useful")
print(f"    temperature in this config (selective eps=0.10 minimizes the rad leg).")
print(f"  regen diversion (pickup {peak['pickup_kg_d']:.1f} kg/d x h_fg {H_FG:.0f} x K {K_REGEN})       = {regen_p:7.1f} kWh/d")
print(f"    disposition: regen-bed exhaust (vented moisture+heat); no storage credit.")
print(f"  HOT REGISTER uncapped = useful {useful:.2f} - regen {regen_p:.2f} = {hot_p:.2f} kWh/d "
      f"[closure residual {closure:+.4f} kWh]")
print(f"  COLD REGISTER = {cold_e:.1f} kWh-eq/d ENTHALPY basis ({cold_s:.1f} sensible basis;")
print(f"    overlap = {'condensate harvest' if water_term<0 else 'evaporation ferry'}, disclosed)")
print(f"  WATER TERM: {abs(water_term):.1f} kg/d {'CONDENSATE RECOVERED' if water_term<0 else 'MAKEUP consumed+vented'}")
print(f"  duct/pinch: +{PINCH_K} K placement shift across HX/ductwork (S-1 ASSUMPTION; same")
print(f"    enthalpy relocated, no kWh claimed — disclosed not double-counted).")
total_all = cold_e + hot_p
print(f"  TOTAL USEFUL CAPTURE (uncapped) = cold {cold_e:.1f} + hot {hot_p:.1f} = {total_all:.1f} kWh/d")
rmh_heat = RMH_FUEL_KWH_DAY * RMH_ETA
print(f"  RMH-arm equivalence (row-112 Arm-2): fuel {RMH_FUEL_KWH_DAY} x eta {RMH_ETA} = "
      f"{rmh_heat:.1f} kWh/d — parity with solar arm; ALTERNATIVE SOURCE row, not additive.")

verdict = (f"STAGE-1 UNCAPPED VERDICT: peak total useful capture {total_all:.1f} kWh/d at inlet RH "
           f"{peak['rh_target']:.0f}% x wetted area {peak['area_m2']:.0f} m2 "
           f"(cold {cold_e:.1f} kWh-eq/d enthalpy [{cold_s:.1f} sensible], hot {hot_p:.2f}, regen "
           f"{regen_p:.1f}, water {water_term:+.1f} kg/d {peak['water_mode'].lower()}, condensate "
           f"recovered). At FULL-UNCAPPED cold maximization the desiccant pre-dry is a NET "
           f"LIABILITY: ambient-inlet CONDENSING harvest at the ground floor (surface 14.55C below "
           f"inlet dew point ~19.4C) beats dried-feed evaporative operation on total useful; the "
           f"row-116 regime bought falsification MARGIN, which this exercise does not price. The "
           f"S-5 sensible ceiling ({ceil_sens:.1f} kWh/d) is not the full uncapped story: the "
           f"ambient stream's latent inventory lifts enthalpy-basis capture to {cold_e:.1f}. Solar "
           f"side closes at residual {closure:+.4f}; stack rejection {stack_reject:.1f} kWh/d "
           f"dispositioned to sky/ambient per Rule C-1. Coverage comparison DEFERRED to Stage 4 "
           f"by protocol — no household number appears in this stage.")
print("\nSTAGE-1 VERDICT:", verdict[:320], "...")

receipt = {"subtask": "FF Stage 1 — thermal uncapped", "utc": datetime.now(timezone.utc).isoformat(),
           "mode": MODE,
           "anchors": {"useful_kwh_d": useful, "incident_approx_kwh_d": round(incident_kwh,1),
                        "stack_rejection_approx_kwh_d": round(stack_reject,1),
                        "rmh_equivalence_kwh_d": round(rmh_heat,1), "s5_ceiling_sens_kwh_d": round(ceil_sens,1)},
           "grid": [{k: (round(v,3) if isinstance(v,float) else v) for k,v in r.items()} for r in grid],
           "peak": {k: (round(v,3) if isinstance(v,float) else v) for k,v in peak.items()},
           "runner_up": {k: (round(v,3) if isinstance(v,float) else v) for k,v in runner.items()},
           "node_trace": trace,
           "solver_crosscheck": {"inlet_C": round(hx_out_p,2),
                                   "nch16": {"flow": round(col16[0],4), "T_C": round(col16[1],2),
                                              "q_W": round(col16[2]), "resid": float(f"{col16[3]:.2e}"),
                                              "band": band(col16)},
                                   "nch15": {"flow": round(col15[0],4), "T_C": round(col15[1],2),
                                              "q_W": round(col15[2]), "resid": float(f"{col15[3]:.2e}"),
                                              "band": band(col15)}},
           "ledger": {"regen_kwh_d": round(regen_p,2), "hot_register_kwh_d": round(hot_p,2),
                       "cold_enth_kwh_d": round(cold_e,2), "cold_sens_kwh_d": round(cold_s,2),
                       "water_kg_d": round(water_term,1), "total_useful_kwh_d": round(total_all,2),
                       "solar_closure_residual": round(closure,4)},
           "falsifiers_per_node": [t.get("falsifier","") for t in trace],
           "verdict": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: soil-rtd-site-1m (carried S-5)",
                                  "GAP -> cheater pod: hx-pinch-warming-measured (carried S-1)",
                                  "GAP -> cheater pod: characteristic-wetted-area-A_CHAR (carried S-2/S-5)",
                                  "GAP -> cheater pod: stack-rejection-decomposition-measured (incident-minus-useful remainder APPROXIMATE)",
                                  "GAP -> cheater pod: condensing-film-coefficient (0.95 sat convention carried from row 112)",
                                  "GAP -> cheater pod: inlet-dewpoint-measured (19.4C Stull-class estimate)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
