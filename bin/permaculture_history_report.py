#!/usr/bin/env python3
"""
Inspects agape_permaculture_repeater.py and all permaculture state/ledger files
to list all 12 principles and every recorded action/cycle since inception.
"""

import json
import os
from collections import defaultdict
from pathlib import Path

PRINCIPLES_12 = [
    ("P01", "Observe and Interact"),
    ("P02", "Catch and Store Energy"),
    ("P03", "Obtain a Yield"),
    ("P04", "Apply Self-Regulation and Accept Feedback"),
    ("P05", "Use and Value Renewable Resources and Services"),
    ("P06", "Produce No Waste"),
    ("P07", "Design from Patterns to Details"),
    ("P08", "Integrate Rather Than Segregate"),
    ("P09", "Use Small and Slow Solutions"),
    ("P10", "Use and Value Diversity"),
    ("P11", "Use Edges and Value the Marginal"),
    ("P12", "Creatively Use and Respond to Change"),
]


def main() -> int:
    home = Path.home()
    openroot = home / "openroot"
    node = os.uname().nodename if hasattr(os, "uname") else "node"

    # 1. Locate repeater script & state files
    script_hits = sorted(str(p) for p in openroot.rglob("*permaculture*") if p.is_file())
    state_dir = openroot / "state" / "permaculture"

    print(f"=== PERMACULTURE REPEATER INSPECTION ({node}) ===")
    print("Files matching *permaculture*:")
    for s in script_hits:
        print(f"  - {s}")

    # 2. Parse all JSON / JSONL records in state/permaculture (and any optiplex_yield snapshots)
    records = []
    search_files = []
    if state_dir.exists():
        search_files.extend(sorted(state_dir.rglob("*.jsonl")))
        search_files.extend(sorted(state_dir.rglob("*.json")))
    for extra in [openroot / "state" / "optiplex_yield.json"]:
        if extra.exists():
            search_files.append(extra)

    seen_lines = set()
    for fp in search_files:
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if fp.suffix == ".jsonl":
            for raw in text.splitlines():
                ln = raw.strip()
                if not ln or ln in seen_lines:
                    continue
                seen_lines.add(ln)
                try:
                    obj = json.loads(ln)
                    obj["_source_file"] = fp.name
                    records.append(obj)
                except ValueError:
                    pass
        else:
            try:
                obj = json.loads(text)
                if isinstance(obj, dict):
                    obj["_source_file"] = fp.name
                    records.append(obj)
                elif isinstance(obj, list):
                    for item in obj:
                        if isinstance(item, dict):
                            item["_source_file"] = fp.name
                            records.append(item)
            except ValueError:
                pass

    print(f"\nTotal state/ledger records parsed: {len(records)}")

    # 3. Group actions/events by principle code (P01..P12)
    by_principle = defaultdict(list)
    unmapped = []

    for rec in records:
        p_code = (
            rec.get("principle_id")
            or rec.get("principle")
            or rec.get("principle_num")
            or rec.get("pid")
            or rec.get("code")
            or ""
        )
        p_str = str(p_code).strip()
        matched_key = None
        for code, name in PRINCIPLES_12:
            if p_str.upper().startswith(code) or name.lower() in p_str.lower():
                matched_key = code
                break

        # Also check nested principle lists inside cycle summaries
        nested = rec.get("principles") or rec.get("steps") or rec.get("actions")
        if isinstance(nested, list) and not matched_key:
            for step in nested:
                if not isinstance(step, dict):
                    continue
                sc = str(step.get("id") or step.get("principle") or step.get("code") or "")
                for code, name in PRINCIPLES_12:
                    if sc.upper().startswith(code) or name.lower() in sc.lower():
                        by_principle[code].append({
                            "ts": rec.get("ts_utc") or rec.get("timestamp") or step.get("ts_utc"),
                            "cycle": rec.get("cycle") or step.get("cycle"),
                            "action": step.get("action") or step.get("task") or step.get("cmd") or step.get("detail") or step.get("status") or json.dumps(step),
                            "agape": step.get("agape_index") or rec.get("agape_index"),
                            "source": rec.get("_source_file"),
                        })
            continue

        if matched_key:
            by_principle[matched_key].append({
                "ts": rec.get("ts_utc") or rec.get("timestamp"),
                "cycle": rec.get("cycle"),
                "action": rec.get("action") or rec.get("task") or rec.get("cmd") or rec.get("detail") or rec.get("message") or rec.get("status") or "cycle_tick",
                "agape": rec.get("agape_index") or rec.get("agape"),
                "source": rec.get("_source_file"),
            })
        else:
            unmapped.append(rec)

    print("\n=== 12 PERMACULTURE PRINCIPLES — ACTIONS SINCE INCEPTION ===")
    for code, name in PRINCIPLES_12:
        entries = by_principle.get(code, [])
        print(f"\n[{code}] {name} — {len(entries)} recorded event(s)")
        if not entries:
            print("  (No individual step log found in JSON/JSONL; check systemd journal if logged to stdout)")
        for idx, e in enumerate(entries, 1):
            print(
                f"  {idx}. ts={e['ts']} | cycle={e['cycle']} | agape={e['agape']} | "
                f"action={e['action']} ({e['source']})"
            )

    if unmapped:
        print(f"\n=== CYCLE-LEVEL / SUMMARY RECORDS ({len(unmapped)}) ===")
        for idx, u in enumerate(unmapped[:25], 1):
            clean = {k: v for k, v in u.items() if k != "_source_file"}
            print(f"  {idx}. [{u.get('_source_file')}] {json.dumps(clean, ensure_ascii=False)}")
        if len(unmapped) > 25:
            print(f"  ... ({len(unmapped) - 25} more summary records)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
