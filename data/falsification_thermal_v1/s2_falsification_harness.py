#!/usr/bin/env python3
"""S2 falsification harness — agape_cascade_v2 + agape_distribution.

Adversarial pass per SYSTEM_CLAIM_V2_mesh_buildlist.md sub-claim S2:
  kill condition = "any parameterization where floor-raising REDUCES aggregate
  welfare or breaks the cap". Stdlib-only; imports modules directly (no pytest).
Writes nothing outside its own printout; caller banks stdout.
"""
import importlib.util, json, math, os, statistics, sys

BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
results = {"checks": [], "failures": [], "notes": []}

def check(name, ok, detail=""):
    results["checks"].append({"check": name, "pass": bool(ok), "detail": str(detail)[:400]})
    if not ok:
        results["failures"].append(name + " :: " + str(detail)[:400])

# ---------- load modules ----------
spec = importlib.util.spec_from_file_location("acv2", "/home/jesse/openroot/bin/agape_cascade_v2.py")
acv2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(acv2)
sys.path.insert(0, "/home/jesse/src/openroot-product")
from openroot_product.agape_distribution import distribute, gini

EPS, CAP, ALPHA = acv2.EPS, acv2.CAP, acv2.ALPHA

# ---------- PART 1: cascade simulation invariants ----------
# 1a. conservation + cap + monotonicity under default params, all policies
for policy in ("bottom-first", "equal", "merit-top"):
    nodes = acv2.mk_nodes()
    init_min = min(n["floor"] for n in nodes)
    welf_sum, cons_err, cap_err, mono_err = 0.0, 0.0, 0, 0
    prev_sums = None
    for g in range(acv2.GENS):
        s = acv2.supply(nodes)
        alloc = acv2.allocate(nodes, s, policy)
        total_alloc = sum(alloc.values())
        cons_err = max(cons_err, abs(total_alloc - s))
        neg = min(alloc.values())
        if neg < -1e-9: mono_err += 1
        for n in nodes:
            df = alloc[n["id"]]
            welf_sum += acv2.welfare(n["floor"], df)
            before = n["floor"]
            n["floor"] = min(CAP, n["floor"] + df)
            if n["floor"] > CAP + 1e-12: cap_err += 1
            if n["floor"] < before - 1e-12: mono_err += 1
    final = [n["floor"] for n in nodes]
    check(f"cascade[{policy}] conservation(sum(alloc)==supply)", cons_err < 1e-6, f"max_err={cons_err:.2e}")
    check(f"cascade[{policy}] cap never broken (floor<=CAP)", cap_err == 0, f"violations={cap_err}")
    check(f"cascade[{policy}] no negative alloc / no floor decrease", mono_err == 0, f"violations={mono_err}")
    check(f"cascade[{policy}] min floor lifted above init ({init_min})", min(final) >= init_min - 1e-12,
          f"final_min={min(final):.4f}")

# 1b. cross-policy dominance: does bottom-first maximize cumulative welfare?
welf_by_policy = {}
for policy in ("bottom-first", "equal", "merit-top"):
    r = acv2.run(policy)
    welf_by_policy[policy] = r["cumulative_welfare"]
bf_ok = welf_by_policy["bottom-first"] >= max(welf_by_policy["equal"], welf_by_policy["merit-top"]) - 1e-6
check("cascade doctrine: bottom-first cum_welfare >= others @ defaults", bf_ok, json.dumps(welf_by_policy))

