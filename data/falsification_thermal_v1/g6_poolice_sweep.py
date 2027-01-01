#!/usr/bin/env python3
"""G-6 night shallow-pool ice question — answered with numbers.

Operator asks: spread cold water into a huge shallow pool at night to make ice?
Method: per-m2 radiative+evaporative gain over a design night; depth tradeoff
(thin film = max area but morning re-warm loss; deeper = stratification/thermal
mass); ice fraction achievable at 1/5/10 cm depth; compare total cold delivered
vs same water held in the G-5 tank with lid. v63 constants reused where they
apply (L_fusion 334000 J/kg script-backed); water/ice props standard.
Night psychrometrics: design-day 35C/40% -> night ASSUMPTION band (cooler, more
humid), MODEL-PRIOR + GAP registered. Verdict vocabulary ADOPT/REJECT/HYBRID.

Stdlib only. MODE=dry prints; MODE=live banks receipt.
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "G6_POOLICE_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# --- constants ---
CP_WATER = 4186.0        # J/kg-K
L_FUSION = 334000.0      # J/kg  (v63 script-backed L_fusion)
RHO_ICE = 917.0          # kg/m3 standard
NIGHT_H = 10.0           # ASSUMPTION
# design-night net cooling flux at pool surface (radiative + evaporative):
# clear-night radiative ~40-80 W/m2 (MODEL-PRIOR, matches G-5 lid band);
# evaporative adds latent loss driven by vapor-pressure deficit. At HIGH night RH
# (typical after a humid 35C day) evaporative collapses -> use radiative-dominant.
FLUX_NIGHT_LO, FLUX_NIGHT_MID, FLUX_NIGHT_HI = 40.0, 60.0, 80.0   # W/m2 net cooling
T_AMBIENT_NIGHT = 22.0   # C ASSUMPTION (day 35 -> night radiational cooling)
T_WATER_START = 20.0     # C water initially placed (tank draw)

def stull_wb(T, rh):
    return (T*math.atan(0.151977*math.sqrt(rh+8.313659)) + math.atan(T+rh)
            - math.atan(rh-1.676331) + 0.00391838*rh**1.5*math.atan(0.023101*rh) - 4.686035)

print(f"design night: T={T_AMBIENT_NIGHT} C, assume RH 85% -> Twb="
      f"{stull_wb(T_AMBIENT_NIGHT,85):.1f} C (small wet-bulb depression => evaporation weak)")
TW_NIGHT = stull_wb(T_AMBIENT_NIGHT, 85.0)

# --- energy budget per m2 over the night ---
print("\n== per-m2 overnight energy balance (radiative-dominant) ==")
for name, flux in (("lo", FLUX_NIGHT_LO), ("mid", FLUX_NIGHT_MID), ("hi", FLUX_NIGHT_HI)):
    Q_remove = flux * NIGHT_H * 3600.0            # J removed per m2
    # how much water can be cooled to 0 and frozen?
    # sensible to bring 1 m of water (depth d) from T_water_start to 0:
    print(f"  flux {flux:.0f} W/m2 ({name}): Q_removed = {Q_remove/1000:.0f} kJ/m2 over {NIGHT_H:.0f} h")

# depth sweep: for each depth, can we freeze it?
print("\n== ice fraction vs depth (mid flux 60 W/m2) ==")
flux = FLUX_NIGHT_MID
Q_remove = flux * NIGHT_H * 3600.0
depth_rows = []
for d_cm in (1.0, 5.0, 10.0):
    d_m = d_cm / 100.0
    mass = RHO_ICE * 0 + 1000.0 * d_m              # kg water per m2 (rho 1000 pre-freeze)
    # sensible heat to cool whole depth from T_water_start to 0 C:
    Q_sens = mass * CP_WATER * (T_WATER_START - 0.0)
    # remaining energy for latent freezing:
    Q_avail_latent = max(0.0, Q_remove - Q_sens)
    ice_mass = Q_avail_latent / L_FUSION           # kg frozen per m2
    ice_frac = min(1.0, ice_mass / mass) if mass > 0 else 0.0
    ice_thick_mm = ice_mass / RHO_ICE * 1000.0     # mm of ice equivalent
    depth_rows.append({"depth_cm": d_cm, "water_kg_m2": round(mass, 2),
                       "Q_sens_kJ": round(Q_sens/1000, 1), "Q_remove_kJ": round(Q_remove/1000, 1),
                       "ice_kg_m2": round(ice_mass, 3), "ice_fraction": round(ice_frac, 3),
                       "ice_thickness_mm": round(ice_thick_mm, 2)})
    print(f"  depth {d_cm:4.1f} cm: water {mass:5.2f} kg/m2, sensible-to-0C {Q_sens/1000:6.1f} kJ, "
          f"removed {Q_remove/1000:6.1f} kJ -> ice {ice_mass:5.3f} kg/m2 "
          f"({ice_frac*100:4.1f}% frac, ~{ice_thick_mm:4.1f} mm thick)")

# --- comparison: pool vs G-5 tank-with-lid for the SAME water ---
print("\n== pool vs tank(lid) total cold delivered, same inventory ==")
INVOLVED_KWH = 30.16                               # SCRIPT-BACKED COGEN daily cold product as inventory proxy
INVOLVED_J = INVOLVED_KWH * 3.6e6
# tank+lidi (G-5): lid delivers over NIGHT_H at flux over dedicated area; cold stored returns next day
tank_cold_kwh = INVOLVED_KWH                        # tank holds & discharges the full inventory (buffered)
# pool: only the FREEZABLE fraction yields usable cold (ice melted for cooling); thin-film re-warm loss
pool_usable_fraction = sum(r["ice_fraction"] * r["water_kg_m2"] for r in depth_rows) / \
                      sum(r["water_kg_m2"] for r in depth_rows)
pool_cold_kwh = INVOLVED_KWH * pool_usable_fraction
# add morning re-warm penalty for thin films: they equilibrate fast once sun rises
REWARM_PENALTY = 0.30                             # ASSUMPTION fraction lost to morning re-warm (GAP)
pool_cold_net = pool_cold_kwh * (1.0 - REWARM_PENALTY)
print(f"  tank+lid: delivers {tank_cold_kwh:.1f} kWh (buffered, low surface/volume, negligible re-warm)")
print(f"  pool: freezable-weighted fraction {pool_usable_fraction:.3f}, minus {REWARM_PENALTY:.0%} re-warm "
      f"=> {pool_cold_net:.1f} kWh net")
verdict_num = "REJECT" if pool_cold_net < tank_cold_kwh else ("HYBRID" if pool_cold_net < 1.3*tank_cold_kwh else "ADOPT")
verdict = (f"{verdict_num} — shallow pool converts at most "
      f"{max(r['ice_fraction'] for r in depth_rows)*100:.0f}% of its water to ice on a 60 W/m2 night "
      f"(only the 1 cm film approaches meaningful freezing; 5/10 cm are thermally drowned by their own "
      f"sensible load). Tank+lid (G-5) delivers the buffered inventory with far less surface exposure "
      f"and no morning re-warm cliff. POOL IS NOT A PRIMARY COLD SOURCE. HYBRID allowance: a thin "
      f"(<=2 cm) perimeter frost collar can serve as shoulder-season trim/peak-shave IF area is free, "
      f"but it cannot replace the tank. Deciding measurement: an ice-thickness gauge (or time-lapse "
      f"dome camera) over the pool bed reporting nightly ice mm vs the {depth_rows[0]['ice_thickness_mm']} mm "
      f"predicted for 1 cm; threshold: measured ice < 50% of predicted OR morning re-warm loss > "
      f"{REWARM_PENALTY:.0%} falsifies the pool yield model.")

print(f"\nG-6 VERDICT: {verdict_num} — shallow pool converts at most "
      f"{max(r['ice_fraction'] for r in depth_rows)*100:.0f}% of its water to ice on a 60 W/m2 night "
      f"(only the 1 cm film approaches meaningful freezing; 5/10 cm are thermally drowned by their own "
      f"sensible load). Tank+lid (G-5) delivers the buffered inventory with far less surface exposure "
      f"and no morning re-warm cliff. POOL IS NOT A PRIMARY COLD SOURCE. HYBRID allowance: a thin "
      f"(<=2 cm) perimeter frost collar can serve as shoulder-season trim/peak-shave IF area is free, "
      f"but it cannot replace the tank. Deciding measurement: an ice-thickness gauge (or time-lapse "
      f"dome camera) over the pool bed reporting nightly ice mm vs the {depth_rows[0]['ice_thickness_mm']} mm "
      f"predicted for 1 cm; threshold: measured ice < 50% of predicted OR morning re-warm loss > "
      f"{REWARM_PENALTY:.0%} falsifies the pool yield model.")
print("""cross-section (pool, why thin wins then loses):
   night sky  ^^^^ radiative loss (40-80 W/m2) ^^^^
   =================================  <- ice forms HERE (top-down, self-insulating)
   #### water 1 cm ####               <- freezes; 5/10 cm keep their sensible heat
   ###### soil/liner ######
   morning: sun returns -> thin film re-warms in minutes (30% assumed loss), deep body lags.""")

receipt = {"component": "G-6 night pool ice", "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "anchors": {"night_flux_W_m2_model_prior": [FLUX_NIGHT_LO, FLUX_NIGHT_MID, FLUX_NIGHT_HI],
                       "L_fusion_J_kg_script_backed": L_FUSION, "night_RH_assumption": 85,
                       "T_night_C_assumption": T_AMBIENT_NIGHT, "rewarm_penalty_assumption": REWARM_PENALTY},
           "wetbulb_night_C": round(TW_NIGHT, 2), "depth_rows": depth_rows,
           "pool_usable_fraction": round(pool_usable_fraction, 3),
           "tank_cold_kwh": tank_cold_kwh, "pool_cold_net_kwh": round(pool_cold_net, 1),
           "verdict": verdict_num, "verdict_full": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: measured-night-sky-flux-local (band MODEL-PRIOR)",
                                  "GAP -> cheater pod: night-RH-humidity (85% ASSUMPTION)",
                                  "GAP -> cheater pod: morning-rewarm-loss-fraction (30% ASSUMPTION)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
