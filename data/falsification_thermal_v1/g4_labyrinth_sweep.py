#!/usr/bin/env python3
"""G-4 thermal labyrinth — buried geometry + the air-gap question.

Operator question: is the labyrinth best with an air gap underneath?
Physics: steady-state conduction shape factor for a buried horizontal cylinder
(k_soil assumed 1.5 W/m-K moist loam — ASSUMPTION, GAP registered; standard
textbook range 1.0-2.5). Air gap beneath = added series resistance of stagnant
air (k_air 0.026 W/m-K, standard value) + radiation across the void. Gravel bed
interface = k_gravel ~1.0-1.4 w/ voids (ASSUMPTION band). Sweeps: interface type,
channel depth 0.5-3 m, diameter 0.20/0.30/0.50 m (incumbent 0.30 banked),
total run length sized to carry the COGEN_ACCOUNTING_v1 labyrinth duty
(30.16 kWh/day cold product, chain row 112), slope for air-lock rule
(corpus cell t:f0fd3e4c... SEEN: bleed valves or continuous upward slope).

Stdlib only. MODE=dry prints; MODE=live banks receipt.
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "G4_LABYRINTH_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# --- anchors ---
COGEN_COLD_KWH_DAY = 30.16          # SCRIPT-BACKED: COGEN_ACCOUNTING_v1.md §B.2 (chain row 112)
DUTY_W = COGEN_COLD_KWH_DAY * 1000.0 / 24.0   # continuous-equivalent W (duty spread over day)
# design basis: labyrinth removes sensible heat from supply stream; ground+evaporation
# must absorb it. Here we size CONDUCTION path only for the ground-coupled fraction
# (evaporative share counted in COGEN ledger input side, not re-counted here).
GROUND_FRACTION = 0.35              # ASSUMPTION (COGEN closure residual+buffer share; GAP registered)
Q_GROUND_W = DUTY_W * GROUND_FRACTION
DT_GROUND = 10.0                    # K driving temp between channel fluid and undisturbed soil (ASSUMPTION)
K_SOIL = 1.5                        # W/m-K (ASSUMPTION; textbook band 1.0-2.5, GAP)
K_AIR = 0.026                       # W/m-K stagnant air (standard value)
K_GRAVEL = 1.2                      # W/m-K effective (ASSUMPTION band 1.0-1.4)
T_FROST_M = 0.6                     # SE Missouri frost depth ASSUMPTION (GAP: no fetched cell)

def shape_factor_cyl(depth_m, d_m, L_m):
    """Buried horizontal cylinder: S = 2*pi*L / ln(4*depth/d)  [textbook, model-prior]"""
    return 2.0 * math.pi * L_m / math.log(4.0 * depth_m / d_m)

def interface_resistance_per_m(interface, depth_m, d_m):
    """Total thermal resistance per meter of channel for each under-interface."""
    if interface == "direct":
        R = 1.0 / (K_SOIL * shape_factor_cyl(depth_m, d_m, 1.0))
        note = "soil contact only"
    elif interface == "air_gap":
        # 0.10 m void (ASSUMPTION) under an insulation-backed slab on piers:
        t_gap = 0.10
        A_per_m = math.pi * d_m                 # channel perimeter per meter length
        R_gap_cond = t_gap / (K_AIR * A_per_m)  # stagnant-air conduction across void
        # radiation across void (eps~0.9 both sides, linearized h_r ~ 5.5 W/m2K at ~10K, ASSUMPTION):
        h_r = 5.5
        R_gap_rad = 1.0 / (h_r * A_per_m)
        R_void = 1.0 / (1.0/R_gap_cond + 1.0/R_gap_rad)   # parallel cond+rad across void
        R_soil = 1.0 / (K_SOIL * shape_factor_cyl(depth_m, d_m, 1.0))
        R = R_void + R_soil
        note = f"void {t_gap} m (cond {R_gap_cond:.2f} + rad {R_gap_rad:.2f} K/W per m ||) + soil"
    elif interface == "gravel":
        R_gr = 0.15 / (K_GRAVEL * math.pi * d_m)     # 0.15 m gravel pack (ASSUMPTION)
        R_soil = 1.0 / (K_SOIL * shape_factor_cyl(depth_m, d_m, 1.0))
        R = R_gr + R_soil
        note = "0.15 m gravel pack + soil"
    else:
        raise ValueError(interface)
    return R, note

print(f"G-4 duty basis: labyrinth cold product {COGEN_COLD_KWH_DAY} kWh/day -> ground-coupled "
      f"fraction {GROUND_FRACTION} (ASSUMPTION) -> Q_ground {Q_GROUND_W:.1f} W at dT {DT_GROUND} K")
rows = []
for interface in ("direct", "air_gap", "gravel"):
    for depth in (0.5, 1.0, 1.5, 2.0, 3.0):
        for d in (0.20, 0.30, 0.50):
            R, note = interface_resistance_per_m(interface, depth, d)
            U_per_m = 1.0 / R                          # W/m-K per meter of channel
            L_needed = Q_GROUND_W / (U_per_m * DT_GROUND)
            frost_ok = depth > T_FROST_M + d / 2.0     # channel crown below frost line? inverted: depth > frost
            rows.append({"interface": interface, "depth_m": depth, "d_m": d,
                         "R_K_per_W_per_m": round(R, 3), "U_W_per_mK": round(U_per_m, 3),
                         "L_needed_m": round(L_needed, 1), "note": note,
                         "above_frost_line": depth <= T_FROST_M})
print(f"\n{'iface':8s} {'depth':>5s} {'d(m)':>5s} {'U(W/mK)':>9s} {'L needed(m)':>11s}  frost-risk(depth<=0.6m)")
for r in rows:
    print(f"{r['interface']:8s} {r['depth_m']:5.1f} {r['d_m']:5.2f} {r['U_W_per_mK']:9.3f} "
          f"{r['L_needed_m']:11.1f}  {'YES' if r['above_frost_line'] else 'no'}")

# winner selection: minimize L_needed subject to above-frost-line and sane run length (<500 m/site parcel)
cand = [r for r in rows if not r["above_frost_line"] and r["L_needed_m"] <= 500.0]
win = min(cand, key=lambda r: r["L_needed_m"])
inc_cmp = next(r for r in rows if r["interface"]=="direct" and r["depth_m"]==1.5 and r["d_m"]==0.30)
print(f"\nwinner: {win}")
print(f"incumbent-parity ref (direct,1.5m,0.30m): L={inc_cmp['L_needed_m']} m -> margin "
      f"{(inc_cmp['L_needed_m']-win['L_needed_m'])/inc_cmp['L_needed_m']*100:+.1f}% shorter run")
# sensitivity: coverage loss per cm off-optimum depth (direct interface)
sens = []
for depth in (0.8, 1.0, 1.2, 1.5, 1.8, 2.0, 2.5):
    R,_ = interface_resistance_per_m("direct", depth, 0.30)
    sens.append({"depth_m": depth, "L_needed_m": round(Q_GROUND_W/( (1.0/R)*DT_GROUND),1)})
print("sensitivity (direct, d=0.30): ", [(s['depth_m'], s['L_needed_m']) for s in sens])

verdict = ("AIR-GAP QUESTION ANSWERED: NO for the primary cold reservoir — the void adds "
           f"{interface_resistance_per_m('air_gap',1.5,0.30)[0]:.2f} vs {interface_resistance_per_m('direct',1.5,0.30)[0]:.2f} "
           "K/W per m (direct burial), i.e. the gap THROTTLES the ground-contact cold reservoir the "
           "labyrinth relies on. Air gap wins ONLY where frost heave/drainage control dominates "
           "(then gravel bed is the better compromise: drainage without full throttling). "
           f"Optimum for conduction duty: direct burial, depth {win['depth_m']} m (> frost {T_FROST_M} m), "
           f"d = {win['d_m']} m, run {win['L_needed_m']} m. Slope: >=1% continuous upward OR bleed "
           "valves at every high point (corpus cell t:f0fd3e4c... SEEN — air locks block flow).")
print("\nG-4 VERDICT:", verdict)
print("""cross-section (winner configuration):
        grade ------------------------------
              |  bleed valve @ high points
         _____|_____
        |  channel  |   d = 0.30 m, slope >= 1% up toward storage side
        |___________|
   soil #############   direct contact (no void)
   soil (frost line ~0.6 m ASSUMPTION, above channel crown)
   undisturbed ground  >>> conduction sink, K_soil 1.5 W/m-K ASSUMPTION
""")

receipt = {"component": "G-4 labyrinth", "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "anchors": {"cogen_cold_kwh_day": COGEN_COLD_KWH_DAY, "ground_fraction_assumption": GROUND_FRACTION,
                        "k_soil_assumption": K_SOIL, "frost_depth_assumption_m": T_FROST_M},
           "rows": rows, "winner": win, "sensitivity_direct": sens, "verdict": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: site-soil-thermal-properties (K_soil 1.5 ASSUMPTION)",
                                  "GAP -> cheater pod: se-missouri-frost-depth (0.6 m ASSUMPTION)",
                                  "GAP -> cheater pod: labyrinth-duty-split (ground fraction 0.35 ASSUMPTION)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
