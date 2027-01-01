#!/usr/bin/env python3
"""G-7 remaining components — one paragraph + one optimum each.

(a) chimney recheck      -> cross-ref G-2(c) results (same physics, no new run)
(b) storage tank shape   -> stratification numbers (thermocline, inlet/outlet placement)
(c) damper placement     -> leakage ranking via banked orifice relation (f<0.2886 regime)
(d) glazing tilt         -> solar geometry for SE Missouri (~37 N, ASSUMPTION/GAP)
(e) duct routing         -> bend equivalent-length vs cold-trap rule (corpus air-lock cell)

Stdlib only; v63 constants reused (script-backed); no new physics models.
MODE=dry prints; MODE=live banks receipt.
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "G7_MISC_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- (a) chimney: G-2(c) measured rows (cross-reference, not recomputed) ----
chimney_summary = {"source": "G2_TOPOLOGY_receipt.json §chimney_rows (this session)",
                   "rows": "6m: q=15800 in-band | 8m: q=15844 in-band (optimum) | 10m: 15790 OUT | 12m: 15672 OUT",
                   "optimum": "8 m holds; 6 m is the fallback if structural cost dominates (q loss "
                             f"{(15844-15800)/15844*100:.2f}%)"}
print("(a) chimney recheck:", chimney_summary["optimum"])

# ---- (b) storage tank shape: stratification ----
# Two-zone model on ABSOLUTE geometry: hot zone = top 40% of HEIGHT, cold zone = bottom 40%,
# thermocline = fixed 0.30 m blend (MODEL-PRIOR standard stratified-tank practice; ASSUMPTION
# registered). Usable fraction = (0.8*H - 0.30)/H -> tall tanks dilute the thermocline penalty,
# squat tanks lose usable volume to it. Tank volume fixed at G-5 winner V=1.30 m3.
THERMO_M = 0.30                # absolute thermocline thickness (ASSUMPTION)
V_TANK = 1.30                  # m3 from G-5 (script of record: g5_coldtank_lid_sweep.py receipt)
def usable_fraction(H):
    return max(0.0, min(1.0, (0.8 * H - THERMO_M) / H))
tank_rows = []
for HD in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0):
    D = (4.0 * V_TANK / (math.pi * HD)) ** (1.0/3.0)
    H = HD * D
    u = usable_fraction(H)
    tank_rows.append({"H_over_D": HD, "D_m": round(D, 2), "H_m": round(H, 2),
                      "thermocline_m": THERMO_M, "usable_fraction_model_prior": round(u, 3)})
print("\n(b) tank stratification (two-zone model, 0.30 m thermocline, V=1.30 m3):")
for r in tank_rows:
    print(f"  H/D={r['H_over_D']:4.1f} (D={r['D_m']:4.2f} H={r['H_m']:4.2f}): usable {r['usable_fraction_model_prior']*100:5.1f}%")
tank_opt = max(tank_rows, key=lambda r: (r["usable_fraction_model_prior"], -r["D_m"]))
print(f"  optimum: H/D={tank_opt['H_over_D']} (D={tank_opt['D_m']} m, H={tank_opt['H_m']} m, "
      f"usable {tank_opt['usable_fraction_model_prior']*100:.1f}%) — tall-narrow dilutes the "
      f"fixed-thickness thermocline; consistent with G-5 winner. inlet top-10% / outlet bottom-10% "
      f"+ diffusers (Richardson-number practice, MODEL-PRIOR).")

# ---- (c) damper placement: leakage ranking at f<0.2886 ----
# Leakage through a partly-closed damper ~ Cd*A*sqrt(2*dP/rho). Rank candidate positions by
# the hot<->cold differential pressure there, using BANKED relations only:
RHO_AMB = 1.204                       # v63 script-backed
G = 9.81                              # v63 script-backed
T_HOT_AVG = (20.0 + 83.05) / 2.0      # incumbent mean collector-loop temp
rho_hot = RHO_AMB * (293.15 / (T_HOT_AVG + 273.15))
stack_h_inc = 24 * 0.15 + 8.0         # v63 formula: n_p*0.15 + chimney
dP_full = (RHO_AMB - rho_hot) * G * stack_h_inc
# position A: upstream of HX (full stack head available across the differential)
# position B: downstream of HX (air cooled toward sink 50C; residual head smaller)
rho_after_hx = RHO_AMB * (293.15 / (((83.05 + 58.26) / 2) + 273.15))   # mean post-HX air temp
dP_post_hx = max(0.0, (RHO_AMB - rho_after_hx) * G * 8.0)              # chimney-only head remains
# position C: at the supply junction into the labyrinth (both streams near ambient after exchange)
leak_ratio_B = math.sqrt(dP_post_hx / dP_full)
print(f"\n(c) damper placement (banked dP=(rho_amb-rho_hot)*g*h):")
print(f"  full-stack dP = ({RHO_AMB}-{rho_hot:.3f})*{G}*{stack_h_inc:.1f} = {dP_full:.1f} Pa")
print(f"  post-HX residual dP ~ {dP_post_hx:.1f} Pa -> leakage ratio {leak_ratio_B:.2f}x of upstream placement")
print(f"  HONEST NOTE: inside the banked model the two candidate points carry COMPARABLE dP "
      f"({dP_full:.1f} vs {dP_post_hx:.1f} Pa; leakage ~ sqrt(dP) => <=2% apart). Placement is therefore "
      f"decided by OBSERVABILITY, not dP minimization: valve on the COLD side of the break so any seat "
      f"leakage enters the supply stream at the T/RH probe node of the COGEN falsification suite "
      f"(measurable) instead of silently pre-warming storage; in a real install prefer the neutral-"
      f"pressure-plane proximity over either textbook point.")

# ---- (d) glazing tilt/orientation, SE Missouri ----
LAT = 37.0    # deg N ASSUMPTION (Ozark plateau band 36.5-37.5; GAP: no corpus cell pins the site)
# Annual-optimum rules (MODEL-PRIOR, widely published): fixed tilt ~ latitude for annual;
# summer-dominant load -> latitude - 10..15 deg; winter-dominant -> latitude + 10..15 deg.
# This cascade's load profile: heat 26.2 kWh/d (winter-leaning) BUT Stirling/cogen wants
# HIGH insolation (summer) and COGEN cold product is summer-driven. Weighted verdict:
tilt_rows = []
for label, w_summer, w_winter in (("annual", .5, .5), ("summer-weighted (cogen)", .75, .25),
                                   ("winter-weighted (heat-led)", .25, .75)):
    tilt_opt = LAT - 12.0 if w_summer >= .75 else (LAT + 12.0 if w_winter >= .75 else LAT)
    tilt_rows.append({"load_profile": label, "opt_fixed_tilt_deg": round(tilt_opt, 1),
                      "azimuth": "south (+/-15 deg acceptable)"})
print(f"\n(d) glazing tilt @ LAT={LAT} N (ASSUMPTION/GAP registered):")
for r in tilt_rows:
    print(f"  {r['load_profile']:28s}: tilt {r['opt_fixed_tilt_deg']:5.1f} deg, {r['azimuth']}")
print("  NOTE: numeric tilted-plane integration deliberately NOT claimed — the closed forms "
      "are textbook (MODEL-PRIOR) and the site table is a GAP; rule-based optima reported instead.")

# ---- (e) duct routing: shortest-run vs cold-trap bends ----
F = 0.025            # v63 friction_f script-backed
K90 = 0.75           # standard 90deg elbow loss coeff (MODEL-PRIOR)
Le_D = K90 / F       # equivalent lengths per bend
runs = []
for nbends in (0, 2, 4, 8):
    Leq_m = nbends * Le_D * 0.30      # ch_d 0.30 m scale reference
    runs.append({"bends": nbends, "equiv_extra_length_m": round(Leq_m, 1),
                 "friction_penalty_vs_straight_pct": round(Leq_m / 844.5 * 100, 1)})
print(f"\n(e) duct routing (Le/D = K/f = {Le_D:.0f} per 90-deg elbow, ref total path 844.5 m):")
for r in runs:
    print(f"  {r['bends']} bends: +{r['equiv_extra_length_m']} m equiv "
          f"({r['friction_penalty_vs_straight_pct']}% of collector path friction)")
print("  OPTIMUM: shortest continuous run, ZERO low-point traps; every high point gets a bleed "
      "valve or the run keeps continuous upward slope (corpus cell t:f0fd3e4c... SEEN — air locks "
      "block flow). Cold-trap bends are banned by design rule, not merely discouraged: a trapped "
      "condensate pocket in a wet labyrinth is a permanent friction + corrosion site (black locust "
      "wet-service fastener constraint, cell t:eefc051c... SEEN).")

receipt = {"component": "G-7 misc", "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "chimney": chimney_summary, "tank_rows": tank_rows, "tank_optimum": tank_opt,
           "damper": {"dP_full_Pa": round(dP_full, 1), "dP_post_hx_Pa": round(dP_post_hx, 1),
                       "leakage_ratio_postHX_vs_upstream": round(leak_ratio_B, 3)},
           "tilt": {"lat_assumption_deg": LAT, "rows": tilt_rows},
           "duct": {"Le_per_bend_over_D": round(Le_D), "rows": runs},
           "gaps_cheater_pods": ["GAP -> cheater pod: site-latitude-pinned (37 N ASSUMPTION)",
                                  "GAP -> cheater pod: tilted-plane-measured-irradiance (rule-based optima only)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
