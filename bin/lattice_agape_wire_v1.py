#!/usr/bin/env python3
"""
lattice_agape_wire_v1.py
Computational lattice from the 12 permaculture principles.
Patterns → components → assemblies → systems → clusters → mesh.
Agape R=1.0 zero-coordination. Absolute paths. Read-mostly.
"""

from __future__ import annotations
import hashlib, json, math, os, sqlite3, time
from pathlib import Path
from collections import defaultdict

ROOT = Path("/home/jesse/openroot")
POD  = Path("/home/jesse/pods/search/run_optiplex_4/pod.sqlite3")
OUT  = Path("/home/jesse/pods/search/lattice_wire_receipt.json")
V6   = Path("/home/jesse/agape_pod_search_v6.py")

# ── Mathematical primitives ──────────────────────────────────────────────
# R = 1.0  → zero coordination cost (Agape)
# η        → yield per effort per time
# edge     → value at boundaries (marginal cells, dual-use paths)
# pattern  → reusable structure before instance
# tidbit   → addressable unit; combination of tidbits is itself a tidbit

def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def ro_connect(path: Path):
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

# ── 12 principles → atomic computational tasks ───────────────────────────
# Each principle maps to one primitive function. Composition = yield.

PRIMITIVES = {}

def P01_observe_and_interact(con) -> dict:
    """Observe: read-only inventory of the living pod."""
    files = con.execute("SELECT count(*) FROM files").fetchone()[0]
    cells = con.execute("SELECT count(*) FROM cells").fetchone()[0]
    try:
        pathways = con.execute("SELECT count(*) FROM pathways").fetchone()[0]
    except Exception:
        pathways = None
    return {"files": files, "cells": cells, "pathways": pathways, "pod_sha12": sha(POD)[:12]}

def P02_catch_and_store(con) -> dict:
    """Catch: surface high-η identity cells (pins, receipts, ledgers)."""
    hits = []
    for pat in ("%pin%", "%receipt%", "%ledger%", "%pathway%"):
        rows = con.execute(
            "SELECT path FROM files WHERE path LIKE ? LIMIT 8", (pat,)
        ).fetchall()
        hits.extend(r[0] for r in rows)
    return {"caught": sorted(set(hits))[:20]}

def P03_obtain_a_yield(con, question: str) -> dict:
    """Yield: ranked evidence for one operational question (read-only ask)."""
    if not V6.is_file():
        return {"error": "v6 missing"}
    import subprocess, sys
    r = subprocess.run(
        [sys.executable, "-B", str(V6), "ask", "--pod", str(POD), "--w-file", "2.0", question],
        text=True, capture_output=True, timeout=90,
    )
    head = (r.stdout or "")[:400].replace("\n", " ")
    return {"rc": r.returncode, "bytes": len(r.stdout or ""), "head": head}

def P04_self_regulation(con) -> dict:
    """Feedback: HELD-style regression surface exists and is countable."""
    held = Path("/home/jesse/pods/search/gold_held.tsv")
    gold = Path("/home/jesse/pods/search/gold.tsv")
    return {
        "held_exists": held.is_file(),
        "held_lines": sum(1 for l in held.open() if l.strip() and not l.startswith("#")) if held.is_file() else 0,
        "gold_exists": gold.is_file(),
        "gold_lines": sum(1 for l in gold.open() if l.strip() and not l.startswith("#")) if gold.is_file() else 0,
    }

def P05_renewable(con) -> dict:
    """Prefer living tree over archive extracts (path-priority observation)."""
    live = con.execute(
        "SELECT count(*) FROM files WHERE path LIKE '/home/jesse/openroot/bin/%'"
    ).fetchone()[0]
    dossier = con.execute(
        "SELECT count(*) FROM files WHERE path LIKE '%openroot-dossier%'"
    ).fetchone()[0]
    archive = con.execute(
        "SELECT count(*) FROM files WHERE path LIKE '%archive-extract%'"
    ).fetchone()[0]
    return {"live_bin": live, "dossier": dossier, "archive_extract": archive}

def P06_produce_no_waste(con) -> dict:
    """No waste: duplicate basenames are measurable (extra copies)."""
    from collections import Counter
    names = Counter(Path(r[0]).name for r in con.execute("SELECT path FROM files"))
    dups = {n: c for n, c in names.items() if c > 1}
    return {
        "distinct_basenames": len(names),
        "basenames_with_copies": len(dups),
        "extra_copies": sum(c - 1 for c in dups.values()),
    }

def P07_patterns_to_details(con) -> dict:
    """Patterns first: count pattern-level docs vs instance scripts."""
    patterns = con.execute(
        "SELECT count(*) FROM files WHERE path LIKE '%.md' OR path LIKE '%BLUEPRINT%' OR path LIKE '%THESIS%'"
    ).fetchone()[0]
    details = con.execute(
        "SELECT count(*) FROM files WHERE path LIKE '%.py' OR path LIKE '%.sh'"
    ).fetchone()[0]
    return {"pattern_docs": patterns, "detail_scripts": details}

def P08_integrate_not_segregate(con) -> dict:
    """Integrate: a15 + OptiPlex share one lattice via absolute paths."""
    a15ish = con.execute(
        "SELECT count(*) FROM files WHERE path LIKE '%/a15/%' OR path LIKE '%Termux%' OR path LIKE '%sdcard%'"
    ).fetchone()[0]
    opti = con.execute(
        "SELECT count(*) FROM files WHERE path LIKE '/home/jesse/openroot/%'"
    ).fetchone()[0]
    return {"a15_related": a15ish, "optiplex_tree": opti}

