#!/usr/bin/env python3
"""validate_lexicon_v1.py — read-only integrity checks for lexicon_v1 JSONL.

Checks: unique base-36 codes; valid provenance tiers on every record;
non-empty counter_case/falsifier on chord edges; acyclic supersedes_sha256
chains; drift entries must carry evidence_locator or an explicit gap ref.
Exit 0 = all pass; nonzero = violations printed to stdout.
"""
import json, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
TIERS = {"MEASURED", "DETERMINISTIC", "OPERATOR-ASSERTED", "MODEL-INFERRED"}
CODES = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")
errors = []

def load(name):
    path = os.path.join(HERE, name)
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                errors.append(f"{name}:{i}: bad JSON ({e})")
    return rows

# kingdoms
kings = load("kingdoms_36.jsonl")
seen = set()
for r in kings:
    c = r.get("code")
    if c not in CODES:
        errors.append(f"kingdoms: invalid base-36 code {c!r}")
    if c in seen:
        errors.append(f"kingdoms: duplicate code {c!r}")
    seen.add(c)
    if r.get("provenance") not in TIERS:
        errors.append(f"kingdoms[{c}]: bad tier {r.get('provenance')!r}")
if len(kings) != 36:
    errors.append(f"kingdoms: expected 36 rows, got {len(kings)}")

# chords
edges = load("chord_edges_v1.jsonl")
for r in edges:
    eid = r.get("edge_id", "?")
    if r.get("provenance") not in TIERS:
        errors.append(f"chords[{eid}]: bad tier")
    cc = r.get("counter_case") or ""
    if not cc.strip():
        errors.append(f"chords[{eid}]: empty counter_case/falsifier")
    if r.get("frm") not in CODES or r.get("to") not in CODES:
        errors.append(f"chords[{eid}]: endpoint not a base-36 code")
    # contested-lane guard: theology/atrocity lanes never MEASURED
    lane_map = {k["code"]: k.get("lane") for k in kings}
    for side in ("frm", "to"):
        if lane_map.get(r.get(side)) in ("HUMAN_MEANING",) and r.get("provenance") == "MEASURED":
            errors.append(f"chords[{eid}]: MEASURED on human-meaning lane ({side})")

# drift log acyclicity
drifts = load("drift_log_v1.jsonl")
by_hash = {}
for r in drifts:
    h = r.get("entry_sha256")
    if h:
        by_hash.setdefault(h, []).append(r.get("entry_id"))
for r in drifts:
    if r.get("provenance") not in TIERS:
        errors.append(f"drift[{r.get('entry_id')}]: bad tier")
    if not r.get("evidence_locator"):
        errors.append(f"drift[{r.get('entry_id')}]: missing evidence_locator/gap ref")

# cycle detection over supersedes graph
sup_graph = {}
id_by_hash = {}
for r in drifts + edges:
    key = r.get("entry_sha256") or r.get("edge_sha256")
    if key:
        id_by_hash[key] = r.get("entry_id") or r.get("edge_id")
for r in drifts:
    s = r.get("supersedes_sha256")
    if s:
        sup_graph[id_by_hash.get(s, f"MISSING:{s}")] = r.get("entry_id")
state = {}
def visit(n, stack):
    if state.get(n) == 1:
        errors.append(f"drift: supersede cycle at {n} ({' -> '.join(stack)})")
        return
    if state.get(n) == 2:
        return
    state[n] = 1
    nxt = sup_graph.get(n)
    if nxt:
        visit(nxt, stack + [n])
    state[n] = 2
for node in list(sup_graph.values()):
    visit(node, [])
missing = [t for t in sup_graph if t.startswith("MISSING:")]
for m in missing:
    errors.append(f"drift: dangling supersedes target {m}")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"PASS kingdoms={len(kings)} chords={len(edges)} drifts={len(drifts)} "
      f"(codes unique, tiers valid, falsifiers present, supersede chains acyclic)")
