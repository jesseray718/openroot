#!/usr/bin/env python3
import hashlib
import json
import os
import sys
import time
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "openroot/ledger/query_pathways.jsonl"
DEFAULT_ATTESTATIONS = Path.home() / "openroot/ledger/pathway_attestations.jsonl"


def digest_b2(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=32).hexdigest()


def recompute_ph(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k != "ph"}
    compact_hash = digest_b2(json.dumps(body, sort_keys=True, separators=(",", ":")))
    if rec.get("canon_sep") == "compact" or rec.get("ph") == compact_hash:
        return compact_hash
    return digest_b2(json.dumps(body, sort_keys=True))


def recompute_dossier_hash(rec: dict) -> str | None:
    if isinstance(rec.get("dossier"), dict):
        d = {k: v for k, v in rec["dossier"].items() if k != "dossier_hash_b2"}
        return digest_b2(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False))

    required = {
        "question",
        "terms",
        "fts5_pods_scanned",
        "raw_hits",
        "dedup_candidates",
        "pruned_count",
        "pruned_chars",
        "max_total_chars",
        "elapsed_ms",
        "evidence",
    }
    if required.issubset(rec.keys()):
        d = {k: rec[k] for k in required}
        return digest_b2(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    return None


def recompute_and_attest(ledger_path: Path, attest_path: Path, node_id: str) -> dict:
    lines = []
    if ledger_path.exists():
        lines = [ln.strip() for ln in ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

    expected_prev: str | None = None
    mismatches: list[dict] = []
    checked = 0
    origin_nodes: set[str] = set()

    for idx, raw in enumerate(lines, start=1):
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError as exc:
            mismatches.append({"index": idx, "reason": "INVALID_JSON", "detail": str(exc)})
            continue

        checked += 1
        origin_nodes.add(str(rec.get("node_id") or "unknown"))

        algo = rec.get("hash_algo")
        if algo not in ("blake2b-256", None):
            mismatches.append({"index": idx, "reason": "UNEXPECTED_HASH_ALGO", "hash_algo": algo})

        rec_prev = rec.get("prev")
        if rec_prev != expected_prev:
            mismatches.append({
                "index": idx,
                "reason": "PREV_LINK_MISMATCH",
                "expected_prev": expected_prev,
                "recorded_prev": rec_prev,
            })

        calc_ph = recompute_ph(rec)
        rec_ph = rec.get("ph")
        if rec_ph != calc_ph:
            mismatches.append({
                "index": idx,
                "reason": "PH_DIGEST_MISMATCH",
                "expected_ph": calc_ph,
                "recorded_ph": rec_ph,
            })

        rec_dh = rec.get("dossier_hash_b2")
        if rec_dh:
            calc_dh = recompute_dossier_hash(rec)
            if calc_dh is not None and calc_dh != rec_dh:
                mismatches.append({
                    "index": idx,
                    "reason": "DOSSIER_HASH_MISMATCH",
                    "expected_dossier_hash_b2": calc_dh,
                    "recorded_dossier_hash_b2": rec_dh,
                })

        if isinstance(rec_ph, str) and rec_ph:
            expected_prev = rec_ph

    verdict = "RECOMPUTE_MATCH" if len(mismatches) == 0 else "RECOMPUTE_DRIFT"
    attest_path.parent.mkdir(parents=True, exist_ok=True)

    prev_attest_hash: str | None = None
    if attest_path.exists():
        alines = [ln.strip() for ln in attest_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if alines:
            try:
                prev_attest_hash = json.loads(alines[-1]).get("ah")
            except json.JSONDecodeError:
                prev_attest_hash = None

    attest_record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "attest_node": node_id,
        "hash_algo": "blake2b-256",
        "ledger_path": str(ledger_path),
        "origin_nodes": sorted(origin_nodes),
        "records_checked": checked,
        "chain_head_ph": expected_prev,
        "mismatch_count": len(mismatches),
        "verdict": verdict,
        "prev_ah": prev_attest_hash,
    }
    attest_record["ah"] = digest_b2(
        json.dumps({k: v for k, v in attest_record.items() if k != "ah"}, sort_keys=True, separators=(",", ":"))
    )

    with attest_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(attest_record, sort_keys=True) + "\n")

    return {
        "attestation": attest_record,
        "mismatches": mismatches[:25],
    }


def main() -> int:
    ledger = Path(os.path.expanduser(os.environ.get("PATHWAY_LEDGER", str(DEFAULT_LEDGER))))
    attest_out = Path(os.path.expanduser(os.environ.get("ATTEST_OUT", str(DEFAULT_ATTESTATIONS))))
    node_id = os.environ.get("NODE_ID", os.uname().nodename)
    res = recompute_and_attest(ledger, attest_out, node_id)
    print(json.dumps(res, indent=2))
    return 0 if res["attestation"]["verdict"] == "RECOMPUTE_MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
