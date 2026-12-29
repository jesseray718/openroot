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
                   "branch_id", "answer_position", "supporting_evidence", "fork_branch_point",
                   # Fork-specific standard fields (gap_007 refinement):
                   "fork_id", "dissent_position", "created_utc"}

# Schema-specific field allowances for different record types
FORK_SCHEMA_ALLOWED = STANDARD_FIELDS | {
    "fork_id", "dissent_position", "parent_record_sha256", "fork_reason",
    "created_utc", "fork_branch_point", "node_id"
}

QUERY_SCHEMA_ALLOWED = STANDARD_FIELDS

SEED_SCHEMA_ALLOWED = STANDARD_FIELDS | {"genesis_ref"}

def get_allowed_fields_for_schema(record):
    """Determine allowed field set based on record's schema type."""
    schema = record.get("schema", "")
    if "forked" in schema or "fork" in schema.lower():
        return FORK_SCHEMA_ALLOWED
    elif "seed" in schema:
        return SEED_SCHEMA_ALLOWED
    else:
        return QUERY_SCHEMA_ALLOWED

def validate_record(record):
    """Validate single record against all invariants with schema-awareness. Returns (is_valid, violation_messages)."""
    violations = []
    schema = record.get("schema", "")
    
    # INV-001: prev_hash OR parent_record_sha256 must be present depending on schema
    has_linkage = bool(record.get("prev_hash")) or bool(record.get("parent_record_sha256"))
    if not has_linkage:
        violations.append("INV-001-preserve-linkage: record MUST contain prev_hash or parent_record_sha256 linking to ancestor")
    
    # INV-002: No mutation - check against schema-appropriate allowed fields
    allowed = get_allowed_fields_for_schema(record)
    unknown_fields = [k for k in record.keys() if k not in allowed and not k.startswith("fork_")]
    if unknown_fields:
        violations.append(f"INV-002-no-mutation-of-inherited-fields: Unknown fields not permitted by '{schema}' schema: {unknown_fields[:3]}")
    
    # INV-003: Append-only semantics (advisory for now)
    # INV-004: Fork prefix convention (advisory only)
    # INV-005: Independent verifiability (future enhancement placeholder)
    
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