#!/usr/bin/env python3
"""S-4 Carnot-remainder discipline — corpus-wide language audit.

Operator directive: "Carnot 30% does not mean 70% loss; it means rejection BY THAT
COMPONENT, and the heat/cold remains captured and stored."

This script SWEEPS and LISTS ONLY — it never edits a sealed document. Two flag classes:
  P1 DISCARD-FRAMING: a line pairing rejection/efficiency vocabulary with discard verbs
     (wasted/discarded/thrown away/lost/goes nowhere...) — candidates for stream-language
     conversion in the append-only CORRECTIONS draft.
  P2 EFFICIENCY-WITHOUT-DISPOSITION: any N% efficiency/coverage/utilization figure whose
     line (or immediate continuation) lacks a complement-disposition token (storage/routed/
     captured/rejected-to/regen/sky...). Under the standing rule these are MALFORMED.

Scan scope (deterministic, enumerated in receipt):
  workarea plan docs + receipts mirror (mirror copies deduped by sha256), falsification
  bank markdown, canonical whitepapers, legacy unified_business_plan.md, plus hub corpus
  probes for discard vocabulary. Hits listed with filepath + line number + snippet.

Stdlib only. MODE=dry prints; MODE=live banks receipt.
"""
import hashlib, json, os, re, subprocess, sys
from datetime import datetime, timezone

MODE = os.environ.get("MODE", "dry")
BANK = "/home/jesse/openroot/data/falsification_thermal_v1"
RECEIPT = os.path.join(BANK, "S4_LANGUAGEAUDIT_receipt.json")
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
def b256(s): return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

WORKAREA = "/home/jesse/github/openroot/workareas/plan-20261231T1845Z"
MIRROR   = "/home/jesse/github/openroot/receipts/plan-convergence-20261231"
BANK_MD  = BANK
CANON    = "/home/jesse/github/openroot"

# --- enumerate scan targets ---
targets = []
for d in (WORKAREA, BANK_MD, os.path.join(CANON, "docs")):
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if os.path.isfile(p) and f.endswith(".md"):
                targets.append(p)
# legacy business plan (§14 home of the 93/74 framing) — locate deterministically
legacy_candidates = ["/home/jesse/openroot/unified_business_plan.md",
                     "/home/jesse/openroot/docs/unified_business_plan.md"]
for p in legacy_candidates:
    if os.path.isfile(p):
        targets.append(p)
        break
else:
    r = subprocess.run("find /home/jesse/openroot -maxdepth 3 -name 'unified_business_plan.md' 2>/dev/null | head -1",
                       shell=True, capture_output=True, text=True)
    lp = r.stdout.strip().splitlines()
    if lp and os.path.isfile(lp[0]):
        targets.append(lp[0])
# mirror dedupe by content hash (identical copies recorded once, mirror status noted)
seen_hash, scan_list, mirror_note = {}, [], []
for p in targets:
    h = hashlib.sha256(open(p,'rb').read()).hexdigest()[:16]
    if h in seen_hash:
        mirror_note.append({"file": p, "duplicate_of": seen_hash[h]})
        continue
    seen_hash[h] = p
    scan_list.append(p)

P1_VERBS = re.compile(r'\b(wast\w+|discar\w+|thrown away|throws? away|goes nowhere|is lost|are lost|'
                      r'lost to|dumped|vented to waste|purely loss|pure loss|just loss)\b', re.I)
P1_CTX   = re.compile(r'(carnot|efficien\w+|\d{1,3}(?:\.\d+)?\s*%|reject\w*|rejection|complement|'
                      r'utiliz\w+|coverage|conversion)', re.I)
DISPOSITION = re.compile(r'(storage|stored|routed|capture\w*|rejected to|to the (ground|soil|sky|labyrinth|'
                         r'tank|regen)|dumped to|returned to|fed to|supply\w* the|sent to)', re.I)
PCT_EFF = re.compile(r'\d{1,3}(?:\.\d+)?\s*%\s*(?:efficient|efficiency|utilization|useful|coverage|of the|'
                     r'rated|deliver\w*)?', re.I)

