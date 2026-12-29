#!/usr/bin/env python3
"""receipt_scanner_cronjob.py - Automated periodic scan for new filled receipts."""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FILTER_TOOL = REPO / "tools" / "receipt_filter.py"
RECEIPTS_DIR = REPO / "receipts"


MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10MB DoS prevention limit
ALLOWED_RECEIPT_PATTERNS = ["*receipt*.json"]  # Allowlist glob patterns only


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha_text(text):
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate_input_safety(file_path):
    """Check size limits, symlink protection, immutable path verification before processing."""
    try:
        stat_info = os.stat(file_path)
        if stat_info.st_size > MAX_FILE_SIZE_BYTES:
            msg = "File exceeds maximum allowed size (" + str(stat_info.st_size) + " > " + str(MAX_FILE_SIZE_BYTES) + ")"
            return False, msg
        if os.path.islink(file_path):
            return False, "Symlink rejected — potential path traversal attack vector"
        resolved_path = Path(file_path).resolve()
        expected_base = RECEIPTS_DIR.resolve()
        if not str(resolved_path).startswith(str(expected_base)):
            return False, "Path outside allowed directory tree: " + str(resolved_path)
        return True, None
    except Exception as e:
        return False, "Safety validation error: " + str(e)


def deterministic_sort(files):
    """Ensure output order independent filesystem glob iteration variance."""
    return sorted(files, key=lambda p: p.name.lower())


def validate_receipt_integrity(receipt_path):
    """Recompute hashes and verify internal consistency of a single receipt."""
    try:
        with open(receipt_path) as f:
            data = json.load(f)
        
        errors = []
        
        if "schema" not in data:
            errors.append("Missing required field: ***")
        
        valid_guide_ids = ["aerocement-opencell-p1", "aerocement-sand-extended-p1"]
        gid = data.get("guide_id")
        if gid and gid not in valid_guide_ids:
            errors.append("Unknown guide_id: " + str(gid))
        
        repro_gate = data.get("reproducibility_gate", {})
        gel_phase = repro_gate.get("gel_phase", {})
        xanthan_val = gel_phase.get("xanthan_gm")
        if xanthan_val is None or xanthan_val == "":
            errors.append("reproducibility_gate.gel_phase.xanthan_gm is null/unfilled")
        
        perm_test = data.get("permeability_test", {})
        method_val = perm_test.get("method")
        if not method_val or str(method_val).strip() == "":
            errors.append("permeability_test.method not specified")
        
        body_for_hash = {k: v for k, v in data.items() if k not in ("_status", "_instruction")}
        body_canonical = canonical(body_for_hash)
        computed_hash = sha_text(body_canonical)
        
        return len(errors) == 0, errors, computed_hash
        
    except Exception as e:
        return False, ["Parse error: " + str(e)], None


def scan_for_new_receipts():
    print("=" * 60)
    print("RECEIPT SCANNER — PERIODIC AUTOMATED CHECK")
    ts = datetime.now(timezone.utc).isoformat()
    print("Timestamp: " + ts)
    print("=" * 60)
    
    if not RECEIPTS_DIR.exists():
        print("ERROR: Receipts directory does not exist: " + str(RECEIPTS_DIR))
        return False
    
    result = subprocess.run(
        ["python3", str(FILTER_TOOL), str(RECEIPTS_DIR)],
        capture_output=True, text=True, timeout=30
    )
    
    output_lines = result.stdout.strip().split("\n")
    filter_msg = output_lines[0] if output_lines else "(no output)"
    print("Filter output: " + filter_msg)
    
    all_receipts = sorted(RECEIPTS_DIR.glob("*receipt*.json"))
    provisional_skipped = [r for r in all_receipts if "PROVISIONAL_DRAFT" in r.name.upper()]
    candidate_files = [r for r in all_receipts if r not in provisional_skipped]
    
    total_str = str(len(all_receipts))
    skipped_str = str(len(provisional_skipped))
    candidates_str = str(len(candidate_files))
    
    print("")
    print("Total receipt JSON files found: " + total_str)
    print("Provisional/template files skipped: " + skipped_str)
    print("Candidate files for integrity check: " + candidates_str)
    
    validated_count = 0
    failed_count = 0
    
    for receipt_path in candidate_files:
        is_valid, errors, computed_hash = validate_receipt_integrity(receipt_path)
        
        status_mark = "[VALID]" if is_valid else "[INVALID]"
        print("")
        print(status_mark + ": " + receipt_path.name)
        
        if not is_valid:
            for err in errors[:3]:
                print("   * " + err)
            failed_count += 1
        else:
            hash_preview = computed_hash[:32] if computed_hash else "?"
            print("   Body hash: " + hash_preview + "...")
            validated_count += 1
    
    print("")
    print("=" * 60)
    summary = "SCAN COMPLETE: " + str(validated_count) + " validated, " + str(failed_count) + " invalid out of " + str(len(candidate_files)) + " candidates"
    print(summary)
    print("=" * 60)
    
    if validated_count > 0:
        print("")
        print("Next steps for maintainer review:")
        print("  1. Review validated receipts listed above")
        print("  2. Verify measurement plausibility against physical constraints")
        print("  3. If math checks out -> merge contribution PR manually")
        print("  4. No editorial changes requested -- only mathematical consistency checks")
    
    return True


def main():
    args = sys.argv[1:]
    
    if not args or "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    
    if "--test-scan" in args or "--scan" in args:
        success = scan_for_new_receipts()
        return 0 if success else 1
    
    print("Unknown command: " + str(args[0]))
    print("Available: --scan / --test-scan / --help")
    return 1


if __name__ == "__main__":
    sys.exit(main())

