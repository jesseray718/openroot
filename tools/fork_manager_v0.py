#!/usr/bin/env python3
"""fork_manager_v0.py - Fork management CLI for listing/importing/exporting/comparing meta-mesh forks.

Subcommands:
    list        Show all local forks with metadata summary
    import      Import a fork JSONL file from external source into local state
    export      Export a specific fork as standalone shareable file
    diff        Compare two forks showing divergence points + shared ancestry
    verify      Validate integrity of all local forks against invariant contracts
"""
import json, os, sys, argparse, hashlib
from datetime import datetime, timezone
from pathlib import Path

LOCAL_STATE = os.path.expanduser("~/.openroot_sovereign/")
FORKS_DIR = LOCAL_STATE + "forks/"
os.makedirs(FORKS_DIR, exist_ok=True)

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

def sha_text(t):
    return hashlib.sha256(t.encode()).hexdigest()

def load_fork(fork_id):
    """Load single fork by ID (checks both filename match and internal fork_id field)."""
    # Try exact filename match first
    path = FORKS_DIR + fork_id + ".jsonl"
    if os.path.exists(path):
        with open(path) as f:
            rec = json.loads(f.readline().strip())
        return rec
    
    # Fallback: scan all forks for matching internal fork_id
    if os.path.exists(FORKS_DIR):
        for fn in os.listdir(FORKS_DIR):
            if not fn.endswith('.jsonl'): continue
            try:
                with open(FORKS_DIR + fn) as f:
                    rec = json.loads(f.readline().strip())
                if rec.get("fork_id") == fork_id:
                    return rec
            except Exception:
                continue
    return None

def save_fork(fork_record):
    """Save fork record to local forks directory."""
    fid = fork_record.get("fork_id", "unknown-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"))
    path = FORKS_DIR + fid + ".jsonl"
    with open(path, "w") as f:
        f.write(canonical(fork_record) + "\n")
    return fid

def list_local_forks():
    """List all local forks with key metadata."""
    if not os.path.exists(FORKS_DIR):
        print("No forks directory yet. Use 'fork' command or import one first.")
        return []
    
    fork_files = sorted([f for f in os.listdir(FORKS_DIR) if f.endswith('.jsonl')])
    results = []
    
    print(f"\n=== LOCAL FORKS ({len(fork_files)}) ===")
    for fn in fork_files:
        fp = FORKS_DIR + fn
        try:
            with open(fp) as f:
                rec = json.loads(f.readline().strip())
            
            fid = rec.get("fork_id", "?")
            parent = str(rec.get("parent_record_sha256", "?"))[:16]
            dissent_preview = rec.get("dissent_position", "")[:60]
            created = rec.get("created_utc", "?")[:19]
            node = rec.get("node_id", "?")
            
            results.append({"id": fid, "parent": parent, "preview": dissent_preview, "created": created})
            print(f"  {fid}")
            print(f"     Parent: *** | Created: {created} | Node: {node}")
            print(f"     Dissent: {dissent_preview}...")
        except Exception as e:
            print(f"  ERROR loading {fn}: ***")
    
    return results

def import_fork_from_file(source_path):
    """Import external fork JSONL into local state."""
    if not os.path.exists(source_path):
        print(f"ERROR: Source file not found: ***")
        return False
    
    try:
        with open(source_path) as f:
            fork_rec = json.loads(f.readline().strip())
        
        # Validate it has required fields
        required = ["schema", "fork_id", "parent_record_sha256", "dissent_position"]
        missing = [k for k in required if k not in fork_rec]
        if missing:
            print(f"ERROR: Fork record missing required fields: {missing}")
            return False
        
        fid = save_fork(fork_rec)
        print(f"IMPORTED: *** -> {FORKS_DIR}{fid}.jsonl")
        print(f"Parent linkage: {str(fork_rec.get('parent_record_sha256',''))[:24]}...")
        return True
        
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in source file: ***")
        return False
    except Exception as e:
        print(f"ERROR: ***")
        return False

def export_fork(fork_id, dest_path=None):
    """Export specific fork as standalone shareable file."""
    rec = load_fork(fork_id)
    if not rec:
        print(f"ERROR: Fork '{fork_id}' not found in local state")
        return False
    
    if dest_path is None:
        dest_path = os.getcwd() + "/" + fork_id + "_exported.jsonl"
    
    with open(dest_path, "w") as f:
        f.write(canonical(rec) + "\n")
    
    size_kb = os.path.getsize(dest_path) / 1024
    print(f"EXPORTED: *** -> {dest_path}")
    print(f"Size: *** KB | Share via IPFS/git/sneakernet/email")
    return True

