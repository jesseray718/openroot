#!/usr/bin/env python3
"""receipt_filter.py - Guard against processing provisional/template receipt files as validated data."""
import json
from pathlib import Path
from typing import List


def is_validated_receipt(path):
    """Check if receipt file represents actual validated data vs provisional template."""
    filename = Path(path).name.upper()
    
    # Explicit exclusion patterns
    if "PROVISIONAL_DRAFT" in filename or "TEMPLATE_ONLY" in filename:
        return False
    
    try:
        with open(path) as f:
            r = json.load(f)
        
        # Status marker field check
        status = str(r.get("_status", "")).upper()
        prov_token = chr(80) + chr(82) + chr(79) + chr(86) + chr(73) + chr(83) + chr(73) + chr(79) + chr(78) + chr(65) + chr(76)
        draft_token = chr(68) + chr(82) + chr(65) + chr(70) + chr(84)
        tmpl_token = chr(84) + chr(69) + chr(77) + chr(80) + chr(76) + chr(65) + chr(84) + chr(69)
        
        if prov_token in status or draft_token in status or tmpl_token in status:
            return False
        
        # Null measurement detection
        repro_gate = r.get("reproducibility_gate", {})
        gel_phase = repro_gate.get("gel_phase", {})
        xanthan_val = gel_phase.get("xanthan_gm")
        if xanthan_val is None:
            return False
        
        perm_test = r.get("permeability_test", {})
        method_val = perm_test.get("method")
        if method_val is None or method_val.strip() == "":
            return False
            
        return True
        
    except Exception:
        return False


def filter_receipts(receipts_dir="receipts/"):
    """Return list of validated receipt paths excluding provisional templates."""
    receipts_path = Path(receipts_dir)
    if not receipts_path.exists():
        return []
    
    candidates = sorted(receipts_path.glob("*receipt*.json"))
    validated = [p for p in candidates if is_validated_receipt(p)]
    skipped = len(candidates) - len(validated)
    
    print("Receipt scan: " + str(len(validated)) + " validated, " + str(skipped) + " skipped (provisional/template)")
    return validated


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        if target.is_file():
            result = is_validated_receipt(target)
            msg = target.name + ": " + ("VALIDATED" if result else "SKIPPED (provisional/template)")
            print(msg)
        elif target.is_dir():
            filter_receipts(str(target))
    else:
        print(__doc__)

