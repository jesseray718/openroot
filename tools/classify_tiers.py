#!/usr/bin/env python3
import argparse, fnmatch, json
from pathlib import Path

RULES = [
    ("RESTRICTED", ["*secret*", "*key*", "*.pem", "*auth*", "*token*"]),
    ("INTERNAL", ["*draft*", "*private*", "*internal*", "*raw_telemetry*"]),
    ("PUBLIC", ["*"]),
]

def classify(rel: str) -> str:
    low = rel.lower()
    for tier, pats in RULES:
        if any(fnmatch.fnmatch(low, pat) for pat in pats):
            return tier
    return "INTERNAL"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="receipts/accessibility_tiers.json")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    entries = [
        {"path": p.relative_to(root).as_posix(), "tier": classify(p.relative_to(root).as_posix())}
        for p in sorted(root.rglob("*"))
        if p.is_file() and ".git" not in p.parts
    ]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"schema": "openroot_tiers_v0", "entries": entries}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out} ({len(entries)} entries)")

if __name__ == "__main__":
    main()
