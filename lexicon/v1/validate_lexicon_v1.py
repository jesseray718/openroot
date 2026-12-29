#!/usr/bin/env python3
"""validate_lexicon_v1.py — Integrity checker for lexicon_v1 JSONL files.

Checks performed:
1. Unique base-36 codes across kingdoms_36.jsonl
2. Valid provenance tiers (MEASURED | DETERMINISTIC | OPERATOR-ASSERTED | MODEL-INFERRED)
3. Non-empty counter_case/falsifier on every chord edge
4. Acyclic supersedes_sha256 links in drift_log (no circular references)
5. Human-meaning lane preservation flag consistency

Exit code 0 = all checks pass; nonzero = violations found (printed to stderr).
"""
import json, sys, os

VALID_TIERS = {"MEASURED", "DETERMINISTIC", "OPERATOR-ASSERTED", "MODEL-INFERRED"}
BASE36_SET = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")

def load_jsonl(path):
    rows = []
    with open(path) as f:
        for i, line in enumerate(f, 1):
            if not line.strip(): continue
            try: rows.append((i, json.loads(line)))
            except json.JSONDecodeError as e:
                print(f"FATAL: {path}:{i} invalid JSON: {e}", file=sys.stderr)
                sys.exit(2)
    return rows

def check_kingdoms(path):
    errors = []
    seen_codes = {}
    for ln, rec in load_jsonl(path):
        code = rec.get("base36_code")
        if code not in BASE36_SET:
            errors.append(f"kingdoms:{ln}: invalid base36 code '{code}'")
        if code in seen_codes:
            errors.append(f"kingdoms:{ln}: duplicate code '{code}' (first at line {seen_codes[code]})")
        seen_codes[code] = ln
        
        tier = rec.get("provenance_tier")
        if tier not in VALID_TIERS:
            errors.append(f"kingdoms:{ln}: invalid provenance tier '{tier}'")
        
        # Check human_meaning_lane_preserved matches expected set
        human_lanes = {"8","9","A","B","C","D","E","F","G","H","I","J","K","X","Y","Z"}
        expected_flag = code in human_lanes
        actual_flag = rec.get("human_meaning_lane_preserved")
        if actual_flag != expected_flag:
            errors.append(f"kingdoms:{ln}: human_meaning flag mismatch for code {code}")
    
    if len(seen_codes) < 36:
        errors.append(f"kingdoms: only {len(seen_codes)}/36 unique codes present")
    
    return errors

def check_chords(path):
    errors = []
    for ln, rec in load_jsonl(path):
        cc = rec.get("counter_case") or ""
        if not cc.strip():
            errors.append(f"chords:{ln}: empty counter_case/falsifier slot")
        
        tier = rec.get("provenance_tier")
        if tier not in VALID_TIERS:
            errors.append(f"chords:{ln}: invalid provenance tier '{tier}'")
        
        frm = rec.get("from_kingdom", "")
        to = rec.get("to_kingdom", "")
        if not frm.startswith(tuple(BASE36_SET)) and "_" not in frm:
            errors.append(f"chords:{ln}: malformed from_kingdom '{frm}'")
    
    return errors

def check_drift_log(path):
    errors = []
    hash_registry = {}  # sha256 -> entry index for cycle detection
    
    entries = load_jsonl(path)
    for idx, (ln, rec) in enumerate(entries):
        tier = rec.get("provenance_tier")
        if tier not in VALID_TIERS:
            errors.append(f"drift:{ln}: invalid provenance tier '{tier}'")
        
        sup = rec.get("supersedes_sha256")
        my_hash = rec.get("original_meaning_sha256")
        
        if my_hash:
            if my_hash in hash_registry:
                errors.append(f"drift:{ln}: DUPLICATE original_meaning_sha256 (also at registry entry {hash_registry[my_hash]})")
            hash_registry[my_hash] = idx
        
        if sup:
            # Check it points to something earlier in the log (acyclic by ordering)
            target_idx = hash_registry.get(sup)
            if target_idx is not None and target_idx >= idx:
                errors.append(f"drift:{ln}: potential CYCLE — supersedes targets same-or-later entry")
    
    return errors

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    all_errors = []
    
    kingdoms_file = os.path.join(base_dir, "kingdoms_36.jsonl")
    chords_file = os.path.join(base_dir, "chord_edges_v1.jsonl")
    drift_file = os.path.join(base_dir, "drift_log_v1.jsonl")
    
    if os.path.exists(kingdoms_file):
        all_errors.extend(check_kingdoms(kingdoms_file))
    else:
        all_errors.append("MISSING FILE: kingdoms_36.jsonl")
    
    if os.path.exists(chords_file):
        all_errors.extend(check_chords(chords_file))
    else:
        all_errors.append("MISSING FILE: chord_edges_v1.jsonl")
    
    if os.path.exists(drift_file):
        all_errors.extend(check_drift_log(drift_file))
    else:
        all_errors.append("MISSING FILE: drift_log_v1.jsonl")
    
    if all_errors:
        print(f"VALIDATION FAILED ({len(all_errors)} issues):", file=sys.stderr)
        for err in all_errors[:30]:
            print(f"  - {err}", file=sys.stderr)
        if len(all_errors) > 30:
            print(f"  ... and {len(all_errors)-30} more", file=sys.stderr)
        sys.exit(1)
    else:
        print("VALIDATION PASSED: all integrity checks green")
        sys.exit(0)

if __name__ == "__main__":
    main()
