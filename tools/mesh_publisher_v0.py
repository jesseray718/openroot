#!/usr/bin/env python3
"""mesh_publisher_v0.py - Package local sealed chain for voluntary contribution.

Canonical serialization is PINNED here and must match every writer/verifier:
    json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
Any drift from this form produces hash mismatches that look like tampering.

Usage:
    python3 mesh_publisher_v0.py status    Show readiness
    python3 mesh_publisher_v0.py prepare   Validate + stage bundle
    python3 mesh_publisher_v0.py submit    Print contribution instructions
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

STATE_DIR = Path(os.path.expanduser("~/.openroot_sovereign"))
CHAIN_FILE = STATE_DIR / "local_chain.jsonl"
STAGING_DIR = STATE_DIR / "staging"


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_chain():
    if not CHAIN_FILE.exists():
        return []
    records = []
    with open(CHAIN_FILE) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def validate_chain(records):
    errors = []
    prev = None
    for i, rec in enumerate(records):
        stored = rec.get("record_sha256")
        body = {k: v for k, v in rec.items() if k != "record_sha256"}
        recomputed = sha_text(canonical(body))
        if stored != recomputed:
            errors.append("Record " + str(i) + ": record_sha256 mismatch")
        link = rec.get("prev_hash")
        if prev is not None and link != prev:
            errors.append("Record " + str(i) + ": prev_hash does not link to predecessor")
        if link == "GENESIS" and i != 0:
            errors.append("Record " + str(i) + ": unexpected GENESIS anchor mid-chain")
        prev = stored
    return errors


def cmd_status():
    records = load_chain()
    staged = sorted(STAGING_DIR.glob("publication_*.jsonl")) if STAGING_DIR.exists() else []
    print("Local chain records: " + str(len(records)))
    if records:
        head = records[-1].get("record_sha256", "?")
        print("Head: " + head[:24] + "...")
    print("Staged bundles: " + str(len(staged)))
    if records and not staged:
        print("Ready: run 'prepare' to build a publication bundle.")
    elif staged:
        print("Bundle staged: run 'submit' for contribution instructions.")
    elif not records:
        print("Chain empty: bootstrap an instance first (independent_instance_bootstrap_pure.py init).")


def cmd_prepare():
    records = load_chain()
    if not records:
        print("ERROR: Empty chain. Nothing to publish.")
        return 1
    errors = validate_chain(records)
    if errors:
        print("VALIDATION FAILED (" + str(len(errors)) + " issues):")
        for e in errors[:5]:
            print("  - " + e)
        print("Fix before publishing. Checksum drift usually means separator convention mismatch:")
        print("  canonical form = sort_keys=True, separators=(',',':')")
        return 1
    bundle = {
        "schema": "publication_bundle_v1",
        "prepared_utc": datetime.now(timezone.utc).isoformat(),
        "total_records": len(records),
        "head_hash": records[-1].get("record_sha256", ""),
        "records": records,
    }
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_path = STAGING_DIR / ("publication_" + stamp + ".jsonl")
    with open(out_path, "w") as f:
        f.write(canonical(bundle) + chr(10))
    pkg_hash = sha_text(canonical({k: v for k, v in bundle.items()}))
    print("Bundle prepared: " + str(out_path))
    print("Records: " + str(len(records)))
    print("Package sha256: " + pkg_hash)
    return 0


def cmd_submit():
    if not STAGING_DIR.exists():
        print("No staged bundles. Run 'prepare' first.")
        return 1
    staged = sorted(STAGING_DIR.glob("publication_*.jsonl"))
    if not staged:
        print("Staging directory empty. Run 'prepare' first.")
        return 1
    latest = staged[-1]
    print("To contribute this bundle:")
    print("  1. Fork https://github.com/jesseray718/openroot")
    print("  2. Copy " + latest.name + " into contributions/<your-name>/submission.jsonl")
    print("  3. Commit, push, open a PR against main")
    print("  4. Reviewers verify each record hash independently before merge")
    print("Bundle path: " + str(latest))
    return 0


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("--help", "-h"):
        print(__doc__)
        return 0
    cmd = args[0]
    if cmd == "status":
        cmd_status()
        return 0
    if cmd == "prepare":
        return cmd_prepare()
    if cmd == "submit":
        return cmd_submit()
    print("Unknown command: " + cmd)
    print("Available: status / prepare / submit")
    return 1


if __name__ == "__main__":
    sys.exit(main())