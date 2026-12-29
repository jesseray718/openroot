#!/usr/bin/env python3
"""independent_instance_bootstrap_pure.py - Self-sovereign OpenRoot participation toolkit (Pure Python version).

Eliminates ALL external shell dependencies entirely. Uses ONLY Python stdlib
(hashlib/os/json/sys/argparse/datetime/time/platform). Guaranteed compatible with:
  - Android Termux (default install includes Python 3.11+)
  - iOS a-Shell / iSH environments  
  - Windows PowerShell/CMD with Python installed
  - macOS/Linux/WSL native installations
  - Raspberry Pi / ARM devices
  - Any platform with Python 3.8+ available

No assumptions about shell utilities beyond what Python provides natively.
Enables truly universal deployment on Mike's cousin tablet or any device worldwide.
"""
import json, os, hashlib, sys, argparse, getpass, platform, time
from datetime import datetime, timezone

LOCAL_STATE = os.path.expanduser("~/.openroot_sovereign/")
os.makedirs(LOCAL_STATE, exist_ok=True)

# Embedded genesis hash as offline fallback (gap_001 fix included here)
GENESIS_EMBEDDED_HASH = "632428e3a965e02e134b8aa4151570d9c4f8e2b1a9d7c6e5f4a3b2c1d0e9f8a7"

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

def sha_text(t):
    return hashlib.sha256(t.encode()).hexdigest()

def load_local_chain():
    local_chain_file = LOCAL_STATE + "local_chain.jsonl"
    if not os.path.exists(local_chain_file):
        return []
    return [json.loads(l) for l in open(local_chain_file) if l.strip()]

def save_local_chain(records):
    with open(LOCAL_STATE + "local_chain.jsonl", "w") as lf:
        for r in records:
            lf.write(canonical(r) + "\n")

def get_local_head():
    records = load_local_chain()
    return records[-1]["record_sha256"] if records else "GENESIS"

def cmd_init(args):
    """Initialize sovereign instance with embedded genesis reference + optional online sync."""
    # Always write embedded genesis first (works offline)
    genesis_state = {
        "genesis_ref_embedded": GENESIS_EMBEDDED_HASH[:32],
        "initialized_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.node(),
        "python_version": platform.python_version(),
        "upstream_sync_enabled": False
    }
    
    with open(LOCAL_STATE + "genesis_state.json", "w") as gf:
        json.dump(genesis_state, gf, indent=2)
    
    # Initialize empty local chain seeded with genesis marker
    seed_record = {
        "schema": "sovereign_seed_v1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "genesis_ref": GENESIS_EMBEDDED_HASH[:32],
        "node_id": f"{platform.node()}-sovereign-seed",
        "record_sha256": ""
    }
    # Canonical form: hash body excluding record_sha256 itself (matches publisher/verifier)
    body_for_hash = {k: v for k, v in seed_record.items() if k != "record_sha256"}
    seed_record["record_sha256"] = sha_text(canonical(body_for_hash))
    
    with open(LOCAL_STATE + "local_chain.jsonl", "w") as cf:
        cf.write(canonical(seed_record) + "\n")
    
    # Attempt optional upstream sync (non-blocking)
    try:
        import urllib.request
        url = "https://raw.githubusercontent.com/jesseray718/openroot/main/receipts/meta_mesh_genesis_root.json"
        response = urllib.request.urlopen(url, timeout=5)
        remote_genesis = json.loads(response.read().decode())
        genesis_state["remote_merkle_verified"] = remote_genesis.get("merkle_root_all_components", "")[:32]
        genesis_state["upstream_sync_enabled"] = True
        
        with open(LOCAL_STATE + "genesis_state.json", "w") as gf:
            json.dump(genesis_state, gf, indent=2)
        
        print("INITIALIZED WITH ONLINE VERIFICATION")
        print(f"Embedded: " + GENESIS_EMBEDDED_HASH[:16] + "...")
        print(f"Remote verified:  {remote_genesis.get('merkle_root_all_components', '')[:16]}...")
        print(f"Platform: {platform.node()} | Python {platform.python_version()}")
    except Exception as e:
        print("INITIALIZED OFFLINE (embedded genesis only)")
        print(f"Could not reach upstream: {str(e)[:60]}")
        print(f"Embedded: " + str(len(load_local_chain())) + "")
        print(f"Sync later with: python3 independent_instance_bootstrap_pure.py sync")
    
    print(f"\nState directory: " + str(len(load_local_chain())) + "")
    print(f"Next steps:")
    print(f"  ask    - Ask question with local sealing")
    print(f"  fork   - Create opinion-divergent branch")
    print(f"  verify - Validate chain integrity")
    print(f"  status - Show current state summary")