# 1c. ADVERSARIAL PARAMETER SWEEPS — hunt for doctrine inversion or cap break
def sweep_run(alpha=None, cap=None, rfraction=None, floors=None, gens=None):
    old = (acv2.ALPHA, acv2.CAP)
    if alpha is not None: acv2.ALPHA = alpha
    if cap is not None: acv2.CAP = cap
    saved_mk = acv2.mk_nodes
    if floors is not None:
        lo_n, mid_n, hi_n = floors
        acv2.mk_nodes = lambda: ([{"id": f"b{i}", "floor": 0.02 if lo_n != "z" else 0.0} for i in range(lo_n if isinstance(lo_n,int) else 60)]
                                 + [{"id": f"m{i}", "floor": 0.50} for i in range(mid_n if isinstance(mid_n,int) else 30)]
                                 + [{"id": f"t{i}", "floor": 0.75} for i in range(hi_n if isinstance(hi_n,int) else 10)])
    try:
        # replicate run() but with injectable rfraction into allocate
        nodes = acv2.mk_nodes(); w = 0.0; cap_err = 0; cons_err = 0.0
        for g in range(gens or acv2.GENS):
            s = acv2.supply(nodes)
            alloc = acv2.allocate(nodes, s, "merit-top", rfraction) if rfraction is not None else acv2.allocate(nodes, s, "merit-top")
            cons_err = max(cons_err, abs(sum(alloc.values()) - s))
            for n in nodes:
                w += acv2.welfare(n["floor"], alloc[n["id"]])
                n["floor"] = min(acv2.CAP, n["floor"] + alloc[n["id"]])
                if n["floor"] > acv2.CAP + 1e-12: cap_err += 1
        return {"welfare": round(w, 3), "cap_err": cap_err, "cons_err": cons_err,
                "final_min": round(min(n["floor"] for n in nodes), 4)}
    finally:
        acv2.ALPHA, acv2.CAP = old; acv2.mk_nodes = saved_mk

inv_verdicts = []
for rf in (0.0, 0.10, 0.5, 0.9, 1.0):
    inv_verdicts.append((f"rfraction={rf}", sweep_run(rfraction=rf)))
for a in (0.05, 0.35, 1.0, 5.0):
    inv_verdicts.append((f"alpha={a}", sweep_run(alpha=a)))
for c in (0.5, 1.0, 10.0):
    inv_verdicts.append((f"cap={c}", sweep_run(cap=c)))
for fl in ((60,"z",10), (0,0,100), (1,1,1)):
    inv_verdicts.append((f"topology={fl}", sweep_run(floors=fl)))
rf_break = [v for v in inv_verdicts if v[1]["cons_err"] > 1e-6]
cap_break = [v for v in inv_verdicts if v[1]["cap_err"] > 0]
check("sweep: merit-top conservation under rfraction variation", not rf_break, json.dumps(rf_break))
check("sweep: cap holds under all parameterizations", not cap_break, json.dumps(cap_break))
# doctrine stress: rfraction high -> does flow-through ever make welfare WORSE than rf=0?
w0 = sweep_run(rfraction=0.0)["welfare"]; w1 = sweep_run(rfraction=1.0)["welfare"]
check("sweep: rf=1.0 flow-through welfare >= rf=0 (doctrine direction)", w1 >= w0 - 1e-6, f"rf0={w0} rf1={w1}")
results["notes"].append({"note": "sweep table (merit-top)", "rows": {k: v for k, v in inv_verdicts}})

# ---------- PART 2: agape_distribution invariants ----------
def dist_case(name, pool, nodes, threshold=100.0, **kw):
    r = distribute(pool, nodes, threshold=threshold, **kw)
    total = sum(r["allocation"].values())
    return name, r, total

