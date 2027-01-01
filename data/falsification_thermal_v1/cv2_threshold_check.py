#!/usr/bin/env python3
"""CV-2 — Falsification threshold arithmetic check (28.66 C kill threshold).

Task: Bank 2 / CV-2. Verify the sealed COGEN_ACCOUNTING_v1.md threshold:
recompute T_supply from eps=0.75 (instead of the doc's eps=0.90) using the
doc's own Stull wet-bulb inputs (35 C / 40% RH -> 24.51 C) and confirm it
lands at 28.66 C. If it does NOT: print both numbers and the delta — do not
edit the sealed doc (Gate 10, append-only).

Stdlib only. MODE=dry (default): print and exit 0, write NOTHING.
MODE=live: receipt JSON (blake2b-256 canonical) to falsification bank dir +
one newton_chain ledger block (schema recipe verified 2027-01-01).
py_compile gate required before execution.
"""
import hashlib, json, os, sys
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
DOC = "/home/jesse/github/openroot/workareas/plan-20261231T1845Z/COGEN_ACCOUNTING_v1.md"
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
LEDGER = "/home/jesse/github/openroot/ledger/newton_chain.jsonl"
RECEIPT = os.path.join(BANK, "CV2_THRESHOLD_CHECK_receipt.json")

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(blob): return hashlib.blake2b(blob.encode() if isinstance(blob, str) else blob, digest_size=32).hexdigest()

doc_text = open(DOC, encoding="utf-8").read()
doc_sha = hashlib.sha256(doc_text.encode()).hexdigest()

# ---------- constants grepped from the sealed doc (provenance-checked) ----------
LITS = {"T_WB": "24.51", "T_AMB": "35.0", "EPS_DOC": "0.90",
        "THRESHOLD": "28.66", "T_SUP_DOC": "25.56"}
missing = {k: v for k, v in LITS.items() if v not in doc_text}
if missing:
    print("CV-2 FAIL-LOUD: literals absent from sealed doc:", missing)
    sys.exit(2)
T_WB, T_AMB = 24.51, 35.0
EPS_DOC, THRESHOLD, T_SUP_DOC = 0.90, 28.66, 25.56

# ---------- recompute ----------
# doc relation (Section B.2): T_SUP = T_WB + (1-eps)*(T_AMB - T_WB)
spread = T_AMB - T_WB                                  # 10.49 K
t_sup_eps090 = T_WB + (1 - EPS_DOC) * spread           # doc's own config, cross-check
t_sup_eps075 = T_WB + (1 - 0.75) * spread              # the check the task demands
delta_vs_threshold = THRESHOLD - t_sup_eps075          # signed
lands = abs(t_sup_eps075 - THRESHOLD) <= 0.05          # confirmation tolerance
margin_rule = THRESHOLD - T_SUP_DOC                    # where 28.66 ACTUALLY comes from
# eps implied BY the 28.66 threshold (inversion of the doc relation):
eps_implied_by_threshold = 1 - (THRESHOLD - T_WB) / spread

print("CV-2 threshold arithmetic (all constants provenance-checked in sealed doc sha256 %s...):" % doc_sha[:16])
print(f"  inputs: T_WB={T_WB} C (Stull 35C/40%RH), T_AMB={T_AMB} C, spread={spread:.2f} K")
print(f"  cross-check doc eps=0.90: T_SUP = {T_WB} + 0.10*{spread:.2f} = {t_sup_eps090:.3f} C "
      f"(sealed doc says {T_SUP_DOC}) delta={abs(t_sup_eps090-T_SUP_DOC):.3f} -> {'consistent' if abs(t_sup_eps090-T_SUP_DOC)<=0.01 else 'INCONSISTENT'}")
