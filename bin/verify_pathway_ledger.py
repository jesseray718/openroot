#!/usr/bin/env python3
import hashlib, json, sys
from pathlib import Path

def b3(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=32).hexdigest()

def canonical_body(row: dict) -> bytes:
    return json.dumps({k: v for k, v in row.items() if k != "ph"}, sort_keys=True).encode("utf-8")

def verify_rows(rows: list[dict]) -> tuple[bool, list[str]]:
    errors = []
    prev_ph = None
    for i, r in enumerate(rows):
        rid = r.get("id", f"row-{i}")
        if r.get("prev") != prev_ph:
            errors.append(f"{rid}: prev mismatch (got {r.get('prev')!r}, expected {prev_ph!r})")
        expected_ph = hashlib.blake2b(canonical_body(r), digest_size=32).hexdigest()
        if r.get("ph") != expected_ph:
            errors.append(f"{rid}: ph digest mismatch")
        ans = r.get("answer")
        if ans is not None and r.get("answer_hash"):
            expected_ans = b3(ans)
            if r.get("answer_hash") != expected_ans:
                errors.append(f"{rid}: answer_hash mismatch")
        snap = r.get("evidence_snapshot")
        if isinstance(snap, dict):
            cells = snap.get("cells")
            if isinstance(cells, list):
                for idx, cell in enumerate(cells):
                    if not isinstance(cell, dict) or not cell.get("tid") or not cell.get("body_sha256"):
                        errors.append(f"{rid}: evidence_snapshot.cells[{idx}] missing tid or body_sha256")
        prev_ph = r.get("ph")
    return (len(errors) == 0, errors)

def main() -> int:
    if len(sys.argv) != 2:
        print("usage: verify_pathway_ledger.py <path.jsonl>", file=sys.stderr)
        return 2
    p = Path(sys.argv[1])
    rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    ok, errors = verify_rows(rows)
    print(json.dumps({"file": str(p), "rows": len(rows), "chain_intact": ok, "errors": errors}, indent=2))
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
