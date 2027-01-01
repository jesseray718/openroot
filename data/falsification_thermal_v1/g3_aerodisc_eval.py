#!/usr/bin/env python3
"""G-3 aerodisc formal assessment (evaluate, don't promote).

Corpus status: wiki/Aero-Disc-Exchanger.md exists but TITLE-ONLY ("Porous-matrix
thermal simulation and print G-code specs") — fts_index.db rowid:7 (SEEN).
NO dimensions, NO vortex-benefit data -> every number below carries an explicit
ASSUMPTION label; GAP -> cheater pods registered.

Verdict vocabulary: ADOPT / REJECT / PENDING-FALSIFIABLE (task G-3).
Stdlib only. MODE=dry prints; MODE=live banks receipt.
"""
import hashlib, json, math, os
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "G3_AERODISC_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# ---- incumbent reference (SCRIPT-BACKED, thermal_frontier_v2_water.json top1) ----
INC_APERTURE_M2 = 120.0        # 24 panels x 5 m2
INC_PANEL_M2 = 5.0             # 5 m x 1 m (v63 panel_L*panel_W, script-backed)
CH_D = 0.30                    # incumbent channel dia (banked ch_d_cm=30)
FRICTION_F = 0.025             # v63 friction_f (script-backed)

# ---- (1) surface area achievable at fixed diameter ----
# Disc planform area = pi*D^2/4. Porous-matrix effective exchange area = two faces
# x planform x effective factor (ASSUMPTION 0.6: tortuosity/void shielding, no corpus cell).
eff_factor = 0.60
area_rows = []
for D in (1.0, 2.0, 3.0, 4.0):
    planform = math.pi * D * D / 4.0
    eff_area = 2.0 * planform * eff_factor
    panels_equiv = eff_area / INC_PANEL_M2          # 5-m2-panel equivalents
    area_rows.append({"D_m": D, "planform_m2": round(planform, 2),
                      "effective_matrix_area_m2": round(eff_area, 2),
                      "panel_5m2_equivalents": round(panels_equiv, 2),
                      "aperture_needed_for_120m2": round(120.0 / (eff_area / planform), 1) if eff_area else None})
print("G-3 (1) surface area at fixed diameter (eff factor 0.60 = ASSUMPTION, GAP registered):")
for r in area_rows:
    print(f"  D={r['D_m']} m: planform {r['planform_m2']} m2, effective matrix {r['effective_matrix_area_m2']} m2 "
          f"= {r['panel_5m2_equivalents']} x (5-m2 panel)")

# ---- (2) flow-path curvature penalty vs straight channel ----
# SAME v63 friction relation: dP = f*(L/d)*(rho*v^2/2)*1.3. Helical/spiral track on a
# disc of diameter D: radial build from hub r_hub=0.15*D (ASSUMPTION) to rim D/2,
# pitch = ch_d+0.01 (v63 FIX1 rule). Turns N=(D/2-r_hub)/pitch; mean radius rm=(r_hub+D/2)/2;
# track length L=N*2*pi*rm. Straight reference: same channel length laid straight (L identical)
# -> penalty enters ONLY via curvature-induced secondary flow. Dean-number correction:
# De = Re*sqrt(d/D_track); f_curve/f_straight ~ 1 + C*De^n is OUTSIDE v63 (would be a new
# physics model -> FORBIDDEN by task constraint). So we report the geometry ratio and flag:
# any curvature penalty number would be invented physics; the honest bound is: >= straight-channel
# friction at equal length (curved ducts never beat straight at equal L,d,v).
curv_rows = []
for D in (1.0, 2.0, 3.0, 4.0):
    r_hub = 0.15 * D
    pitch = CH_D + 0.01
    N = max(1, int((D / 2 - r_hub) / pitch))
    rm = (r_hub + D / 2) / 2
    L = N * 2 * math.pi * rm
    curv_rows.append({"D_m": D, "turns": N, "track_length_m": round(L, 1),
                      "friction_ratio_vs_straight_same_L": ">=1.0 (bound; curvature term needs NEW physics — refused)",
                      "L_over_aperture": round(L / (math.pi * D * D / 4), 1)})
print("\nG-3 (2) spiral-track geometry (friction magnitude at equal L,d,v identical to straight by construction):")
for r in curv_rows:
    print(f"  D={r['D_m']} m: {r['turns']} turns, track {r['track_length_m']} m, "
          f"L/planform-area={r['L_over_aperture']} m/m2")

# ---- (3) insulation feasibility vs flat panel ----
# Corpus: GFRC with alkali-resistant glass min 20% ZrO2 (cell t:bfbe089b... SEEN).
# Curved GFRC shells: spray-up on mold feasible; waste/layup complexity higher than flat
# sandwich (ASSUMPTION, no corpus cell quantifying). Flat 5x1 panels compose from prefab
# 1ft x 8ft (cell t:932df896... SEEN). Verdict input: manufacturability favors flat;
# curvature adds cost without a sourced performance gain.

# ---- (4) vortex benefit measurable proxy ----
# Corpus search: ZERO cells with any quantitative vortex/swirl enhancement claim
# (hub probes: '"aerodisc"' -> 3 hits, all navigational/title-level; no numbers).
# => no measurable proxy exists in corpus. GAP -> cheater pod: aerodisc-vortex-bench-data.

verdict = ("PENDING-FALSIFIABLE — corpus holds NO dimensions and NO vortex-enhancement data "
           "(wiki cell title-only, fts_index.db r7 SEEN); geometry math shows disc planform area "
           "pi*D^2/4 with effective matrix ~0.6*2*planform (ASSUMPTION) cannot reach 120 m2 "
           "aperture-equivalent exchange area at D<=4 m without exceeding flat-panel simplicity, "
           "and any curvature friction penalty number would require inventing physics beyond v63 "
           "(refused per task constraint). Deciding bench test: tabletop smoke-flow delta test — "
           "3D-printed spiral-track disc channel vs straight channel, equal aperture footprint, "
           "equal flow; ACCEPTANCE: heat-transfer coefficient (Nu or UA/watt) >=10% better OR "
           "pressure drop <= same at equal throughput, sustained 30 min; plus outdoor joule-meter "
           "A/B at >=800 W/m2 flux. Until then: DO NOT ADOPT.")
print("\nG-3 VERDICT:", verdict[:200], "...")

receipt = {"component": "G-3 aerodisc", "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "corpus_basis": {"wiki_cell": "fts_index.db rowid:7 knowledge_fts wiki/Aero-Disc-Exchanger.md (title-only, SEEN)",
                            "prefab_series_claim": "aerocement-thermal-labyrinth-v1.pod.sqlite3 cell t:932df896... (SEEN)",
                            "gfrc_cell": "same pod cell t:bfbe089b... (SEEN)"},
           "area_rows": area_rows, "curv_rows": curv_rows, "verdict": verdict,
           "eff_factor_assumption": eff_factor,
           "gaps_cheater_pods": ["GAP -> cheater pod: aerodisc-dimensions (no corpus cell)",
                                  "GAP -> cheater pod: aerodisc-vortex-bench-data (zero quantitative cells)",
                                  "GAP -> cheater pod: gfrc-curved-shell-cost (no corpus cell)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
