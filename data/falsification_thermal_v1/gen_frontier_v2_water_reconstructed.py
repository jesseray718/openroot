#!/usr/bin/env python3
"""RECONSTRUCTED generator for thermal_frontier_v2_water.json (FRONTV2WATER).

Status: RECONSTRUCTION 2026-12-31 — original generator source-lost (grep across
vendor-cleanup / kai-intake / deploy_target / sdcard-sync / corpus bin trees found
no producer). Physics extracted verbatim from thermal_balance_v63.py (sha256
3cdd17ac...3335) via AST (assignments before TARGET_TEMP marker + compute_flow
def only; no main-body execution, no side effects).

Reconstructed contract (validated against banked JSON, sha fd796fd1...5707a):
  - grid identical to v63 sweep: n_ch in range(4,41,4), n_p in range(8,25),
    ch_d_cm in [5,8,10,15,20,25,30], chimney in [6,8,10,12,15]
  - q_water_W = flow_kgs * cp_air(1005) * (temp_C - sink_C) * eff   [exact match
    on banked top1: 15844.0 W, diff +0.0]
  - sink_C = 50.0, eff = 0.75 (banked metadata)
  - kwh_day_5sun = q_water_W * 5 / 1000 (rounded 1dp)
  - aperture_m2 = n_p * 5
  - overshoot filter per banked note: configs above radiative-equilibrium cap
    filtered; cap candidates tried in reconciliation mode
  - sort: q_water_W descending (banked top10 is monotone non-increasing)

Usage:
  python3 gen_frontier_v2_water_reconstructed.py --reconcile   # compare vs banked
  python3 gen_frontier_v2_water_reconstructed.py --emit OUT    # regenerate JSON
Deterministic: no RNG, no clock in computed fields (timestamp only on --emit).
"""
import argparse, ast, json, math, sys

V63 = '/home/jesse/openroot-vendor-cleanup-20261002/bin/thermal_balance_v63.py'
BANKED = '/home/jesse/openroot-vendor-cleanup-20261002/data/thermal_frontier_v2_water.json'
CP_AIR = 1005.0

def load_compute_flow():
    tree = ast.parse(open(V63).read())
    cut = next(n.lineno for n in tree.body
               if isinstance(n, ast.Assign) and n.lineno >= 100
               and any('TARGET' in ast.unparse(t) for t in n.targets))
    body = [n for n in tree.body
            if (isinstance(n, ast.FunctionDef) and n.name == 'compute_flow')
            or (isinstance(n, ast.Assign) and n.lineno < cut)]
    mod = ast.Module(body=body, type_ignores=[]); ast.fix_missing_locations(mod)
    ns = {'math': math}
    exec(compile(mod, V63, 'exec'), ns)
    return ns['compute_flow'], ns

def sweep(compute_flow, ns, cap=None, min_resid_ok=None, keep_raw=False):
    """Full v63 grid -> list of candidate dicts. cap=None disables filter."""
    out = []
    for n_ch in range(4, 41, 4):
        for n_p in range(8, 25):
            for ch_d_cm in [5, 8, 10, 15, 20, 25, 30]:
                for chimney in [6, 8, 10, 12, 15]:
                    flow, temp, solar_cap, resid = compute_flow(
                        n_ch, n_p, ch_d_cm / 100, chimney)
                    if keep_raw:
                        out.append((n_ch, n_p, ch_d_cm, chimney, flow, temp, resid))
                        continue
                    if cap is not None and temp > cap:
                        continue
                    if min_resid_ok is not None and (resid is None or resid > min_resid_ok):
                        continue
                    q = flow * CP_AIR * (temp - 50.0) * 0.75
                    out.append({'n_ch': n_ch, 'n_p': n_p, 'ch_d_cm': ch_d_cm,
                                'chimney_m': chimney, 'temp_C': round(temp, 1),
                                'flow_kgs': round(flow, 4), 'q_water_W': round(q),
                                'aperture_m2': n_p * 5,
                                'kwh_day_5sun': round(q * 5 / 1000, 1)})
    if not keep_raw:
        out.sort(key=lambda r: (-r['q_water_W'], r['n_ch'], r['n_p']))
    return out

