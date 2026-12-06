#!/usr/bin/env python3
"""Locate pathway & verifier artifacts, seal payload + hashes + verifier code into one bundle,
and verify bundles standalone on any node (including a15)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path
from typing import Any

try:
    import blake3 as _blake3_pkg  # type: ignore[import-not-found]
except ImportError:
    _blake3_pkg = None

STANDALONE_VERIFIER_SOURCE = '''#!/usr/bin/env python3
"""Embedded standalone recompute & integrity verifier for OpenRoot pathway bundles."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

try:
    import blake3 as _blake3_pkg  # type: ignore[import-not-found]
except ImportError:
    _blake3_pkg = None


def digest_pair(data: bytes) -> tuple[str, str]:
    sha_hex = hashlib.sha256(data).hexdigest()
    if _blake3_pkg is not None:
        b3_hex = _blake3_pkg.blake3(data).hexdigest()
    else:
        h = hashlib.blake2b(digest_size=32)
        h.update(b"openroot-blake3-fallback-v1\\x00")
        h.update(data)
        b3_hex = h.hexdigest()
    return b3_hex, sha_hex


def merkle_root_hex(leaves: list[str]) -> str:
    if not leaves:
        return hashlib.sha256(b"EMPTY_MERKLE_TREE").hexdigest()
    layer = list(leaves)
    while len(layer) > 1:
        nxt: list[str] = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else left
            nxt.append(hashlib.sha256(f"{left}:{right}".encode("utf-8")).hexdigest())
        layer = nxt
    return layer[0]


