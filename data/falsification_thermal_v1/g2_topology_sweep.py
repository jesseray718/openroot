#!/usr/bin/env python3
"""G-2 modular chaining sweep + G-7 chimney recheck.

Topology axes available inside the SAME v63 compute_flow (no new physics):
  n_p  = series stages per channel (each stage adds path_len AND 0.15 m stack)
  n_ch = parallel channels sharing the flow
Fixed-aperture constraint: panel_area * n_p = 120 m2 -> panel size rescales
with depth. Sweeps: (a) n_ch parallelism at incumbent n_p=24; (b) series depth
D at fixed 120 m2 (panels shrink as D grows) until stall/band violation;
(c) chimney 6-12 m at the winning topology (G-7 recheck).

Stdlib only. MODE=dry prints; MODE=live banks receipt (blake2b-256 canonical).
"""
import ast, hashlib, json, math, os, sys
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
V63 = "/home/jesse/openroot-vendor-cleanup-20261002/bin/thermal_balance_v63.py"
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "G2_TOPOLOGY_receipt.json")
APERTURE_TARGET = 120.0
CH_D, CHIMNEY_INC = 0.30, 8.0
TEMP_BAND_LO, TEMP_BAND_HI = 83.0, 86.0   # operator band 83-86 C (both edges gate)
RAD_CEIL = 341.0           # banked radiative-equilibrium ceiling (JSON note)
RESID_TOL = 1e-3           # convergence gate (stall guard, pod cell t:6014ca2b)

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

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

def run_case(panel_L, panel_W, n_ch, n_p, ch_d=CH_D, chimney=CHIMNEY_INC):
    ns2 = dict(ns)
    ns2['panel_L'] = panel_L; ns2['panel_W'] = panel_W
    ns2['aperture'] = panel_L * panel_W
    ns2['solar_per_panel'] = ns['solar_flux'] * ns2['aperture'] * ns['absorption'] * ns['tau_cover']
    fmod = ast.Module(body=[CF_NODE], type_ignores=[]); ast.fix_missing_locations(fmod)
    exec(compile(fmod, V63, 'exec'), ns2)   # fresh func bound to patched globals
    flow, temp, solar, resid = ns2['compute_flow'](n_ch, n_p, ch_d, chimney)
    q = flow * ns['cp_air'] * (temp - 50.0) * 0.75
    ok = (resid is not None and resid < RESID_TOL)
    return {"flow_kgs": round(flow, 4), "temp_C": round(temp, 2), "q_water_W": round(q),
            "resid": None if resid is None else float(f"{resid:.2e}"),
            "converged": ok,
            "in_band": TEMP_BAND_LO <= temp <= TEMP_BAND_HI,
            "below_ceiling": temp < RAD_CEIL, "kwh_day_5sun": round(q * 5 / 1000, 1)}

# ---- (a) parallelism sweep at incumbent geometry (5x1 panels, 24 series) ----
print("== (a) n_ch parallelism @ incumbent n_p=24, 5x1 panels, ch_d=0.30, chimney=8 ==")
par_rows = []
for n_ch in (4, 8, 12, 16, 20, 24, 32, 40):
    r = run_case(5.0, 1.0, n_ch, 24)
    par_rows.append({"n_ch": n_ch, **r})
    print(f"  n_ch={n_ch:3d}: flow={r['flow_kgs']:7.4f} T={r['temp_C']:6.2f} q={r['q_water_W']:6d} "
          f"kWh/d={r['kwh_day_5sun']:5.1f} resid={r['resid']} conv={r['converged']} band={r['in_band']}")

# ---- (b) series-depth sweep at fixed 120 m2 aperture ----
# depth D panels of area 120/D keeping ~5:1 aspect (L=sqrt(5A), W=A/L)
print("\n== (b) series depth D @ fixed 120 m2, n_ch=16, ch_d=0.30, chimney=8 ==")
depth_rows = []
D_MAX_SEARCH = 384
for D in (12, 24, 48, 96, 192, 384):
    A = APERTURE_TARGET / D
    L = math.sqrt(5.0 * A); W = A / L
    r = run_case(L, W, 16, D)
    depth_rows.append({"D": D, "panel_L": round(L, 3), "panel_W": round(W, 3),
                       "panel_area_m2": round(A, 3), **r})
    print(f"  D={D:3d} panels ({L:.2f}x{W:.2f} m, {A:.2f} m2 ea): flow={r['flow_kgs']:7.4f} "
          f"T={r['temp_C']:6.2f} q={r['q_water_W']:6d} resid={r['resid']} conv={r['converged']} "
          f"band={r['in_band']} ceil={r['below_ceiling']}")

