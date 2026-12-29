#!/usr/bin/env python3
"""independent_instance_bootstrap.py - Self-sovereign OpenRoot participation toolkit.

Run this on ANY device to establish your own verified instance connected to global meta-mesh.
No permission required. No central server trust needed. Just clone, run, customize freely.

Usage:
    python3 independent_instance_bootstrap.py init     # Initialize local instance
    python3 independent_instance_bootstrap.py sync     # Pull latest from upstream (optional)
    python3 independent_instance_bootstrap.py ask      # Ask question with local sealing
    python3 independent_instance_bootstrap.py fork     # Create opinion-divergent branch
    python3 independent_instance_bootstrap.py publish  # Share your fork publicly (optional)
"""
import json, os, hashlib, sys, argparse
from datetime import datetime, timezone

LOCAL_STATE = os.path.expanduser("~/.openroot_sovereign/")
os.makedirs(LOCAL_STATE, exist_ok=True)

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

cmd_init = """
wget -q https://raw.githubusercontent.com/jesseray718/openroot/main/receipts/meta_mesh_genesis_root.json -O ~/.openroot_sovereign/genesis_root.json || true
git clone --depth 1 https://github.com/jesseray718/openroot.git ~/openroot-reference || true
echo '{"genesis_ref": "$(cat ~/.openroot_sovereign/genesis_root.json | python3 -c 'import sys,json;print(json.load(sys.stdin)["merkle_root_all_components"][:16])')", "initialized_utc": "'"$(date -u +%Y-%m-%dT%H:%M:%SZ)"'"}' > ~/.openroot_sovereign/local_chain.jsonl
echo "Sovereign instance initialized at ~/.openroot_sovereign/"
echo "Genesis reference anchored. Local chain ready for contributions."
echo "You now operate independently. Upstream sync optional."
"""

cmd_ask = """
QUESTION=$(zenity --entry --title="Ask OpenRoot Question" --text="What would you like to know?\n(Your answer will be sealed locally)" 2>/dev/null || echo "")
if [ -z "$QUESTION" ]; then
    read -p "Enter your question: " QUESTION
fi
TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
HEAD_HASH=$(tail -1 ~/.openroot_sovereign/local_chain.jsonl | python3 -c "import sys,json;print(json.load(sys.stdin)['record_sha256'])" 2>/dev/null || echo "GENESIS")
RECORD="{\"schema\":\"sovereign_query_record_v1\",\"timestamp_utc\":\"$TIMESTAMP\",\"question\":\"$QUESTION\",\"prev_hash\":\"$HEAD_HASH\",\"node_id\":\"$(hostname)-sovereign-instance\"}"
HASH=$(echo -n "$RECORD" | sha256sum | cut -d' ' -f1)
FINAL_RECORD="${RECORD%}},\"record_sha256\":\"$HASH\"}"
echo "$FINAL_RECORD" >> ~/.openroot_sovereign/local_chain.jsonl
echo "Sealed locally. Record hash: $HASH"
"""

cmd_fork = """
CURRENT_HEAD=$(tail -1 ~/.openroot_sovereign/local_chain.jsonl | python3 -c "import sys,json;print(json.load(sys.stdin)['record_sha256'])")
echo "Creating fork from parent: $CURRENT_HEAD"
echo "Describe your dissenting position:"
read DISSENT_POSITION
FORK_ID="fork-$(date +%s)-$(echo $DISSENT_POSITION | md5sum | cut -c1-8)"
FORK_RECORD="{\"schema\":\"forked_query_v1\",\"parent_record_sha256\":\"$CURRENT_HEAD\",\"fork_id\":\"$FORK_ID\",\"dissent_position\":\"$DISSENT_POSITION\",\"created_utc\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"node_id\":\"$(hostname)-fork-instance\"}"
FORK_HASH=$(echo -n "$FORK_RECORD" | sha256sum | cut -d' ' -f1)
COMPLETE_FORK="${FORK_RECORD%}},\"record_sha256\":\"$FORK_HASH\"}"
mkdir -p ~/.openroot_sovereign/forks/
echo "$COMPLETE_FORK" > ~/.openroot_sovereign/forks/$FORK_ID.jsonl
echo "Fork created: $FORK_ID"
echo "Saved to: ~/.openroot_sovereign/forks/$FORK_ID.jsonl"
echo "Others may adopt/challenge/reject this branch independently."
"""

parser = argparse.ArgumentParser(description="Self-sovereign OpenRoot instance management")
subparsers = parser.add_subparsers(dest="command")
init_p = subparsers.add_parser("init", help="Initialize sovereign instance")
sync_p = subparsers.add_parser("sync", help="Sync with upstream (optional)")
ask_p = subparsers.add_parser("ask", help="Ask question with local sealing")
fork_p = subparsers.add_parser("fork", help="Create opinion-divergent branch")
publish_p = subparsers.add_parser("publish", help="Share fork publicly (optional)")
args = parser.parse_args()

if args.command == "init":
    exec(cmd_init.replace("\n", chr(10)))
elif args.command == "ask":
    exec(cmd_ask.replace("\n", chr(10)))
elif args.command == "fork":
    exec(cmd_fork.replace("\n", chr(10)))
else:
    parser.print_help()
    print("\nExamples:")
    print("  python3 independent_instance_bootstrap.py init    # Set up your own instance")
    print("  python3 independent_instance_bootstrap.py ask     # Ask + seal locally")
    print("  python3 independent_instance_bootstrap.py fork    # Disagree constructively")
