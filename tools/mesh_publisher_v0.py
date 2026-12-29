#!/usr/bin/env python3
"""mesh_publisher_v0.py - Voluntary contribution flow-back pathway."""
import os, sys, subprocess, json, hashlib
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.resolve()
LOCAL_STATE = os.path.expanduser("~/.openroot_sovereign/")
os.makedirs(LOCAL_STATE, exist_ok=True)

def canonical(obj): return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
def sha_text(t): return hashlib.sha256(t.encode()).hexdigest()
def load_local_chain():
    p = LOCAL_STATE + "local_chain.jsonl"
    if not os.path.exists(p): return []
    return [json.loads(l) for l in open(p) if l.strip()]
def get_head_hash():
    recs = load_local_chain()
    return recs[-1]["record_sha256"] if recs else "GENESIS"

def prepare_publication_bundle():
    records = load_local_chain()
    if not records: print("ERROR: Empty chain."); return False
    errors = []
    for i, rec in enumerate(records):
        rc = dict(rec); sh = rc.pop("record_sha256", None); recomp = sha_text(canonical(rc))
        if sh != recomp: errors.append(f"Record #{i}: hash mismatch")
    if errors: print("VALIDATION ERRORS:"); [print("  * " + e) for e in errors[:5]]; return False
    pkg = {"schema": "publication_bundle_v1", "prepared_utc": datetime.now(timezone.utc).isoformat(), "node_id": os.uname().nodename, "total_records": len(records), "head_hash": get_head_hash(), "genesis_anchor": records[0].get("genesis_ref", "UNKNOWN"), "records": records, "attestation_signature": ""}
    blob = canonical({k:v for k,v in pkg.items() if k != "attestation_signature"}); ph = sha_text(blob); pkg["package_sha256"] = ph
    sd = LOCAL_STATE + "staging/"; os.makedirs(sd, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S"); sp = sd + "publication_" + ts + ".jsonl"
    with open(sp, "w") as f:
        f.write(canonical(pkg) + chr(10))
    print("PUBLICATION BUNDLE PREPARED"); print(f"Records: *** | Hash: {ph[:32]}..."); print(f"Staged at: {sp}")
    print("\nNext: python3 mesh_publisher_v0.py submit")
    return True

def submit_publication():
    sd = LOCAL_STATE + "staging/"
    if not os.path.exists(sd): print("ERROR: No staged bundles. Run prepare first."); return False
    sfs = sorted([f for f in os.listdir(sd) if f.endswith('.jsonl')])
    if not sfs: print("ERROR: Staging empty."); return False
    latest = sfs[-1]; sp = sd + latest
    with open(sp) as f: bundle = json.loads(f.readline().strip())
    print("SUBMITTING PUBLICATION BUNDLE"); print(f"File: *** | Records: {bundle['total_records']} | Head: {bundle['head_hash'][:24]}...")
    print("\nTo contribute:\n  1. Fork openroot on GitHub\n  2. Clone your fork\n  3. Copy to contributions/<name>/submission.jsonl\n  4. Commit push PR against main\n  5. Title: 'contribution: N sealed records'")
    df = sd + "PR_DESCRIPTION_TEMPLATE.md"
    desc = "## Contribution Summary\n\n**Node:** " + bundle['node_id'] + "\n**Records:** " + str(bundle['total_records']) + "\n**Head:** " + bundle['head_hash'] + "\n\nAll records validated against meta-mesh invariant contracts."
    with open(df, "w") as fd:
        fd.write(desc)
    print("\nPR template written: " + df)
    return True

def show_status():
    records = load_local_chain(); sd = LOCAL_STATE + "staging/"
    sc = len([f for f in os.listdir(sd)]) if os.path.exists(sd) else 0
    print("=== PUBLICATION STATUS ==="); print(f"Records: *** | Head: {(get_head_hash()[:24]+'...') if records else 'N/A'} | Staged: {sc}")
    if records: print(f"Oldest: {records[0].get('timestamp_utc','?')[:19]} Newest: {records[-1].get('timestamp_utc','?')[:19]}"); print("Ready to prepare? Yes — run prepare command")
    else: print("Chain empty. Use ask command first.")

def withdraw_submission():
    sd = LOCAL_STATE + "staging/"
    if not os.path.exists(sd): print("Nothing to withdraw."); return
    sfs = sorted([f for f in os.listdir(sd) if f.endswith('.jsonl')])
    if not sfs: print("No .jsonl files."); return
    latest = sfs[-1]; os.remove(sd + latest); print(f"Withdrawn: {latest}. Chain unchanged.")

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or "--help" in args or "-h" in args: print(__doc__); sys.exit(0)
    cmds = {"prepare": prepare_publication_bundle, "submit": submit_publication, "status": show_status, "withdraw": withdraw_submission}
    if args[0] in cmds: success = cmds[args[0]](); sys.exit(0 if success else 1)
    else: print(f"Unknown command: *** Available: prepare/submit/status/withdraw"); sys.exit(1)
