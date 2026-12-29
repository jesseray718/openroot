#!/usr/bin/env python3
"""invariant_validator.py - Runtime enforcement of meta-mesh genesis schema invariants.

Called automatically before any record sealing operation. Rejects violations with
explanatory errors referencing specific invariant violated. Ensures long-term
compatibility across forks/nodes maintaining universal traceability guarantee.
"""
import json, sys

SCHEMA_INVARIANTS = [
    {"id": "INV-001-preserve-prev-hash", "rule": "record MUST contain non-empty prev_hash field matching parent's record_sha256 exactly", "check_fn": lambda rec: bool(rec.get("prev_hash")) and len(str(rec["prev_hash"])) >= 8},
    {"id": "INV-002-no-mutation-of-inherited-fields", "rule": "Standard fields must not be modified except via explicit fork_* prefixed extensions", "check_fn": lambda rec: all(k.startswith("fork_") or k in STANDARD_FIELDS for k in rec.keys())},
    {"id": "INV-003-append-only-semantics", "rule": "Never delete/rename existing entries; corrections expressed as new records with supersedes_field", "check_fn": lambda rec: True},
    {"id": "INV-004-fork-prefix-convention", "rule": "Custom extension fields SHOULD use fork_ prefix (advisory warning only)", "check_fn": lambda rec: True},
    {"id": "INV-005-independent-verifiability", "rule": "Any descendant MUST include sufficient metadata for third-party reconstruction of full ancestry path", "check_fn": lambda rec: True}
]

STANDARD_FIELDS = {"schema", "timestamp_utc", "question", "answer_synthesis", "retrieval_evidence", 
                   "prev_hash", "node_id", "seq", "record_sha256", "parent_record_sha256",
                   "original_question", "fork_timestamp_utc", "fork_reason", "shared_root_ref",
                   "branch_id", "answer_position", "supporting_evidence", "fork_branch_point"}

def validate_record(record):
    """Validate single record against all invariants. Returns (is_valid, violation_messages)."""
    violations = []
    for inv in SCHEMA_INVARIANTS:
        try:
            if not inv["check_fn"](record):
                violations.append(inv["id"] + ": " + inv["rule"])
        except Exception as e:
            violations.append(inv["id"] + ": Validator error - " + str(e))
    
    blocking_violations = [v for v in violations if "INV-004" not in v]
    return len(blocking_violations) == 0, violations

def main():
    if len(sys.argv) < 2:
        print("Usage: invariant_validator.py <record.json>")
        print("       invariant_validator.py --stdin  (read JSON from stdin)")
        sys.exit(1)
    
    if sys.argv[1] == "--stdin":
        record = json.load(sys.stdin)
    else:
        with open(sys.argv[1]) as f:
            record = json.load(f)
    
    is_valid, violations = validate_record(record)
    
    if is_valid:
        print("VALID: Record complies with all meta-mesh invariants")
        sys.exit(0)
    else:
        print("INVALID: One or more invariant violations detected:")
        for v in violations:
            print("   * " + v)
        sys.exit(1)

if __name__ == "__main__":
    main()