#!/usr/bin/env python3
import hashlib
import json
import os
import sys
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "openroot/ledger/query_pathways.jsonl"


def digest_b2(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=32).hexdigest()


def recompute_ph(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k != "ph"}
    compact_hash = digest_b2(json.dumps(body, sort_keys=True, separators=(",", ":")))
    if rec.get("canon_sep") == "compact" or rec.get("ph") == compact_hash:
        return compact_hash
    return digest_b2(json.dumps(body, sort_keys=True))


def verify_chain(ledger_path: Path) -> dict:
    if not ledger_path.exists():
        return {"ok": False, "ledger": str(ledger_path), "error": "LEDGER_NOT_FOUND", "records": 0}

    lines = [ln.strip() for ln in ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    expected_prev: str | None = None
    errors: list[dict] = []

    for idx, raw in enumerate(lines, start=1):
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append({"index": idx, "reason": "INVALID_JSON", "detail": str(exc)})
            continue

        rec_prev = rec.get("prev")
        if rec_prev != expected_prev:
            errors.append({
                "index": idx,
                "id": rec.get("id"),
                "reason": "PREV_LINK_MISMATCH",
                "expected_prev": expected_prev,
                "recorded_prev": rec_prev,
            })

        calc_ph = recompute_ph(rec)
        rec_ph = rec.get("ph")
        if rec_ph != calc_ph:
            errors.append({
                "index": idx,
                "id": rec.get("id"),
                "reason": "PH_DIGEST_MISMATCH",
                "expected_ph": calc_ph,
                "recorded_ph": rec_ph,
            })

        if isinstance(rec_ph, str) and rec_ph:
            expected_prev = rec_ph

    return {
        "ok": len(errors) == 0,
        "ledger": str(ledger_path),
        "records": len(lines),
        "chain_head": expected_prev,
        "error_count": len(errors),
        "errors": errors[:25],
    }


def main() -> int:
    ledger = Path(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PATHWAY_LEDGER", str(DEFAULT_LEDGER))))
    res = verify_chain(ledger)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