def verify_bundle(bundle: dict) -> tuple[bool, list[str]]:
    errors: list[str] = []
    payload_text = bundle.get("pathway_payload_text", "")
    verifier_code = bundle.get("verifier_code", "")
    expected = bundle.get("seals", {})

    payload_bytes = payload_text.encode("utf-8")
    verifier_bytes = verifier_code.encode("utf-8")

    re_b3, re_sha = digest_pair(payload_bytes)
    lines = [ln for ln in payload_text.splitlines() if ln.strip()]
    line_shas = [hashlib.sha256(ln.encode("utf-8")).hexdigest() for ln in lines]
    re_merkle = merkle_root_hex(line_shas)
    re_ver_sha = hashlib.sha256(verifier_bytes).hexdigest()

    if re_sha != expected.get("payload_sha256"):
        errors.append("payload_sha256 mismatch on recompute")
    if re_b3 != expected.get("payload_blake3_or_fallback"):
        errors.append("payload_blake3_or_fallback mismatch on recompute")
    if re_merkle != expected.get("pathway_lines_merkle_sha256"):
        errors.append("pathway_lines_merkle_sha256 mismatch on recompute")
    if re_ver_sha != expected.get("verifier_code_sha256"):
        errors.append("verifier_code_sha256 mismatch on recompute")

    return (len(errors) == 0), errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: verify_bundle <bundle.json>", file=sys.stderr)
        return 2
    bpath = Path(argv[1])
    if not bpath.is_file():
        print(f"FAIL: bundle not found: {bpath}", file=sys.stderr)
        return 2
    bundle = json.loads(bpath.read_text(encoding="utf-8"))
    ok, errs = verify_bundle(bundle)
    if ok:
        seals = bundle.get("seals", {})
        print(f"OK RECOMPUTED & VERIFIED bundle_id={bundle.get('bundle_id')} lines={seals.get('line_count')} merkle={seals.get('pathway_lines_merkle_sha256')}")
        return 0
    for e in errs:
        print(f"FAIL: {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
'''


def digest_pair(data: bytes) -> tuple[str, str, str]:
    sha_hex = hashlib.sha256(data).hexdigest()
    if _blake3_pkg is not None:
        return _blake3_pkg.blake3(data).hexdigest(), sha_hex, "measured_blake3"
    h = hashlib.blake2b(digest_size=32)
    h.update(b"openroot-blake3-fallback-v1\x00")
    h.update(data)
    return h.hexdigest(), sha_hex, "derived_blake2b_fallback"


def merkle_root_hex(leaves: list[str]) -> str:
    if not leaves:
        return hashlib.sha256(b"EMPTY_MERKLE_TREE").hexdigest()
    layer = list(leaves)
    while len(layer) > 1:
        nxt: list[str] = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else left
            nxt.append(hashlib.sha256(f"{left}:{right}".encode("utf-8")).hexdigest())
        layer = nxt
    return layer[0]


def discover_candidates(search_root: Path) -> dict[str, list[str]]:
    """Find existing pathway/ledger files and chain/verifier scripts under search_root."""
    skip_dirs = {".git", "__pycache__", ".venv", "venv", "node_modules"}
    pathways: list[str] = []
    verifiers: list[str] = []

    if not search_root.is_dir():
        return {"pathways": pathways, "verifiers": verifiers}

    for dirpath, dirnames, filenames in os.walk(search_root, followlinks=False):
        dirnames[:] = [d for d in sorted(dirnames) if d not in skip_dirs]
        for name in sorted(filenames):
            low = name.lower()
            fp = str(Path(dirpath) / name)
            if "pathway" in low and (low.endswith(".jsonl") or low.endswith(".json") or low.endswith(".db")):
                pathways.append(fp)
            if ("verify" in low or "chain" in low) and (low.endswith(".py") or low.endswith(".sh")):
                verifiers.append(fp)

    return {"pathways": pathways, "verifiers": verifiers}


def build_bundle(pathway_path: Path, verifier_path: Path | None) -> dict[str, Any]:
    raw_payload_bytes = pathway_path.read_bytes()
    payload_text = raw_payload_bytes.decode("utf-8", errors="replace")

    if verifier_path and verifier_path.is_file():
        verifier_code = verifier_path.read_text(encoding="utf-8", errors="replace")
        verifier_source_ref = str(verifier_path.resolve())
    else:
        verifier_code = STANDALONE_VERIFIER_SOURCE
        verifier_source_ref = "embedded:STANDALONE_VERIFIER_SOURCE"

    verifier_bytes = verifier_code.encode("utf-8")
    b3_hex, sha_hex, b3_basis = digest_pair(raw_payload_bytes)
    lines = [ln for ln in payload_text.splitlines() if ln.strip()]
    line_shas = [hashlib.sha256(ln.encode("utf-8")).hexdigest() for ln in lines]
    lines_merkle = merkle_root_hex(line_shas)
    ver_sha = hashlib.sha256(verifier_bytes).hexdigest()

    seals = {
        "line_count": len(lines),
        "payload_bytes": len(raw_payload_bytes),
        "payload_sha256": sha_hex,
        "payload_blake3_or_fallback": b3_hex,
        "blake3_basis": b3_basis,
        "pathway_lines_merkle_sha256": lines_merkle,
        "verifier_code_sha256": ver_sha,
    }
    bundle_id = hashlib.sha256(
        f"{sha_hex}|{lines_merkle}|{ver_sha}".encode("utf-8")
    ).hexdigest()[:16]

    return {
        "schema": "openroot.pathway_seal_bundle.v1",
        "bundle_id": bundle_id,
        "sealed_at_epoch": int(time.time()),
        "origin_host": platform.node(),
        "pathway_source_path": str(pathway_path.resolve()),
        "verifier_source_path": verifier_source_ref,
        "seals": seals,
        "pathway_payload_text": payload_text,
        "verifier_code": verifier_code,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Locate, seal, and verify OpenRoot pathway bundles.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    loc_p = sub.add_parser("locate", help="Find candidate pathway files and verifier scripts")
    loc_p.add_argument("--search-root", type=Path, default=Path("/home/jesse/openroot"))

    seal_p = sub.add_parser("seal", help="Seal payload + hashes + verifier code into one bundle JSON")
    seal_p.add_argument("--pathway", type=Path, required=True, help="Path to pathway JSONL/JSON file")
    seal_p.add_argument("--verifier", type=Path, default=None, help="Optional verifier script to embed")
    seal_p.add_argument("--out", type=Path, required=True, help="Output sealed bundle JSON path")

    ver_p = sub.add_parser("verify-bundle", help="Recompute hashes/Merkle and verify a sealed bundle")
    ver_p.add_argument("--bundle", type=Path, required=True, help="Path to sealed bundle JSON")

    args = parser.parse_args()

    if args.cmd == "locate":
        found = discover_candidates(args.search_root)
        print(json.dumps(found, indent=2))
        return 0

    if args.cmd == "seal":
        if not args.pathway.is_file():
            print(f"ERROR: pathway file not found: {args.pathway}", file=sys.stderr)
            return 2
        bundle = build_bundle(args.pathway, args.verifier)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        tmp = args.out.with_suffix(args.out.suffix + f".tmp.{os.getpid()}")
        tmp.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, args.out)
        print(f"SEALED bundle_id={bundle['bundle_id']} -> {args.out}")
        print(json.dumps(bundle["seals"], indent=2))
        return 0

    if args.cmd == "verify-bundle":
        if not args.bundle.is_file():
            print(f"ERROR: bundle not found: {args.bundle}", file=sys.stderr)
            return 2
        bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
        # Run embedded verifier code via python3 -c so the stored verifier_code itself is executed
        proc = subprocess_verify(bundle, args.bundle)
        return proc

    return 1


def subprocess_verify(bundle: dict[str, Any], bundle_path: Path) -> int:
    import subprocess
    verifier_code = bundle.get("verifier_code") or STANDALONE_VERIFIER_SOURCE
    res = subprocess.run(
        [sys.executable, "-c", verifier_code, str(bundle_path)],
        text=True,
        capture_output=True,
    )
    if res.stdout:
        print(res.stdout.strip())
    if res.stderr:
        print(res.stderr.strip(), file=sys.stderr)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