print(f"  CHECK eps=0.75: T_SUP = {T_WB} + 0.25*{spread:.2f} = {t_sup_eps075:.4f} C")
print(f"  sealed threshold: {THRESHOLD} C")
print(f"  CONFIRMATION: {'LANDS' if lands else 'DOES NOT LAND'} — recomputed {t_sup_eps075:.2f} vs threshold {THRESHOLD}, delta={delta_vs_threshold:+.2f} K")
print(f"  decomposition: {THRESHOLD} - {T_SUP_DOC} = {margin_rule:.2f} K  => the sealed threshold is a "
      f"MARGIN RULE (design supply + {margin_rule:.2f} K), not the eps=0.75 boundary ({t_sup_eps075:.2f} C).")
print(f"  inversion: T_supply > {THRESHOLD} implies eps < {eps_implied_by_threshold:.3f} (stricter than the doc's '(implies eps<0.75)' gloss; "
      f"degradation band eps in [{eps_implied_by_threshold:.2f}, 0.75) reads T_supply in [{t_sup_eps075:.2f}, {THRESHOLD}) WITHOUT tripping the kill threshold.")
verdict = "CONFIRMED" if lands else "MISMATCH_REGISTERED"
print(f"\nCV-2 VERDICT: {verdict} — sealed doc NOT edited (append-only Gate 10). "
      f"{'Threshold reproduces.' if lands else 'Erratum candidate flagged for operator authorization; see VERDICT report.'}")

receipt = {
    "cv": "CV-2", "task": "28.66C falsification threshold arithmetic check",
    "utc": datetime.now(timezone.utc).isoformat(), "mode": MODE,
    "doc": DOC, "doc_sha256": doc_sha,
    "inputs": {"T_WB_C": T_WB, "T_AMB_C": T_AMB, "spread_K": round(spread, 4)},
    "recomputed_eps075_T_supply_C": round(t_sup_eps075, 4),
    "sealed_threshold_C": THRESHOLD,
    "delta_threshold_minus_recomputed_K": round(delta_vs_threshold, 4),
    "cross_check_eps090_matches_doc": abs(t_sup_eps090 - T_SUP_DOC) <= 0.01,
    "margin_rule_K": round(margin_rule, 4),
    "eps_implied_by_threshold": round(eps_implied_by_threshold, 4),
    "verdict": verdict,
    "doc_edited": False,
    "finding": ("threshold = design-supply + 3.10 K margin, NOT the eps=0.75 psychrometric boundary "
                "(27.13 C). Kill-rule fires only below eps~0.60; band [0.60,0.75) degrades cooling "
                "without tripping it. Candidate append-only erratum pending operator word."),
}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)

if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    lines = [json.loads(l) for l in open(LEDGER) if l.strip()]
    last = lines[-1]
    block = {"block_id": last["block_id"] + 1,
             "timestamp": datetime.now(timezone.utc).isoformat(),
             "event": "CLAIM_VALIDATION",
             "description": (f"CV-2 threshold check verdict={verdict} recomputed_eps075={t_sup_eps075:.2f}C "
                             f"vs sealed {THRESHOLD}C delta={delta_vs_threshold:+.2f}K receipt_blake2b256={receipt['blake2b256_canonical'][:16]} "
                             f"doc_sha256={doc_sha[:16]}"),
             "entropy_delta": 0.0,
             "previous_hash": last["hash"]}
    bstr = json.dumps(block, sort_keys=True)
    block["hash"] = hashlib.sha256(bstr.encode("utf-8")).hexdigest()
    with open(LEDGER, "a") as fh:
        fh.write(json.dumps(block) + "\n")
    new_lines = [json.loads(l) for l in open(LEDGER) if l.strip()]
    ids = [r["block_id"] for r in new_lines]
    links_ok = all(new_lines[i]["previous_hash"] == new_lines[i - 1]["hash"] for i in range(1, len(new_lines)))
    print(f"WROTE {RECEIPT}\nledger block_id={block['block_id']} hash={block['hash'][:16]} "
          f"links_intact={links_ok} dup_ids={len(ids) != len(set(ids))}")
else:
    print("\nMODE=dry: receipt NOT written (preview blake2b-256:", receipt["blake2b256_canonical"][:16], "...)")
sys.exit(0)