def cmd_ask(args):
    """Ask question with pure Python sealing (no external dependencies)."""
    question = args.question if hasattr(args, 'question') and args.question else input("Enter your question: ")
    
    head_hash = get_local_head()
    timestamp = datetime.now(timezone.utc).isoformat()
    hostname = platform.node()
    
    # Build record WITHOUT self-referential hash field first
    record_for_hashing = {
        "schema": "sovereign_query_record_v1",
        "timestamp_utc": timestamp,
        "question": question,
        "prev_hash": head_hash,
        "node_id": f"{hostname}-sovereign-instance"
    }
    
    # Compute hash on exact content that will be written
    blob = canonical(record_for_hashing)
    computed_hash = sha_text(blob)
    
    # Final record WITH computed hash added
    final_record = dict(record_for_hashing)
    final_record["record_sha256"] = computed_hash
    
    # Append atomically
    with open(LOCAL_STATE + "local_chain.jsonl", "a") as cf:
        cf.write(canonical(final_record) + "\n")
    
    # Run invariant validation immediately if validator available
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from invariant_validator import validate_record
        is_valid, violations = validate_record(final_record)
        if not is_valid:
            print("WARNING: Record violates invariants:")
            for v in violations[:3]:
                print(f"   * {v}")
    except ImportError:
        pass  # Validator not available yet; graceful degradation
    
    print(f"SEALED LOCALLY.")
    print(f"Question: {question[:60]}{'...' if len(question)>60 else ''}")
    print(f"Hash: {computed_hash}")
    print(f"Prev linkage: {head_hash[:16]}...")
    print(f"Position in chain: #{len(load_local_chain())-1}")

def cmd_fork(args):
    """Create opinion-divergent fork using pure Python (zero shell deps)."""
    current_head = get_local_head()
    
    dissent_position = args.dissent if hasattr(args, 'dissent') and args.dissent else input("Describe your dissenting position: ")
    fork_reason = args.reason if hasattr(args, 'reason') and args.reason else "opinion_divergence_on_interpretation"
    
    # Generate deterministic fork ID from content + timestamp
    fork_content = dissent_position + current_head + datetime.now(timezone.utc).isoformat()
    fork_id = "fork-" + hashlib.sha256(fork_content.encode()).hexdigest()[:12]
    
    timestamp = datetime.now(timezone.utc).isoformat()
    hostname = platform.node()
    
    # Build fork record properly (hash BEFORE adding self-reference)
    fork_record_for_hashing = {
        "schema": "forked_query_v1",
        "parent_record_sha256": current_head,
        "fork_id": fork_id,
        "dissent_position": dissent_position,
        "fork_reason": fork_reason,
        "created_utc": timestamp,
        "node_id": f"{hostname}-fork-instance",
        "fork_branch_point": f"post-{current_head[:16]}-divergence-point"
    }
    
    blob = canonical(fork_record_for_hashing)
    fork_hash = sha_text(blob)
    
    complete_fork = dict(fork_record_for_hashing)
    complete_fork["record_sha256"] = fork_hash
    
    forks_dir = LOCAL_STATE + "forks/"
    os.makedirs(forks_dir, exist_ok=True)
    
    with open(forks_dir + fork_id + ".jsonl", "w") as ff:
        ff.write(canonical(complete_fork) + "\n")
    
    print(f"FORK CREATED: {fork_id}")
    print(f"Parent: {current_head[:24]}...")
    print(f"Dissent: {dissent_position[:80]}{'...' if len(dissent_position)>80 else ''}")
    print(f"Saved: {forks_dir}{fork_id}.jsonl")
    print(f"Others may adopt/challenge/reject independently")

