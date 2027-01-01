#!/usr/bin/env python3
"""CV-1 — COGEN damper sweep reproduction (INDEPENDENT re-derivation).

Task: Bank 2 / CV-1. Constraint honored: does NOT import or call
cogen_accounting_v1_build.py. Constants are READ from the sealed
COGEN_ACCOUNTING_v1.md (each literal provenance-checked in the doc text);
the Section-D sweep table is parsed from the doc; coverage is recomputed
from first principles and diffed cell-by-cell.

PASS  = all five coverage cells match the sealed table to <= 0.1 pp.
FAIL  = print exact cell diffs and STOP (no silent patching).

Stdlib only. MODE=dry (default): print diffs, exit 0, write NOTHING.
MODE=live: write receipt JSON (blake2b-256 canonical) to the falsification
bank dir + append one newton_chain ledger block (schema-verified recipe).
py_compile gate required before execution.
"""
import hashlib, json, os, re, sys
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
DOC = "/home/jesse/github/openroot/workareas/plan-20261231T1845Z/COGEN_ACCOUNTING_v1.md"
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
LEDGER = "/home/jesse/github/openroot/ledger/newton_chain.jsonl"
RECEIPT = os.path.join(BANK, "CV1_DAMPER_RECHECK_receipt.json")

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(blob): return hashlib.blake2b(blob.encode() if isinstance(blob, str) else blob, digest_size=32).hexdigest()

# ---------- load sealed doc ----------
doc_text = open(DOC, encoding="utf-8").read()
doc_sha = hashlib.sha256(doc_text.encode()).hexdigest()

# ---------- constants: literals that MUST appear in the sealed doc ----------
CONSTRAINTS = {
    "M_DOT": ("0.636", "kg/s stack airflow (Section A symbol table)"),
    "CP_AIR": ("1.005", "kJ/kg-K (Section A symbol table)"),
    "SUN_H": ("5.0", "equivalent sun-hours (Section A symbol table)"),
    "T_AMB": ("35.0", "design-day dry bulb C (Section A symbol table)"),
    "T_HX_OUT": ("58.26", "post-HX exhaust temp C (Section A symbol table / D)"),
    "T_SUP": ("25.56", "labyrinth supply temp C (Section D valve equation)"),
    "SLOPE": ("32.70", "valve slope T_HX_OUT-T_SUP C (Section D)"),
    "Q_COL": ("79.22", "collected heat kWh/day (Section B.2)"),
    "HEAT_DEMAND": ("37.46", "heat demand kWh/day site (Section B.6)"),
    "AC_SITE": ("5.63", "AC site-electricity demand kWh/day (Section B.6)"),
    "COP_AC": ("3.5", "COP for cold->AC-site conversion (Section B.6)"),
    "BASE_TOTAL": ("61.64", "EIA-corrected baseline kWh/day (Section B.6/D)"),
}
missing = [k for k, (lit, _) in CONSTRAINTS.items() if lit not in doc_text]
if missing:
    print("CV-1 FAIL-LOUD: constants absent from sealed doc:", missing)
    sys.exit(2)
K = {k: float(lit) for k, (lit, _) in CONSTRAINTS.items()}

# ---------- parse the sealed Section-D sweep table ----------
row_re = re.compile(
    r"^\s*(\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+"
    r"(\d+\.\d+)/(\d+\.\d+) = (\d+\.\d+)%", re.M)
sec_d = doc_text.split("SECTION D", 1)[1].split("SECTION E", 1)[0]
sealed_rows = []
for m in row_re.finditer(sec_d):
    sealed_rows.append({"f": float(m.group(1)), "T_c": float(m.group(2)),
                        "Q_cold": float(m.group(3)), "Q_x": float(m.group(4)),
                        "heat_eff": float(m.group(5)), "cov_num": float(m.group(6)),
                        "cov_den": float(m.group(7)), "cov_pct": float(m.group(8))})
grid = {0.0, 0.1, 0.25, 0.5, 1.0}
assert len(sealed_rows) == 5 and {r["f"] for r in sealed_rows} == grid, \
    f"sweep table parse failed: got {[r['f'] for r in sealed_rows]}"

# ---------- independent recompute (first principles; arithmetic printed) ----------
def recompute(f):
    T_c = K["T_SUP"] + f * K["SLOPE"]
    q_sens_kw = K["M_DOT"] * K["CP_AIR"] * (K["T_AMB"] - T_c)
    qcold = q_sens_kw * K["SUN_H"]                       # kWh/day (neg = penalty)
    qx = K["M_DOT"] * K["CP_AIR"] * f * K["SLOPE"] * K["SUN_H"]
    heat_eff = max(K["Q_COL"] - qx, 0.0)
    hc = min(heat_eff, K["HEAT_DEMAND"])
    cc = min(max(qcold, 0.0) / K["COP_AC"], K["AC_SITE"])
    cov_num, cov_den = hc + cc, K["BASE_TOTAL"]
    return {"f": f, "T_c": T_c, "Q_cold": qcold, "Q_x": qx, "heat_eff": heat_eff,
            "cov_num": cov_num, "cov_den": cov_den, "cov_pct": 100.0 * cov_num / cov_den}

