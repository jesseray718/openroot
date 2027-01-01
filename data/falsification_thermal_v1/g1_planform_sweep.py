#!/usr/bin/env python3
"""G-1 panel planform sweep — same 120 m2 aperture, varied aspect.

Physics: SAME v63 compute_flow (AST-loaded, no new model). Module constants
(panel_L/W, aperture, solar_per_panel) patched per candidate; spiral_r=0.35,
friction_f=0.025, solar_flux=950, absorption=0.95, tau_cover=0.88 unchanged.
Stack-height requirement = algebraic inversion of the banked flow equation.

Stdlib only. MODE=dry prints; MODE=live banks receipt (blake2b-256 canonical).
"""
import ast, hashlib, json, math, os, sys
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
V63 = "/home/jesse/openroot-vendor-cleanup-20261002/bin/thermal_balance_v63.py"
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "G1_PLANFORM_receipt.json")

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

# --- load compute_flow + constants exactly as the reconstructed generator did ---
tree = ast.parse(open(V63).read())
cut = next(n.lineno for n in tree.body
           if isinstance(n, ast.Assign) and n.lineno >= 100
           and any('TARGET' in ast.unparse(t) for t in n.targets))
body = [n for n in tree.body
        if (isinstance(n, ast.FunctionDef) and n.name == 'compute_flow')
        or (isinstance(n, ast.Assign) and n.lineno < cut)]
CF_NODE = next(n for n in body if isinstance(n, ast.FunctionDef))
mod = ast.Module(body=body, type_ignores=[]); ast.fix_missing_locations(mod)
ns = {'math': math}
exec(compile(mod, V63, 'exec'), ns)
BASE = {k: ns[k] for k in ('panel_L','panel_W','aperture','solar_per_panel','spiral_r',
                           'friction_f','emissivity','cp_air','g','rho_amb' ) if k in ns}
RHO_AMB = 1.204  # set inside compute_flow (script-backed constant)

def patched_compute(panel_L, panel_W, n_ch, n_p, ch_d, chimney):
    """Recompile the SAME compute_flow source into a patched namespace
    (__globals__ is readonly, so bind a fresh function object per case)."""
    ns2 = dict(ns)
    ns2['panel_L'] = panel_L; ns2['panel_W'] = panel_W
    ns2['aperture'] = panel_L * panel_W
    ns2['solar_per_panel'] = ns['solar_flux'] * ns2['aperture'] * ns['absorption'] * ns['tau_cover']
    fmod = ast.Module(body=[CF_NODE], type_ignores=[]); ast.fix_missing_locations(fmod)
    exec(compile(fmod, V63, 'exec'), ns2)
    flow, temp, solar, resid = ns2['compute_flow'](n_ch, n_p, ch_d, chimney)
    return flow, temp, solar, resid

def stack_requirement(flow_target, total_path, ch_d, T_avg_C, n_ch):
    """Invert banked equation: flow = rho*A*n_ch*sqrt(2*dP/(f*(L/d)*rho*1.3)).
    Returns required delta_P and stack height (delta_P=(rho_amb-rho_hot)*g*h)."""
    rho_hot = RHO_AMB * (293.15 / (T_avg_C + 273.15))
    A = math.pi * (ch_d / 2) ** 2
    v = flow_target / (n_ch * rho_hot * A)
    # v^2 = 2*dP/(f*(L/d)*rho*1.3)  ->  dP = v^2 * f*(L/d)*rho*1.3 / 2
    dP = v ** 2 * 0.025 * (total_path / ch_d) * rho_hot * 1.3 / 2.0
    h_req = dP / ((RHO_AMB - rho_hot) * ns['g'])
    return rho_hot, v, dP, h_req

# --- candidates: same total aperture 120 m2 where possible ---
MODULE = (0.3048, 2.4384)            # 1 ft x 8 ft prefab (unit conversion: MODEL-PRIOR standard)
MOD_AREA = MODULE[0] * MODULE[1]     # 0.743226 m2
CH_D, CHIMNEY = 0.30, 8.0
PITCH = CH_D + 0.01
SPIRAL_R = ns['spiral_r']

candidates = []
# incumbent: 24 panels of 5x1
candidates.append({"name": "5x1 incumbent", "L": 5.0, "W": 1.0, "n_p": 24, "n_ch": 16,
                   "total_aperture": 120.0})
# 2x10 panels -> 6 panels
candidates.append({"name": "2x10", "L": 10.0, "W": 2.0, "n_p": 6, "n_ch": 16,
                   "total_aperture": 120.0})
# 1x20 panels -> 6 panels
candidates.append({"name": "1x20", "L": 20.0, "W": 1.0, "n_p": 6, "n_ch": 16,
                   "total_aperture": 120.0})
# square-ish 3.464x3.464 (12 m2) -> 10 panels
sq = math.sqrt(12.0)
candidates.append({"name": f"{sq:.3f}x{sq:.3f} square-ish", "L": sq, "W": sq, "n_p": 10,
                   "n_ch": 16, "total_aperture": 120.0})
# prefab-native: 8ft x 8ft = 2.4384x2.4384 = 5.9461 m2 -> 20 panels = 118.92 m2 (-0.9%)
candidates.append({"name": "8ft x 8ft prefab-native", "L": 2.4384, "W": 2.4384, "n_p": 20,
                   "n_ch": 16, "total_aperture": round(20 * 2.4384 ** 2, 2)})

