#!/usr/bin/env python3
"""benefit_extractor_v0.py - Extract actionable build kits from guide data files.

Reads JSON guide specs from docs/visual_guides/. Prints plain-text step-by-step
build instructions suitable for TTS playback or direct reading. Zero crypto
knowledge required to use output; provenance verification happens upstream.

Usage:
    python3 benefit_extractor_v0.py --list          Show available kits
    python3 benefit_extractor_v0.py shelter-f1      Print full kit guidance
"""
import json
import sys
from pathlib import Path

GUIDES_DIR = Path(__file__).resolve().parent.parent / "docs" / "visual_guides"


def load_catalog():
    catalog_path = GUIDES_DIR / "catalog.json"
    if not catalog_path.exists():
        return {}
    with open(catalog_path) as f:
        cat = json.load(f)
    result = {}
    for gid, entry in cat.get("guides", {}).items():
        gpath = GUIDES_DIR / entry.get("file", "")
        if gpath.exists():
            try:
                with open(gpath) as f:
                    result[gid] = json.load(f)
            except Exception:
                pass
    return result


def print_kit(gid, spec):
    line = lambda s: print(s)
    eq = "=" * 60
    line(eq)
    line(spec.get("title", gid).upper())
    line(eq)
    mins = str(spec.get("estimated_minutes", "?"))
    diff = str(spec.get("difficulty", "?"))
    line("")
    line("Time estimate: " + mins + " minutes")
    line("Difficulty: " + diff)

    mats = spec.get("materials", [])
    if mats:
        line("")
        line("Materials:")
        for m in mats:
            line("  - " + str(m))

    steps = spec.get("steps", [])
    if steps:
        line("")
        line("Steps:")
        for st in steps:
            line("  " + str(st.get("n", "?")) + ". " + str(st.get("text", "")))

    maint = spec.get("maintenance")
    if maint:
        line("")
        line("Maintenance: " + str(maint))

    cost = spec.get("cost_estimate_usd")
    if cost:
        line("")
        line("Cost range: $" + str(cost[0]) + " to $" + str(cost[1]))

    line("")
    line(eq)


def main():
    args = sys.argv[1:]
    kits = load_catalog()

    if not args or args[0] in ("--help", "-h"):
        print(__doc__)
        return 0

    if args[0] == "--list":
        if not kits:
            print("No guide data found in " + str(GUIDES_DIR))
            return 1
        print("Available build kits:")
        for gid in sorted(kits):
            title = kits[gid].get("title", gid)
            nsteps = len(kits[gid].get("steps", []))
            print("  " + gid + "  (" + str(nsteps) + " steps)  " + title)
        return 0

    gid = args[0]
    if gid not in kits:
        print("Unknown kit: " + gid)
        print("Run with --list to see available kits.")
        return 1

    print_kit(gid, kits[gid])
    return 0


if __name__ == "__main__":
    sys.exit(main())