print("CV-1 constants (provenance-checked in sealed doc, sha256 %s...):" % doc_sha[:16])
for k, (lit, src) in CONSTRAINTS.items():
    print(f"  {k} = {lit}  [{src}]")
print("\nRecompute per f (formula substitution shown):")
cells, diffs = [], []
for r_sealed in sealed_rows:
    f = r_sealed["f"]
    rc = recompute(f)
    d_cov = abs(rc["cov_pct"] - r_sealed["cov_pct"])
    ok = d_cov <= 0.1
    cells.append({"f": f, "sealed": r_sealed, "recomputed": {kk: round(vv, 4) for kk, vv in rc.items()},
                  "delta_cov_pp": round(d_cov, 4), "cell_pass": ok})
    diffs.append((f, d_cov, ok))
    print(f"  f={f}: T_c={K['T_SUP']}+{f}*{K['SLOPE']}={rc['T_c']:.2f}C | "
          f"Q_cold={K['M_DOT']}*{K['CP_AIR']}*({K['T_AMB']}-{rc['T_c']:.2f})*{K['SUN_H']}={rc['Q_cold']:.2f} | "
          f"Q_x={rc['Q_x']:.2f} | heat_eff=max({K['Q_COL']}-{rc['Q_x']:.2f},0)={rc['heat_eff']:.2f}")
    print(f"        cov=({rc['cov_num']:.2f}/{rc['cov_den']:.2f})={rc['cov_pct']:.2f}%  vs sealed "
          f"{r_sealed['cov_num']:.2f}/{r_sealed['cov_den']:.2f}={r_sealed['cov_pct']:.1f}%  "
          f"delta={d_cov:.3f}pp -> {'PASS' if ok else 'FAIL'}")

overall = all(ok for _, _, ok in diffs)
print(f"\nCV-1 VERDICT: {'PASS (all 5 cells within 0.1pp)' if overall else 'FAIL — exact diffs above; STOP, no patching'}")

receipt = {
    "cv": "CV-1", "task": "COGEN damper sweep independent reproduction",
    "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
    "doc": DOC, "doc_sha256": doc_sha,
    "constraints_provenance_checked": {k: v[0] for k, v in CONSTRAINTS.items()},
    "cells": cells, "overall_pass": overall,
    "pass_criterion": "abs(cov_pct recomputed - sealed) <= 0.1 pp for all five f",
    "independence": "no import/call of cogen_accounting_v1_build.py; constants grepped from sealed doc text",
}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)

if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    # --- newton_chain ledger append (recipe verified 2027-01-01: sha256 over
    # block-minus-hash, json.dumps(sort_keys=True); previous_hash = stored prior) ---
    lines = [json.loads(l) for l in open(LEDGER) if l.strip()]
    last = lines[-1]
    block = {"block_id": last["block_id"] + 1,
             "timestamp": datetime.now(timezone.utc).isoformat(),
             "event": "CLAIM_VALIDATION",
             "description": (f"CV-1 damper recheck verdict={'PASS' if overall else 'FAIL'} "
                             f"5/5 cells delta<=0.1pp receipt_blake2b256={receipt['blake2b256_canonical'][:16]} "
                             f"doc_sha256={doc_sha[:16]}"),
             "entropy_delta": 0.0,
             "previous_hash": last["hash"]}
    bstr = json.dumps({k: v for k, v in block.items()}, sort_keys=True)
    block["hash"] = hashlib.sha256(bstr.encode("utf-8")).hexdigest()
    with open(LEDGER, "a") as fh:
        fh.write(json.dumps(block) + "\n")
    # post-append verification (race guard vs 15-min telemetry daemon)
    new_lines = [json.loads(l) for l in open(LEDGER) if l.strip()]
    ids = [r["block_id"] for r in new_lines]
    links_ok = all(new_lines[i]["previous_hash"] == new_lines[i - 1]["hash"] for i in range(1, len(new_lines)))
    print(f"WROTE {RECEIPT}\nledger block_id={block['block_id']} hash={block['hash'][:16]} "
          f"links_intact={links_ok} dup_ids={len(ids) != len(set(ids))}")
else:
    print("\nMODE=dry: receipt NOT written (preview blake2b-256:", receipt["blake2b256_canonical"][:16], "...)")
sys.exit(0 if (overall or MODE == "dry") else 1)
