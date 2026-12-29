#!/usr/bin/env python3
import argparse, hashlib, json, os, sys, time
from pathlib import Path

def canonical_line(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.expanduser("~/.openroot_sovereign/forks"))
    ap.add_argument("--out", default="receipts/sync_back_outbox")
    ap.add_argument("--node-id", required=True)
    ap.add_argument("--tier", default="PUBLIC", choices=["PUBLIC", "INTERNAL", "RESTRICTED"])
    args = ap.parse_args()

    src_dir, out_dir = Path(args.src), Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    if src_dir.exists():
        for p in sorted(src_dir.glob("*.jsonl")):
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rec = json.loads(line)
                    rec.setdefault("accessibility_tier", args.tier)
                    records.append(rec)

    name = f"contribution_{args.node_id}_{int(time.time())}.jsonl"
    payload = ("\n".join(canonical_line(r) for r in records) + ("\n" if records else "")).encode("utf-8")
    (out_dir / name).write_bytes(payload)

    receipt = {
        "schema": "openroot_sync_back_receipt_v0",
        "node_id": args.node_id,
        "record_count": len(records),
        "bundle_file": name,
        "bundle_sha256": hashlib.sha256(payload).hexdigest(),
        "review_required": True,
    }
    (out_dir / f"{name}.receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_dir / name} ({len(records)} records)")

if __name__ == "__main__":
    sys.exit(main() or 0)