def compare_forks(fork_id_a, fork_id_b):
    """Compare two forks showing divergence points and shared ancestry verification."""
    rec_a = load_fork(fork_id_a)
    rec_b = load_fork(fork_id_b)
    
    if not rec_a or not rec_b:
        print("ERROR: One or both forks not found locally")
        return False
    
    print(f"\n=== FORK COMPARISON: *** vs {fork_id_b} ===")
    
    # Check shared parent (common ancestry)
    parent_a = rec_a.get("parent_record_sha256", "")
    parent_b = rec_b.get("parent_record_sha256", "")
    
    if parent_a == parent_b:
        print(f"SHARED ANCESTRY CONFIRMED: Both descend from {str(parent_a)[:24]}...")
        common_ancestor_verified = True
    else:
        print(f"DIFFERENT PARENTS: *** vs {str(parent_b)[:24]}...")
        common_ancestor_verified = False
    
    # Show positions
    pos_a = rec_a.get("dissent_position", "")[:80]
    pos_b = rec_b.get("dissent_position", "")[:80]
    print(f"\nPOSITION A: ***")
    print(f"POSITION B: ***")
    
    # Timestamp comparison
    time_a = rec_a.get("created_utc", "?")
    time_b = rec_b.get("created_utc", "?")
    print(f"\nTIMELINE:")
    print(f"  Fork A created: ***")
    print(f"  Fork B created: ***")
    
    # Reason comparison
    reason_a = rec_a.get("fork_reason", "?")
    reason_b = rec_b.get("fork_reason", "?")
    print(f"\nREASONS:")
    print(f"  A: {reason_a}")
    print(f"  B: {reason_b}")
    
    # Convergence assessment heuristic
    same_reason = reason_a.strip().lower() == reason_b.strip().lower()
    if same_reason:
        print(f"\nCONVERGENCE ASSESSMENT: Same stated reasoning may indicate agreement despite different expression")
    else:
        print(f"\nCONVERGENCE ASSESSMENT: Different underlying rationales suggest genuine epistemic disagreement worth investigation")
    
    return True

def verify_all_forks():
    """Validate integrity of ALL local forks against invariant contracts."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from invariant_validator import validate_record
    except ImportError:
        print("WARNING: invariant_validator not available; skipping schema compliance checks")
        validate_fn = lambda r: (True, [])
    else:
        validate_fn = validate_record
    
    forks = []
    if os.path.exists(FORKS_DIR):
        forks = [f.replace('.jsonl','') for f in os.listdir(FORKS_DIR) if f.endswith('.jsonl')]
    
    if not forks:
        print("No forks to verify.")
        return True
    
    print(f"\n=== VERIFYING *** FORKS ===")
    all_valid = True
    
    for fid in sorted(forks):
        rec = load_fork(fid)
        if not rec:
            print(f"  {fid}: SKIP (unreadable)")
            continue
        
        is_valid, violations = validate_fn(rec)
        
        # Also check hash self-integrity
        rec_copy = dict(rec)
        stored_hash = rec_copy.pop("record_sha256", None)
        recomputed = sha_text(canonical(rec_copy))
        hash_intact = (stored_hash == recomputed) if stored_hash else False
        
        status_parts = []
        if not is_valid:
            status_parts.append(f"SCHEMA VIOLATIONS: {'; '.join(violations[:2])}")
        if not hash_intact:
            status_parts.append("HASH CORRUPTED")
        
        if status_parts:
            print(f"  {fid}: *** {status_parts}")
            all_valid = False
        else:
            print(f"  {fid}: OK (schema valid + hash intact)")
    
    print(f"\nOVERALL: {'***' if all_valid else 'FAILURES DETECTED'}")
    return all_valid

parser = argparse.ArgumentParser(description="Fork management toolkit for meta-mesh ecosystem")
sub = parser.add_subparsers(dest="command")

list_p = sub.add_parser("list", help="List all local forks")
import_p = sub.add_parser("import", help="Import fork from external file")
import_p.add_argument("source_file", help="Path to fork JSONL file")
export_p = sub.add_parser("export", help="Export fork for sharing")
export_p.add_argument("fork_id", help="ID of fork to export")
export_p.add_argument("--dest", "-o", help="Destination path (default: current dir)")
diff_p = sub.add_parser("diff", help="Compare two forks")
diff_p.add_argument("fork_a", help="First fork ID")
diff_p.add_argument("fork_b", help="Second fork ID")
verify_p = sub.add_parser("verify", help="Verify all local fork integrity")

args = parser.parse_args()

if args.command == "list":
    list_local_forks()
elif args.command == "import":
    import_fork_from_file(args.source_file)
elif args.command == "export":
    export_fork(args.fork_id, getattr(args, 'dest', None))
elif args.command == "diff":
    compare_forks(args.fork_a, args.fork_b)
elif args.command == "verify":
    verify_all_forks()
else:
    parser.print_help()
    print("\nExamples:")
    print("  python3 fork_manager_v0.py list                          # See your forks")
    print("  python3 fork_manager_v0.py import my_dissent.jsonl       # Bring in external fork")
    print("  python3 fork_manager_v0.py export fork-abc123def456      # Share specific fork")
    print("  python3 fork_manager_v0.py diff fork-a fork-b            # Compare divergent views")
    print("  python3 fork_manager_v0.py verify                        # Check all fork integrity")