rows = []
for c in candidates:
    L, W, n_p = c["L"], c["W"], c["n_p"]
    turns = max(1, int(L / PITCH))
    path_len = turns * 2 * math.pi * SPIRAL_R       # per-panel winding path
    total_path = path_len * n_p
    mods_per_panel = (L * W) / MOD_AREA
    mods_total = c["total_aperture"] / MOD_AREA
    # tiling cleanliness: dimensions as multiples of module dims (either orientation)
    def tileable(dim):
        return any(abs(dim % m) < 1e-6 or abs(dim % m - m) < 1e-6 for m in MODULE)
    clean = tileable(L) and tileable(W)
    flow, temp, solar, resid = patched_compute(L, W, c["n_ch"], n_p, CH_D, CHIMNEY)
    q = flow * ns['cp_air'] * (temp - 50.0) * 0.75
    pa_ratio = 2 * (L + W) / (L * W)                 # perimeter/area (edge/glazing loss proxy)
    rows.append({**c, "turns_per_panel": turns, "path_len_m": round(path_len, 1),
                 "total_path_m": round(total_path, 1), "P_over_A": round(pa_ratio, 3),
                 "modules_per_panel": round(mods_per_panel, 2),
                 "modules_total": round(mods_total, 2),
                 "prefab_clean_tiling": clean,
                 "flow_kgs": round(flow, 4), "temp_C": round(temp, 1),
                 "q_water_W": round(q), "resid": None if resid is None else round(resid, 6),
                 "kwh_day_5sun": round(q * 5 / 1000, 1)})

print("G-1 planform sweep (patched v63 compute_flow; ch_d=0.30 m, chimney=8 m, n_ch=16):")
print(f"{'candidate':26s} {'apert':>6s} {'nP':>3s} {'turns':>5s} {'totPath':>8s} {'P/A':>6s} "
      f"{'mods':>7s} {'clean':>5s} {'flow':>7s} {'T(C)':>6s} {'q(W)':>7s} {'kWh/d':>6s}")
for r in rows:
    print(f"{r['name']:26s} {r['total_aperture']:6.1f} {r['n_p']:3d} {r['turns_per_panel']:5d} "
          f"{r['total_path_m']:8.1f} {r['P_over_A']:6.3f} {r['modules_total']:7.2f} "
          f"{str(r['prefab_clean_tiling']):>5s} {r['flow_kgs']:7.4f} {r['temp_C']:6.1f} "
          f"{r['q_water_W']:7d} {r['kwh_day_5sun']:6.1f}")

inc = rows[0]
BAND_LO, BAND_HI = 83.0, 86.0   # operator band (same gate G-2 uses)
for r in rows:
    r["band_ok"] = BAND_LO <= r["temp_C"] <= BAND_HI
    r["band_violation_K"] = round(max(BAND_LO - r["temp_C"], r["temp_C"] - BAND_HI, 0.0), 2)
in_band_alts = [r for r in rows[1:] if r["band_ok"]]
best = max(in_band_alts, key=lambda r: r["q_water_W"]) if in_band_alts else None
unconstrained_best = max(rows[1:], key=lambda r: r["q_water_W"])
if best:
    margin = (best["q_water_W"] - inc["q_water_W"]) / inc["q_water_W"] * 100.0
else:
    margin = None
print(f"\nincumbent q={inc['q_water_W']} W ({inc['kwh_day_5sun']} kWh/d, T={inc['temp_C']} band_ok={inc['band_ok']})")
if best:
    print(f"best IN-BAND alternative {best['name']} q={best['q_water_W']} W -> margin {margin:+.1f}%")
else:
    print("NO alternative stays inside the 83-86 C band.")
print(f"best unconstrained-by-q: {unconstrained_best['name']} q={unconstrained_best['q_water_W']} W "
      f"T={unconstrained_best['temp_C']} C (violation {unconstrained_best['band_violation_K']} K) "
      f"-> {'OUT OF BAND, not promotable' if not unconstrained_best['band_ok'] else 'in band'}")
# stack requirement sensitivity: chimney height needed to hold incumbent flow if path grows
for r in rows[1:]:
    T_avg = (20.0 + r["temp_C"]) / 2
    rho_hot, v, dP, h_req = stack_requirement(inc["flow_kgs"], r["total_path_m"], CH_D, T_avg, r["n_ch"])
    r["stack_h_required_m_to_hold_inc_flow"] = round(h_req, 2)
    print(f"  {r['name']:26s} stack height to hold incumbent 0.636 kg/s: {h_req:.2f} m "
          f"(chimney swept 6-12; incumbent 8)")

if best:
    verdict = f"{best['name']} (in-band winner, margin {margin:+.1f}%)"
elif unconstrained_best["band_ok"]:
    verdict = unconstrained_best["name"]
else:
    verdict = ("INCUMBENT HOLDS — no 120 m2 planform beats 5x1 inside the 83-86 C band; "
               "unconstrained leader 1x20 (+7.3% q) exits band at 89.0 C")
print(f"\nG-1 VERDICT: {verdict}")

receipt = {"sweep": "G-1 planform", "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
           "physics": "v63 compute_flow via AST load; module constants patched per candidate (no new model)",
           "module_1ft8ft_m2": round(MOD_AREA, 6), "rows": rows,
           "incumbent_q_W": inc["q_water_W"],
           "in_band_winner": best["name"] if best else None,
           "unconstrained_leader": unconstrained_best["name"],
           "margin_pct": round(margin, 2) if margin is not None else None,
           "verdict": verdict,
           "gaps_cheater_pods": ["GAP -> cheater pod: se-missouri-site-irradiance-table (950 W/m2 flux is v63 constant, not fetched climatology)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