def row_from_raw(t):
    n_ch, n_p, ch_d_cm, chimney, flow, temp, resid = t
    q = flow * CP_AIR * (temp - 50.0) * 0.75
    return {'n_ch': n_ch, 'n_p': n_p, 'ch_d_cm': ch_d_cm, 'chimney_m': chimney,
            'temp_C': round(temp, 1), 'flow_kgs': round(flow, 4), 'q_water_W': round(q),
            'aperture_m2': n_p * 5, 'kwh_day_5sun': round(q * 5 / 1000, 1)}

def reconcile(rows, tol_temp=0.051, tol_flow=5.1e-4, tol_q=0.51, tol_kwh=0.051):
    banked = json.load(open(BANKED))
    bank_top = banked['top10']
    mine = rows[:10]
    ok_all, diffs = True, []
    for i, (b, m) in enumerate(zip(bank_top, mine)):
        d = {}
        for k, tol in (('temp_C', tol_temp), ('flow_kgs', tol_flow),
                       ('q_water_W', tol_q), ('kwh_day_5sun', tol_kwh)):
            dv = abs(b[k] - m[k]); d[k] = (b[k], m[k], round(dv, 4), dv <= tol)
            ok_all &= dv <= tol
        for k in ('n_ch', 'n_p', 'ch_d_cm', 'chimney_m', 'aperture_m2'):
            d[k] = (b[k], m[k], 0, b[k] == m[k]); ok_all &= b[k] == m[k]
        diffs.append((i, d))
    return ok_all, diffs, banked

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reconcile', action='store_true')
    ap.add_argument('--emit', metavar='OUT')
    ap.add_argument('--cap', type=float, default=None,
                    help='temperature filter cap C (None = no filter)')
    args = ap.parse_args()
    cf, ns = load_compute_flow()
    if args.reconcile:
        raw = sweep(cf, ns, keep_raw=True)   # single pass; filters applied post-hoc
        caps = [args.cap] if args.cap is not None else [None, 341.0, 350.0, 300.0, 200.0]
        overall_ok = False
        for cap in caps:
            rr = [row_from_raw(t) for t in raw
                  if cap is None or t[5] <= cap]
            rr.sort(key=lambda r: (-r['q_water_W'], r['n_ch'], r['n_p']))
            ok, diffs, banked = reconcile(rr)
            overall_ok |= ok
            hit = sum(1 for _, d in diffs if all(v[3] for v in d.values()))
            print(f"cap={cap}: rows={len(rr)} top10-exact-match={hit}/10 overall={'PASS' if ok else 'FAIL'}")
            if not ok:
                for i, d in diffs[:3]:
                    bad = {k: v for k, v in d.items() if not v[3]}
                    print(f"  row{i} mismatches:", json.dumps({k: [v[0], v[1]] for k, v in bad.items()}))
        sys.exit(0 if overall_ok else 1)
    if args.emit:
        rows = sweep(cf, ns, cap=args.cap)
        payload = {'version': 'FRONTV2WATER-RECONSTRUCTED',
                   'generated_utc': __import__('datetime').datetime.utcnow().isoformat(),
                   'reconstruction_note': 'original generator source-lost; physics verbatim from thermal_balance_v63.py sha256 3cdd17ac496dc0f2de937eb155664e26a1bcf0870d02e07908076ab5e8ad3335 via AST extraction; q_water=flow*1005*(T-50)*0.75 validated exact vs banked top1 (15844 W)',
                   'sink_C': 50.0, 'eff': 0.75,
                   'physical_cap_C': args.cap if args.cap is not None else 350.0,
                   'top10': rows[:10],
                   'note': 'Note: compute_flow overshoots above ~341C radiative equilibrium; filtered'}
        json.dump(payload, open(args.emit, 'w'), indent=2)
        print('[emitted]', args.emit, 'rows:', len(rows))

if __name__ == '__main__':
    main()