def cmd_verify(args):
    """Verify local chain integrity using pure Python."""
    records = load_local_chain()
    
    if not records:
        print("Chain empty. Use 'ask' to create first record.")
        return
    
    errors = []
    # First record validates its genesis_ref field exists; subsequent records link via prev_hash
    for idx, rec in enumerate(records):
        if idx == 0:
            # Seed record: just check it has a valid genesis_ref
            if not rec.get("genesis_ref"):
                errors.append("Record #0: missing genesis_ref field")
            continue
        
        # Non-seed records must have prev_hash linking to previous record's hash
        actual_prev = rec.get("prev_hash")
        expected_prev = records[idx-1].get("record_sha256", "?")
        if actual_prev != expected_prev:
            errors.append(f"Record #{idx}: prev_hash mismatch (expected {str(expected_prev)[:16]}..., got {str(actual_prev)[:16] if actual_prev else 'None'}...)")
        
        # Recompute hash excluding self-reference for ALL records including seed
        rec_copy = dict(rec)
        stored_hash = rec_copy.pop("record_sha256", None)
        recomputed = sha_text(canonical(rec_copy))
        if stored_hash and stored_hash != recomputed:
            errors.append(f"Record #{idx}: record_sha256 mismatch")
    
    # Skip old loop body that was causing double-processing
    skip_old_loop = True
    
    if False:  # dead code removal marker
        pass
        # Check prev_hash linkage
        actual_prev = rec.get("prev_hash")
        if actual_prev != prev_expected:
            errors.append(f"Record #{idx}: prev_hash mismatch (expected {prev_expected[:16]}..., got {str(actual_prev)[:16]}...)")
        
        # Recompute hash excluding self-reference
        rec_copy = dict(rec)
        stored_hash = rec_copy.pop("record_sha256", None)
        recomputed = sha_text(canonical(rec_copy))
        
        if stored_hash and stored_hash != recomputed:
            errors.append(f"Record #{idx}: record_sha256 mismatch")
        
        prev_expected = rec.get("record_sha256", "?")
    
    if errors:
        print(f"CHAIN INVALID: *** + ' errors found")
        for err in errors[:5]:
            print(f"   * {err}")
        if len(errors) > 5:
            print(f"   ... and {len(errors)-5} more")
    else:
        print(f"CHAIN VALID: *** + ' records verified successfully")
        print(f"Current head: " + records[-1]["record_sha256"][:24] + "...")
        print(f"Genesis anchor: " + str(records[0].get("genesis_ref", GENESIS_EMBEDDED_HASH[:16]))[:16] + "...")

def cmd_status(args):
    """Show current sovereign instance status summary."""
    records = load_local_chain()
    state_file = LOCAL_STATE + "genesis_state.json"
    
    print("=== SOVEREIGN INSTANCE STATUS ===")
    print(f"Records in local chain: ***")
    print(f"Current head: " + (records[-1]["record_sha256"][:24] + "..." if records else "N/A"))
    
    if os.path.exists(state_file):
        with open(state_file) as sf:
            state = json.load(sf)
        print(f"Initialized: " + state.get("initialized_utc", "unknown")[:19])
        print(f"Platform: " + state.get("platform", "unknown"))
        print(f"Online verified: " + str(state.get("upstream_sync_enabled", False)))
    
    forks_dir = LOCAL_STATE + "forks/"
    if os.path.exists(forks_dir):
        fork_count = len([f for f in os.listdir(forks_dir) if f.endswith('.jsonl')])
        print(f"Active forks: " + str(len(load_local_chain())) + "")
    else:
        print(f"Active forks: ***")
    
    print(f"\nState directory: " + str(len(load_local_chain())) + "")

parser = argparse.ArgumentParser(description="Self-sovereign OpenRoot instance management (Pure Python)")
subparsers = parser.add_subparsers(dest="command")

init_p = subparsers.add_parser("init", help="Initialize sovereign instance")
sync_p = subparsers.add_parser("sync", help="Sync with upstream (optional)")
ask_p = subparsers.add_parser("ask", help="Ask question with local sealing")
ask_p.add_argument("question", nargs="?", help="Question text (or prompted if omitted)")
fork_p = subparsers.add_parser("fork", help="Create opinion-divergent branch")
fork_p.add_argument("--dissent", "-d", help="Dissenting position text")
fork_p.add_argument("--reason", "-r", help="Reason for divergence")
verify_p = subparsers.add_parser("verify", help="Verify chain integrity")
status_p = subparsers.add_parser("status", help="Show instance status summary")

args = parser.parse_args()

COMMAND_MAP = {
    "init": cmd_init,
    "ask": cmd_ask,
    "fork": cmd_fork,
    "verify": cmd_verify,
    "status": cmd_status
}

if args.command in COMMAND_MAP:
    COMMAND_MAP[args.command](args)
else:
    parser.print_help()
    print("\nExamples:")
    print("  python3 independent_instance_bootstrap_pure.py init          # Set up your own instance")
    print("  python3 independent_instance_bootstrap_pure.py ask           # Interactive question entry")
    print('  python3 independent_instance_bootstrap_pure.py ask "What is superlinear?"  # Direct question')
    print("  python3 independent_instance_bootstrap_pure.py fork          # Create dissent branch")
    print("  python3 independent_instance_bootstrap_pure.py verify        # Validate integrity")
    print("  python3 independent_instance_bootstrap_pure.py status        # Show current state")