# ---- (c) chimney recheck 6-12 m at best-by-q converged topology ----
best_par = max((r for r in par_rows if r["converged"] and r["in_band"]), key=lambda r: r["q_water_W"], default=None)
best_dep = max((r for r in depth_rows if r["converged"] and r["in_band"]), key=lambda r: r["q_water_W"], default=None)
champ, champ_src = None, None
if best_par and best_dep:
    if best_par["q_water_W"] >= best_dep["q_water_W"]:
        champ, champ_src = best_par, "parallelism(n_ch)"
    else:
        champ, champ_src = best_dep, "depth(D)"
elif best_par: champ, champ_src = best_par, "parallelism(n_ch)"
elif best_dep: champ, champ_src = best_dep, "depth(D)"
print(f"\n== (c) chimney recheck @ champ topology ({champ_src}) ==" + ("" if champ else " (no converged in-band candidate?!)" ))
chim_rows = []
if champ:
    if champ_src == "parallelism(n_ch)":
        pl, pw, np_, nch_ = 5.0, 1.0, 24, champ["n_ch"]
    else:
        pl, pw, np_, nch_ = champ["panel_L"], champ["panel_W"], champ["D"], 16
    for chim in (6, 8, 10, 12):
        r = run_case(pl, pw, nch_, np_, CH_D, chim)
        chim_rows.append({"chimney_m": chim, **r})
        print(f"  chimney={chim:2d} m: flow={r['flow_kgs']:7.4f} T={r['temp_C']:6.2f} q={r['q_water_W']:6d} "
              f"kWh/d={r['kwh_day_5sun']:5.1f} conv={r['converged']} band={r['in_band']}")

inc = par_rows[[r["n_ch"] for r in par_rows].index(16)]
# unconstrained-by-band leaders, reported separately (never promotable without band waiver)
unc_par = max(par_rows, key=lambda r: r["q_water_W"])
unc_dep = max(depth_rows, key=lambda r: r["q_water_W"])
print(f"\nband-unconstrained leaders (reported, NOT promoted): parallelism n_ch={unc_par['n_ch']} "
      f"q={unc_par['q_water_W']} W T={unc_par['temp_C']} C | depth D={unc_dep['D']} "
      f"q={unc_dep['q_water_W']} W T={unc_dep['temp_C']} C")
winner_q = champ["q_water_W"] if champ else inc["q_water_W"]
margin = (winner_q - inc["q_water_W"]) / inc["q_water_W"] * 100.0
max_depth_ok = max((r["D"] for r in depth_rows if r["converged"] and r["in_band"]), default=0)
print(f"\nincumbent (n_ch=16,D=24): q={inc['q_water_W']} W | champion: {json.dumps(champ)[:160] if champ else 'none'}")
print(f"margin over incumbent: {margin:+.1f}%  | max converged in-band series depth: {max_depth_ok}")

receipt = {"sweep": "G-2 topology (+G-7 chimney)", "utc": datetime.now(timezone.utc).isoformat(),
           "mode": MODE, "physics": "same v63 compute_flow, constants patched per case",
           "constraints": {"aperture_m2": APERTURE_TARGET, "band_hi_C": TEMP_BAND_HI,
                           "radiative_ceiling_C": RAD_CEIL, "resid_tol": RESID_TOL},
           "parallelism_rows": par_rows, "depth_rows": depth_rows,
           "chimney_rows": chim_rows, "champion": champ,
           "incumbent_q_W": inc["q_water_W"], "margin_pct": round(margin, 2),
           "max_converged_inband_depth": max_depth_ok,
           "gaps_cheater_pods": ["GAP -> cheater pod: manifold-balancing-hardware (v63 assumes equal split across n_ch; real manifolds need orifice balancing — no corpus cell)"]}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