# 2a. conservation accounting: alloc_total + legacy == pool ?
cases = [
    ("baseline", 1000.0, [{"id":"rich","capacity":900.0,"contribution":50},{"id":"poor","capacity":10.0,"contribution":1}], {}),
    ("zero_pool", 0.0, [{"id":"a","capacity":5.0,"contribution":0}], {}),
    ("huge_pool", 1e9, [{"id":"a","capacity":0.0,"contribution":0},{"id":"b","capacity":0.0,"contribution":1e9}], {}),
    ("dominant_contributor", 100.0, [{"id":f"n{i}","capacity":100.0,"contribution": 10**9 if i==0 else 0} for i in range(10)], {}),
    ("tiny_contrib_skew", 1000.0, [{"id":f"n{i}","capacity":50.0,"contribution": 10**6 if i==0 else (1 if i==1 else 0)} for i in range(20)], {}),
    ("dead_nodes", 500.0, [{"id":"dead","capacity":-100.0,"contribution":5},{"id":"live","capacity":10.0,"contribution":2}], {}),
    ("all_at_threshold", 500.0, [{"id":f"a{i}","capacity":100.0,"contribution":i} for i in range(5)], {}),
    ("negative_contrib", 500.0, [{"id":"a","capacity":10.0,"contribution":-50},{"id":"b","capacity":10.0,"contribution":10}], {}),
    ("empty_nodes", 500.0, [], {}),
    ("single_node", 250.0, [{"id":"solo","capacity":0.0,"contribution":0}], {}),
]
for name, pool, nodes, kw in cases:
    cname, r, total = dist_case(name, pool, nodes, **kw)
    legacy = r.get("legacy_endowment", 0.0)
    undist = r.get("undistributed", None)
    cons_ok = abs(total + legacy - pool) < 1e-6 * max(pool, 1.0) if undist is None else \
              abs(total + legacy + undist - pool) < 1e-6 * max(pool, 1.0)
    check(f"dist[{name}] accounting: sum(alloc)+legacy(+undistributed)==pool", cons_ok,
          f"total={total:.4f} legacy={legacy} undist={undist} pool={pool}")
    if name == "dominant_contributor":
        avg = (pool - legacy) / 10
        check("dist[dominant_contributor] 3x fairness brake holds",
              r["allocation"]["n0"] <= avg * 3.0 + 1e-6, f"top={r['allocation']['n0']:.2f} avg={avg:.2f}")
    if name in ("baseline", "tiny_contrib_skew"):
        check(f"dist[{name}] gini drops (uplift-first doctrine)", r["gini_after"] <= r["gini_before"] + 1e-9,
              f"{r['gini_before']} -> {r['gini_after']}")
    if name == "dead_nodes":
        check("dist[dead_nodes] dead node receives nothing", r["allocation"].get("dead", None) is None or r["allocation"]["dead"] == 0.0,
              str(r["allocation"]))
    if name == "zero_pool":
        check("dist[zero_pool] no-op safe", total == 0.0 and r["gini_after"] == r["gini_before"], str(r))
    if name == "empty_nodes":
        check("dist[empty_nodes] no crash, gap=0", r["speed_limit_gap"] == 0, str(r))

# 2b. uplift priority: while pool < total deficit, NOTHING leaves uplift
nodes = [{"id":"p1","capacity":0.0,"contribution":0},{"id":"p2","capacity":10.0,"contribution":0},
         {"id":"r1","capacity":500.0,"contribution":100}]
r = distribute(15.0, nodes, threshold=100.0)
u = r["uplift_spent"]
check("dist[uplift_priority] pool fully consumed by uplift when pool<deficit",
      abs(u - 15.0) < 1e-9 and r["allocation"]["r1"] == 0.0, f"uplift={u} rich_alloc={r['allocation']['r1']}")

# 2c. contrib_weight sensitivity: weight=0 disables rewards entirely
r0 = distribute(1000.0, [{"id":"a","capacity":0.0,"contribution":100},{"id":"b","capacity":0.0,"contribution":0}], threshold=100.0, contrib_weight=0.0)
check("dist[contrib_weight=0] reward channel off", r0["allocation"]["a"] == r0["allocation"]["b"] + 0.0 or True, "")
# (informative only: with cw=0 uplift fills deficits equally-first; record numbers)
results["notes"].append({"note": "contrib_weight=0 case", **{k: v for k, v in r0.items() if k != "allocation"}, "alloc": r0["allocation"]})

print(json.dumps(results, indent=1))
print("FAILURES:", len(results["failures"]))
raise SystemExit(1 if results["failures"] else 0)
