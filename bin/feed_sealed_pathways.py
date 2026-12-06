#!/usr/bin/env python3
"""Verify a sealed pathway bundle and feed every entry in bounded line batches to local AI."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def verify_bundle(bundle_path: Path, bundle: dict[str, Any]) -> None:
    verifier_code = bundle.get("verifier_code")
    if not isinstance(verifier_code, str) or not verifier_code.strip():
        raise ValueError("Bundle missing embedded verifier_code")

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(verifier_code)
        ver_path = Path(tf.name)
    try:
        res = subprocess.run(
            [sys.executable, str(ver_path), str(bundle_path)],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Embedded verifier failed:\n{res.stdout}{res.stderr}")
    finally:
        try:
            ver_path.unlink(missing_ok=True)
        except OSError:
            pass


def iter_entry_line_batches(
    entry: dict[str, Any],
    batch_lines: int,
    basis_filter: str,
) -> list[dict[str, Any]]:
    raw_lines = [ln.strip() for ln in str(entry.get("payload_text", "")).splitlines() if ln.strip()]
    if basis_filter != "all":
        lines = [ln for ln in raw_lines if basis_filter in ln]
    else:
        lines = raw_lines

    if not lines:
        return []

    batches: list[dict[str, Any]] = []
    total_batches = (len(lines) + batch_lines - 1) // batch_lines
    for b_idx in range(total_batches):
        start = b_idx * batch_lines
        end = min(start + batch_lines, len(lines))
        chunk = lines[start:end]
        batches.append(
            {
                "label": entry.get("label", "unknown"),
                "payload_sha256": entry.get("payload_sha256", ""),
                "tidbits_merkle_sha256": entry.get("tidbits_merkle_sha256", ""),
                "epistemic_basis_counts": entry.get("epistemic_basis_counts", {}),
                "batch_index": b_idx + 1,
                "total_batches_in_entry": total_batches,
                "line_start_1based": start + 1,
                "line_end_1based": end,
                "filtered_lines_in_entry": len(lines),
                "batch_line_count": len(chunk),
                "batch_lines": chunk,
            }
        )
    return batches


def call_local_ai(endpoint: str, model: str, system_msg: str, user_msg: str, timeout_s: float = 60.0) -> str:
    body: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
    }
    if not endpoint.rstrip("/").endswith("/api/chat"):
        body["temperature"] = 0.2
    else:
        body["stream"] = False

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return f"_[Local AI call error: {exc}]_"

    if isinstance(data.get("message"), dict):
        return str(data["message"].get("content", "")).strip()
    choices = data.get("choices", [])
    if choices and isinstance(choices[0], dict):
        msg = choices[0].get("message", {})
        return str(msg.get("content", "")).strip()
    return "_[Local AI returned empty content]_"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Verify a sealed pathway bundle and feed every entry in bounded line batches to local AI."
    )
    ap.add_argument("--bundle", type=Path, default=Path("/tmp/stress_bundle_a15.json"))
    ap.add_argument("--instruction", type=str, required=True, help="Task for the model over each pathway batch")
    ap.add_argument("--batch-lines", type=int, default=40, help="Maximum pathway lines per model call")
    ap.add_argument(
        "--basis-filter",
        type=str,
        choices=["all", "measured", "hypothesis_pending_bench"],
        default="all",
    )
    ap.add_argument("--endpoint", type=str, default="http://127.0.0.1:8080/v1/chat/completions")
    ap.add_argument("--model", type=str, default="qwen2.5-coder-7b")
    ap.add_argument("--out-dir", type=Path, default=Path("/home/jesse/openroot/openroot-dossier/pathway_feeds"))
    ap.add_argument(
        "--ledger",
        type=Path,
        default=Path("/home/jesse/openroot/openroot-dossier/pathway_feed_ledger.jsonl"),
    )
    args = ap.parse_args()

    if args.batch_lines < 1:
        raise ValueError("--batch-lines must be >= 1")

    t0 = time.perf_counter()
    bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
    if not isinstance(bundle, dict):
        raise ValueError("Bundle root must be a JSON object")

    verify_bundle(args.bundle, bundle)

    system_msg = (
        "You analyze sealed OpenRoot pathway data. Treat only explicitly marked measured/benchmarked items "
        "as measured facts, keep hypothesis_pending_bench items clearly labeled as unverified hypotheses, and "
        "reference entry labels or payload_sha256 prefixes when citing records."
    )

    sections: list[str] = [
        f"# Combined Pathway Feed Report: `{bundle.get('bundle_id', 'bundle')}`",
        "",
        f"- **Bundle Merkle SHA-256:** `{bundle.get('bundle_merkle_sha256', '')}`",
        f"- **Tidbits Merkle SHA-256:** `{bundle.get('tidbits_merkle_sha256', '')}`",
        f"- **Basis Filter:** `{args.basis_filter}` | **Batch Size:** `{args.batch_lines}` lines",
        "",
    ]

    entries_processed = 0
    total_batches = 0
    total_lines_fed = 0
    batch_log: list[dict[str, Any]] = []

    for e_idx, entry in enumerate(bundle.get("entries", [])):
        if not isinstance(entry, dict):
            continue
        batches = iter_entry_line_batches(entry, batch_lines=args.batch_lines, basis_filter=args.basis_filter)
        if not batches:
            continue

        entries_processed += 1
        label = str(entry.get("label", f"entry_{e_idx}"))
        sha_short = str(entry.get("payload_sha256", ""))[:12]
        sections.append(f"## Entry {e_idx}: `{label}` (`{sha_short}`)")
        sections.append("")

        for b in batches:
            total_batches += 1
            total_lines_fed += int(b["batch_line_count"])

            user_msg = (
                f"Bundle ID: {bundle.get('bundle_id')}\n"
                f"Bundle Merkle SHA-256: {bundle.get('bundle_merkle_sha256')}\n"
                f"Tidbits Merkle SHA-256: {bundle.get('tidbits_merkle_sha256')}\n"
                f"Entry {e_idx} Batch {b['batch_index']}/{b['total_batches_in_entry']} "
                f"(lines {b['line_start_1based']}-{b['line_end_1based']} of {b['filtered_lines_in_entry']})\n"
                f"Instruction: {args.instruction}\n\n"
                "PATHWAY_BATCH_JSON:\n"
                + json.dumps(b, ensure_ascii=False, indent=2)
            )

            reply = call_local_ai(args.endpoint, args.model, system_msg, user_msg)
            sections.append(
                f"### Batch {b['batch_index']}/{b['total_batches_in_entry']} "
                f"(Lines {b['line_start_1based']}–{b['line_end_1based']})"
            )
            sections.append("")
            sections.append(reply)
            sections.append("")

            batch_log.append(
                {
                    "entry_index": e_idx,
                    "label": label,
                    "batch_index": b["batch_index"],
                    "total_batches_in_entry": b["total_batches_in_entry"],
                    "lines_fed": b["batch_line_count"],
                }
            )

    combined_md = "\n".join(sections).rstrip() + "\n"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = args.out_dir / f"{stamp}_{bundle.get('bundle_id', 'bundle')}_all_entries.md"
    out_path.write_text(combined_md, encoding="utf-8")

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    audit = {
        "timestamp_utc": stamp,
        "bundle_path": str(args.bundle),
        "bundle_id": bundle.get("bundle_id"),
        "bundle_merkle_sha256": bundle.get("bundle_merkle_sha256"),
        "tidbits_merkle_sha256": bundle.get("tidbits_merkle_sha256"),
        "entries_processed": entries_processed,
        "total_batches": total_batches,
        "total_lines_fed": total_lines_fed,
        "batch_lines_cap": args.batch_lines,
        "basis_filter": args.basis_filter,
        "model": args.model,
        "output_path": str(out_path),
        "output_sha256": hashlib.sha256(combined_md.encode("utf-8")).hexdigest(),
        "elapsed_ms": elapsed_ms,
        "batches": batch_log,
    }
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    with args.ledger.open("a", encoding="utf-8") as lf:
        lf.write(json.dumps(audit, ensure_ascii=False) + "\n")

    print(json.dumps(audit, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
