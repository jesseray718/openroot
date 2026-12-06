#!/usr/bin/env python3
"""Seal pathway payload + hashes + embedded verifier code into one portable bundle for a15."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

try:
    import blake3 as _blake3_pkg  # type: ignore[import-not-found]
except ImportError:
    _blake3_pkg = None

EMBEDDED_VERIFIER = '''#!/usr/bin/env python3
"""Standalone verifier embedded inside an OpenRoot pathway bundle."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

try:
    import blake3 as _blake3_pkg  # type: ignore[import-not-found]
except ImportError:
    _blake3_pkg = None


def dual_hash(data: bytes) -> tuple[str, str]:
    sha_hex = hashlib.sha256(data).hexdigest()
    if _blake3_pkg is not None:
        b3_hex = _blake3_pkg.blake3(data).hexdigest()
    else:
        h = hashlib.blake2b(digest_size=32)
        h.update(b"openroot-blake3-fallback-v1\\x00")
        h.update(data)
        b3_hex = h.hexdigest()
    return b3_hex, sha_hex


def merkle_root(leaves: list[str]) -> str:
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


def verify(bundle: dict) -> tuple[bool, list[str]]:
    errs: list[str] = []
    payload_text = bundle.get("pathway_payload_text", "")
    verifier_code = bundle.get("verifier_code", "")
    seals = bundle.get("seals", {})

    re_b3, re_sha = dual_hash(payload_text.encode("utf-8"))
    lines = [ln for ln in payload_text.splitlines() if ln.strip()]
    re_merkle = merkle_root([hashlib.sha256(ln.encode("utf-8")).hexdigest() for ln in lines])
    re_ver_sha = hashlib.sha256(verifier_code.encode("utf-8")).hexdigest()

    if re_sha != seals.get("payload_sha256"):
        errs.append("payload_sha256 mismatch")
    if re_b3 != seals.get("payload_blake3_or_fallback"):
        errs.append("payload_blake3_or_fallback mismatch")
    if re_merkle != seals.get("pathway_lines_merkle_sha256"):
        errs.append("pathway_lines_merkle_sha256 mismatch")
    if re_ver_sha != seals.get("verifier_code_sha256"):
        errs.append("verifier_code_sha256 mismatch")

    return len(errs) == 0, errs


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: embedded_verifier <bundle.json>", file=sys.stderr)
        return 2
    p = Path(argv[1])
    if not p.is_file():
        print(f"FAIL: missing bundle {p}", file=sys.stderr)
        return 2
    bundle = json.loads(p.read_text(encoding="utf-8"))
    ok, errs = verify(bundle)
    if ok:
        s = bundle.get("seals", {})
        print(
            f"VERIFIED_OK bundle_id={bundle.get('bundle_id')} lines={s.get('line_count')} "
            f"merkle={s.get('pathway_lines_merkle_sha256')}"
        )
        return 0
    for e in errs:
        print(f"VERIFIED_FAIL: {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
'''


def dual_hash(data: bytes) -> tuple[str, str, str]:
    sha_hex = hashlib.sha256(data).hexdigest()
    if _blake3_pkg is not None:
        return _blake3_pkg.blake3(data).hexdigest(), sha_hex, "measured_blake3"
    h = hashlib.blake2b(digest_size=32)
    h.update(b"openroot-blake3-fallback-v1\x00")
    h.update(data)
    return h.hexdigest(), sha_hex, "derived_blake2b_fallback"


def merkle_root(leaves: list[str]) -> str:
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


def find_pathways(root: Path) -> list[str]:
    skip = {".git", "__pycache__", ".venv", "venv", "node_modules"}
    hits: list[str] = []
    if not root.is_dir():
        return hits
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in sorted(dirnames) if d not in skip]
        for name in sorted(filenames):
            low = name.lower()
            if "pathway" in low and (low.endswith(".jsonl") or low.endswith(".json") or low.endswith(".md")):
                hits.append(str(Path(dirpath) / name))
    return hits


def seal_file(pathway_file: Path, verifier_file: Path | None) -> dict[str, Any]:
    raw_bytes = pathway_file.read_bytes()
    payload_text = raw_bytes.decode("utf-8", errors="replace")

    if verifier_file is not None and verifier_file.is_file():
        verifier_code = verifier_file.read_text(encoding="utf-8", errors="replace")
        verifier_ref = str(verifier_file.resolve())
    else:
        verifier_code = EMBEDDED_VERIFIER
        verifier_ref = "embedded:EMBEDDED_VERIFIER"

    b3_hex, sha_hex, b3_basis = dual_hash(raw_bytes)
    lines = [ln for ln in payload_text.splitlines() if ln.strip()]
    line_merkle = merkle_root([hashlib.sha256(ln.encode("utf-8")).hexdigest() for ln in lines])
    ver_sha = hashlib.sha256(verifier_code.encode("utf-8")).hexdigest()

    seals = {
        "line_count": len(lines),
        "payload_bytes": len(raw_bytes),
        "payload_sha256": sha_hex,
        "payload_blake3_or_fallback": b3_hex,
        "blake3_basis": b3_basis,
        "pathway_lines_merkle_sha256": line_merkle,
        "verifier_code_sha256": ver_sha,
    }
    bundle_id = hashlib.sha256(f"{sha_hex}|{line_merkle}|{ver_sha}".encode("utf-8")).hexdigest()[:16]

    return {
        "schema": "openroot.pathway_bundle.v1",
        "bundle_id": bundle_id,
        "sealed_at_epoch": int(time.time()),
        "origin_host": platform.node(),
        "pathway_source": str(pathway_file.resolve()),
        "verifier_source": verifier_ref,
        "seals": seals,
        "pathway_payload_text": payload_text,
        "verifier_code": verifier_code,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Find, seal, and verify OpenRoot pathway bundles.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_find = sub.add_parser("find", help="List candidate pathway files under a directory")
    p_find.add_argument("--root", type=Path, default=Path("/home/jesse/openroot"))

    p_seal = sub.add_parser("seal", help="Seal payload + digests/Merkle + verifier code into one JSON bundle")
    p_seal.add_argument("--pathway", type=Path, required=True)
    p_seal.add_argument("--verifier", type=Path, default=None)
    p_seal.add_argument("--out", type=Path, required=True)

    p_ver = sub.add_parser("verify", help="Run embedded verifier_code against a bundle JSON")
    p_ver.add_argument("--bundle", type=Path, required=True)

    args = parser.parse_args()

    if args.cmd == "find":
        print(json.dumps(find_pathways(args.root), indent=2))
        return 0

    if args.cmd == "seal":
        if not args.pathway.is_file():
            print(f"ERROR: pathway file not found: {args.pathway}", file=sys.stderr)
            return 2
        bundle = seal_file(args.pathway, args.verifier)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        tmp = args.out.with_suffix(args.out.suffix + f".tmp.{os.getpid()}")
        tmp.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, args.out)
        print(f"SEALED bundle_id={bundle['bundle_id']} -> {args.out}")
        print(json.dumps(bundle["seals"], indent=2))
        return 0

    if args.cmd == "verify":
        if not args.bundle.is_file():
            print(f"ERROR: bundle not found: {args.bundle}", file=sys.stderr)
            return 2
        bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
        code = bundle.get("verifier_code") or EMBEDDED_VERIFIER
        res = subprocess.run([sys.executable, "-c", code, str(args.bundle)], capture_output=True, text=True)
        if res.stdout:
            print(res.stdout.strip())
        if res.stderr:
            print(res.stderr.strip(), file=sys.stderr)
        return res.returncode

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