p1_hits, p2_hits = [], []
for p in scan_list:
    try:
        lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    except Exception as e:
        p1_hits.append({"file": p, "line": 0, "note": f"READ-ERROR {e}"})
        continue
    for i, ln in enumerate(lines, 1):
        low = ln.lower()
        if P1_VERBS.search(ln) and P1_CTX.search(ln):
            p1_hits.append({"file": p, "line": i, "snippet": ln.strip()[:220],
                             "class": "P1-discard-framing"})
        # P2: percentage-efficiency mention without disposition nearby (same line or +-1)
        if re.search(r'\d{1,3}(?:\.\d+)?\s*%', ln) and re.search(r'(efficien|utiliz|coverage|carnot|useful)', ln, re.I):
            ctx = "\n".join(lines[max(0,i-2):i+1])
            if not DISPOSITION.search(ctx):
                p2_hits.append({"file": p, "line": i, "snippet": ln.strip()[:220],
                                 "class": "P2-no-complement-disposition"})

# --- hub corpus probes (discard vocabulary inside pods) ---
hub_probes = {}
HQ = "python3 /home/jesse/bin/universal_pipeline/hub_query_v1.py"
for term in ('"wasted"', '"heat is lost"', '"discarded"', '"goes nowhere"', '"Carnot loss"'):
    try:
        out = subprocess.run(f"{HQ} '{term}' --limit 3", shell=True, capture_output=True,
                             text=True, timeout=90).stdout
        d = json.loads(out)
        hub_probes[term] = [{"pod": x["pod_path"].split("/")[-1], "locator": x["locator"],
                              "snippet": x["snippet"][:120]} for x in d.get("hits", [])]
    except Exception as e:
        hub_probes[term] = {"error": str(e)[:120]}

print(f"scanned {len(scan_list)} unique files ({len(mirror_note)} mirror duplicates deduped):")
for p in scan_list: print(f"  {p}")
print(f"\nP1 DISCARD-FRAMING hits: {len(p1_hits)}")
for h in p1_hits[:40]:
    print(f"  [{os.path.basename(h['file'])}:{h.get('line')}] {h.get('snippet','')[:150]}")
print(f"\nP2 EFFICIENCY-WITHOUT-DISPOSITION hits: {len(p2_hits)}")
for h in p2_hits[:60]:
    print(f"  [{os.path.basename(h['file'])}:{h.get('line')}] {h.get('snippet','')[:150]}")
print(f"\nhub corpus probes:")
for t, v in hub_probes.items():
    n = len(v) if isinstance(v, list) else v
    print(f"  {t}: {n if isinstance(v,list) else v}")
    if isinstance(v, list):
        for x in v[:2]:
            print(f"     {x['pod']} {x['locator']} | {x['snippet'][:90]}")

verdict = (f"AUDIT COMPLETE: {len(p1_hits)} P1 discard-framing candidates, {len(p2_hits)} P2 "
           f"missing-complement-disposition candidates across {len(scan_list)} unique files; "
           f"hub corpus probes returned {sum(len(v) for v in hub_probes.values() if isinstance(v,list))} "
           f"cell hits. Adjudication happens in the CORRECTIONS draft (append-only; sealed docs "
           f"NEVER edited) + standing Rule C-1: any efficiency figure must carry a "
           f"complement-disposition line naming where the rejected fraction goes.")
print("\nS-4:", verdict[:260], "...")

receipt = {"subtask": "S-4 carnot-remainder language audit", "utc": datetime.now(timezone.utc).isoformat(),
           "mode": MODE, "scan_scope": {"unique_files": len(scan_list), "files": scan_list,
                                          "mirror_dedupe": mirror_note},
           "p1_discard_framing": p1_hits, "p2_no_disposition": p2_hits,
           "hub_probes": hub_probes, "counts": {"p1": len(p1_hits), "p2": len(p2_hits)},
           "verdict": verdict,
           "note": "scan-and-list only; no sealed file touched; conversions drafted in CORRECTIONS_SERIAL_CARNOT_REMAINDER.md"}
blob = canon(receipt)
receipt["receipt_sha256"] = hashlib.sha256(blob.encode()).hexdigest()
receipt["blake2b256_canonical"] = b256(blob)
if MODE == "live":
    os.makedirs(BANK, exist_ok=True)
    json.dump(receipt, open(RECEIPT, "w"), indent=1)
    print("WROTE", RECEIPT, "blake2b-256:", receipt["blake2b256_canonical"][:16])
else:
    print("\nMODE=dry: receipt NOT written (preview b256:", receipt["blake2b256_canonical"][:16], ")")