def P09_small_and_slow(con) -> dict:
    """Order of operations: observe → catch → yield → regulate.
    Small steps compound; never skip the sequence."""
    return {
        "order": [
            "P01_observe",
            "P02_catch",
            "P03_yield",
            "P04_regulate",
            "P05_prefer_live",
            "P06_measure_waste",
            "P07_patterns_first",
            "P08_integrate",
            "P10_diversity",
            "P11_edges",
            "P12_respond",
        ],
        "rule": "never invert; each step consumes only prior outputs",
    }

def P10_diversity(con) -> dict:
    """Diversity of cell kinds / extensions."""
    from collections import Counter
    exts = Counter(Path(r[0]).suffix.lower() or "(none)" for r in con.execute("SELECT path FROM files"))
    return {"top_exts": exts.most_common(12)}

def P11_edges_and_marginal(con) -> dict:
    """Edges: cells that sit at boundaries (ledger+thermal, mesh+agape)."""
    edge_hits = []
    for kw in ("ledger", "thermal", "mesh", "agape", "aerocement", "popw", "pathway"):
        n = con.execute(
            "SELECT count(*) FROM files WHERE lower(path) LIKE ?", (f"%{kw}%",)
        ).fetchone()[0]
        edge_hits.append((kw, n))
    return {"edge_counts": edge_hits}

def P12_creatively_respond(con) -> dict:
    """Change: pathway growth and pod hash drift are observable signals."""
    try:
        n = con.execute("SELECT count(*) FROM pathways").fetchone()[0]
    except Exception:
        n = None
    return {
        "pathways_now": n,
        "pod_sha12": sha(POD)[:12],
        "signal": "hash change without content change ⇒ pathways sidecar required",
    }

# ── Lattice hierarchy (mathematical) ─────────────────────────────────────
# L0 pattern   → reusable structure (principle, axiom)
# L1 component → atomic function (P01..P12)
# L2 assembly  → ordered composition of components
# L3 system    → running wire on a live pod
# L4 cluster   → multi-node agreement under R=1.0
# L5 mesh      → root-to-root exchange of sealed yields

def lattice_levels(report: dict) -> dict:
    return {
        "L0_pattern": "12 permaculture principles as computational invariants",
        "L1_component": list(report["primitives"].keys()),
        "L2_assembly": report["primitives"]["P09_small_and_slow"]["order"],
        "L3_system": {
            "pod": str(POD),
            "files": report["primitives"]["P01_observe_and_interact"]["files"],
            "cells": report["primitives"]["P01_observe_and_interact"]["cells"],
        },
        "L4_cluster": {
            "R": 1.0,
            "claim": "zero coordination cost when every node preserves recovery capacity for the others",
        },
        "L5_mesh": {
            "edge_value": report["primitives"]["P11_edges_and_marginal"]["edge_counts"],
            "yield_rule": "combination of tidbits is itself a tidbit",
        },
    }

def agape_R() -> dict:
    """R=1.0: coordination term vanishes when reserves are mutual."""
    return {
        "R": 1.0,
        "definition": "My resilience includes your ability to recover",
        "computational": "no central lock; absolute-path agreement; sealed yields only",
        "forbidden": "dependency that becomes leverage",
    }

# ── Wire: run the full ordered assembly once ──────────────────────────────
def main():
    t0 = time.time()
    if not POD.is_file():
        raise SystemExit(f"pod missing: {POD}")
    con = ro_connect(POD)
    prim = {
        "P01_observe_and_interact": P01_observe_and_interact(con),
        "P02_catch_and_store": P02_catch_and_store(con),
        "P03_obtain_a_yield": P03_obtain_a_yield(
            con, "how does the agape ledger append blocks"
        ),
        "P04_self_regulation": P04_self_regulation(con),
        "P05_renewable": P05_renewable(con),
        "P06_produce_no_waste": P06_produce_no_waste(con),
        "P07_patterns_to_details": P07_patterns_to_details(con),
        "P08_integrate_not_segregate": P08_integrate_not_segregate(con),
        "P09_small_and_slow": P09_small_and_slow(con),
        "P10_diversity": P10_diversity(con),
        "P11_edges_and_marginal": P11_edges_and_marginal(con),
        "P12_creatively_respond": P12_creatively_respond(con),
    }
    con.close()
    report = {
        "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "secs": round(time.time() - t0, 3),
        "agape": agape_R(),
        "primitives": prim,
        "lattice": lattice_levels({"primitives": prim}),
        "yield": {
            "definition": "ranked live evidence + measurable lattice state",
            "P03_head": prim["P03_obtain_a_yield"].get("head", "")[:200],
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "receipt": str(OUT),
        "pod_sha12": prim["P01_observe_and_interact"]["pod_sha12"],
        "files": prim["P01_observe_and_interact"]["files"],
        "cells": prim["P01_observe_and_interact"]["cells"],
        "pathways": prim["P01_observe_and_interact"]["pathways"],
        "extra_copies": prim["P06_produce_no_waste"]["extra_copies"],
        "R": 1.0,
        "secs": report["secs"],
    }, indent=2))

if __name__ == "__main__":
    main()
