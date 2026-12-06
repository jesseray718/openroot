#!/usr/bin/env python3
"""Stress & capability harness for OpenRoot pathway deduplication, Stage 1 S/A/D + epistemic
tidbit Merkle sealing, adversarial tamper rejection, and high-volume recompute verification."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

try:
    import blake3 as _blake3_pkg
except ImportError:
    _blake3_pkg = None

_STRUCTURAL_CHARS = set("{}[],:" + chr(34) + chr(39) + " \t\r\n")


def _clean_token(val: str) -> str:
    return val.strip().strip("," + chr(34) + chr(39)).strip()


def _is_structural_json_line(stripped: str) -> bool:
    if not stripped:
        return True
    return all(ch in _STRUCTURAL_CHARS for ch in stripped)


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


def _first_str(obj: dict[str, Any], keys: tuple[str, ...], default: str) -> str:
    for k in keys:
        v = obj.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, (int, float)):
            return str(v)
    return default


def extract_sad_tidbit(line: str, index: int) -> dict[str, str] | None:
    stripped = line.strip()
    if _is_structural_json_line(stripped):
        return None
    line_sha = hashlib.sha256(line.encode("utf-8")).hexdigest()
    source = f"line_{index}"
    action = "observe_pathway"
    destination = "pod_ledger"
    basis = "hypothesis_pending_bench"

    if stripped.startswith("{") and stripped.endswith("}"):
        try:
            rec = json.loads(stripped)
            if isinstance(rec, dict):
                source = _clean_token(_first_str(rec, ("source", "src", "from", "actor", "origin"), source)) or source
                action = _clean_token(_first_str(rec, ("action", "act", "op", "verb", "event"), action)) or action
                destination = _clean_token(_first_str(rec, ("destination", "dst", "dest", "to", "target"), destination)) or destination
                raw_basis = _first_str(rec, ("epistemic_basis", "basis", "evidence_basis"), "").lower()
                if "measured" in raw_basis or "bench" in raw_basis or "verified" in raw_basis:
                    basis = "measured"
                elif "hypothesis" in raw_basis or "pending" in raw_basis or "estimate" in raw_basis:
                    basis = "hypothesis_pending_bench"
                elif rec.get("measured") is True:
                    basis = "measured"
        except json.JSONDecodeError:
            pass
    else:
        parts = [_clean_token(p) for p in stripped.split("|") if _clean_token(p)]
        if len(parts) >= 3:
            source, action, destination = parts[0], parts[1], parts[2]
        elif ":" in stripped:
            head, tail = stripped.split(":", 1)
            cleaned_head = _clean_token(head)
            cleaned_tail = _clean_token(tail)[:80]
            if cleaned_head:
                source = cleaned_head
            if cleaned_tail:
                action = cleaned_tail

    source = _clean_token(source) or f"line_{index}"
    action = _clean_token(action) or "observe_pathway"
    destination = _clean_token(destination) or "pod_ledger"

    low_all = f"{action} {basis} {stripped}".lower()
    if basis != "measured" and ("measured_bench" in low_all or "benchmarked" in low_all):
        basis = "measured"

    tidbit_obj = {
        "source": source,
        "action": action,
        "destination": destination,
        "epistemic_basis": basis,
        "line_sha256": line_sha,
    }
    canonical = json.dumps(tidbit_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    tidbit_obj["tidbit_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return tidbit_obj


def verify_multi_bundle(bundle: dict[str, Any]) -> tuple[bool, list[str]]:
    errs: list[str] = []
    entries = bundle.get("entries", [])
    verifier_code = bundle.get("verifier_code", "")
    expected_root = bundle.get("bundle_merkle_sha256", "")
    expected_ver_sha = bundle.get("verifier_code_sha256", "")
    expected_tidbits_root = bundle.get("tidbits_merkle_sha256", "")

    if hashlib.sha256(verifier_code.encode("utf-8")).hexdigest() != expected_ver_sha:
        errs.append("verifier_code_sha256 mismatch")

    entry_roots: list[str] = []
    entry_tidbit_roots: list[str] = []

    for idx, item in enumerate(entries):
        payload_text = item.get("payload_text", "")
        raw = payload_text.encode("utf-8")
        b3_hex, sha_hex, _ = dual_hash(raw)
        lines = [ln for ln in payload_text.splitlines() if ln.strip()]
        line_root = merkle_root([hashlib.sha256(ln.encode("utf-8")).hexdigest() for ln in lines])

        if sha_hex != item.get("payload_sha256"):
            errs.append(f"entry[{idx}] payload_sha256 mismatch")
        if b3_hex != item.get("payload_blake3_or_fallback"):
            errs.append(f"entry[{idx}] payload_blake3_or_fallback mismatch")
        if line_root != item.get("lines_merkle_sha256"):
            errs.append(f"entry[{idx}] lines_merkle_sha256 mismatch")

        entry_roots.append(hashlib.sha256(f"{sha_hex}:{line_root}".encode("utf-8")).hexdigest())

        item_tidbit_leaves: list[str] = []
        for l_idx, ln in enumerate(lines):
            t_obj = extract_sad_tidbit(ln, l_idx)
            if t_obj is not None:
                item_tidbit_leaves.append(t_obj["tidbit_sha256"])
        item_tidbit_root = merkle_root(item_tidbit_leaves)
        if item.get("tidbits_merkle_sha256") and item_tidbit_root != item.get("tidbits_merkle_sha256"):
            errs.append(f"entry[{idx}] tidbits_merkle_sha256 mismatch")
        entry_tidbit_roots.append(item_tidbit_root)

    recomputed_bundle_root = merkle_root(entry_roots)
    recomputed_tidbits_root = merkle_root(entry_tidbit_roots)

    if recomputed_bundle_root != expected_root:
        errs.append("bundle_merkle_sha256 mismatch")
    if expected_tidbits_root and recomputed_tidbits_root != expected_tidbits_root:
        errs.append("tidbits_merkle_sha256 mismatch")

    return len(errs) == 0, errs


def build_embedded_verifier_source() -> str:
    return (
        "#!/usr/bin/env python3\n"
        "from __future__ import annotations\n"
        "import hashlib, json, sys\n"
        "from pathlib import Path\n"
        "try:\n"
        "    import blake3 as _blake3_pkg\n"
        "except ImportError:\n"
        "    _blake3_pkg = None\n"
        "_STRUCTURAL_CHARS = set('{}[],:' + chr(34) + chr(39) + ' \\t\\r\\n')\n"
        "def _clean_token(val: str) -> str:\n"
        "    return val.strip().strip(',' + chr(34) + chr(39)).strip()\n"
        "def _is_structural_json_line(stripped: str) -> bool:\n"
        "    return (not stripped) or all(ch in _STRUCTURAL_CHARS for ch in stripped)\n"
        "def dual_hash(data: bytes):\n"
        "    sha_hex = hashlib.sha256(data).hexdigest()\n"
        "    if _blake3_pkg is not None:\n"
        "        return _blake3_pkg.blake3(data).hexdigest(), sha_hex, 'measured_blake3'\n"
        "    h = hashlib.blake2b(digest_size=32)\n"
        "    h.update(b'openroot-blake3-fallback-v1\\x00')\n"
        "    h.update(data)\n"
        "    return h.hexdigest(), sha_hex, 'derived_blake2b_fallback'\n"
        "def merkle_root(leaves):\n"
        "    if not leaves:\n"
        "        return hashlib.sha256(b'EMPTY_MERKLE_TREE').hexdigest()\n"
        "    layer = list(leaves)\n"
        "    while len(layer) > 1:\n"
        "        nxt = []\n"
        "        for i in range(0, len(layer), 2):\n"
        "            left = layer[i]\n"
        "            right = layer[i + 1] if i + 1 < len(layer) else left\n"
        "            nxt.append(hashlib.sha256(f'{left}:{right}'.encode('utf-8')).hexdigest())\n"
        "        layer = nxt\n"
        "    return layer[0]\n"
        "def _first_str(obj, keys, default):\n"
        "    for k in keys:\n"
        "        v = obj.get(k)\n"
        "        if isinstance(v, str) and v.strip():\n"
        "            return v.strip()\n"
        "        if isinstance(v, (int, float)):\n"
        "            return str(v)\n"
        "    return default\n"
        "def extract_sad_tidbit(line: str, index: int):\n"
        "    stripped = line.strip()\n"
        "    if _is_structural_json_line(stripped):\n"
        "        return None\n"
        "    line_sha = hashlib.sha256(line.encode('utf-8')).hexdigest()\n"
        "    source = f'line_{index}'\n"
        "    action = 'observe_pathway'\n"
        "    destination = 'pod_ledger'\n"
        "    basis = 'hypothesis_pending_bench'\n"
        "    if stripped.startswith('{') and stripped.endswith('}'):\n"
        "        try:\n"
        "            rec = json.loads(stripped)\n"
        "            if isinstance(rec, dict):\n"
        "                source = _clean_token(_first_str(rec, ('source', 'src', 'from', 'actor', 'origin'), source)) or source\n"
        "                action = _clean_token(_first_str(rec, ('action', 'act', 'op', 'verb', 'event'), action)) or action\n"
        "                destination = _clean_token(_first_str(rec, ('destination', 'dst', 'dest', 'to', 'target'), destination)) or destination\n"
        "                raw_basis = _first_str(rec, ('epistemic_basis', 'basis', 'evidence_basis'), '').lower()\n"
        "                if 'measured' in raw_basis or 'bench' in raw_basis or 'verified' in raw_basis:\n"
        "                    basis = 'measured'\n"
        "                elif 'hypothesis' in raw_basis or 'pending' in raw_basis or 'estimate' in raw_basis:\n"
        "                    basis = 'hypothesis_pending_bench'\n"
        "                elif rec.get('measured') is True:\n"
        "                    basis = 'measured'\n"
        "        except json.JSONDecodeError:\n"
        "            pass\n"
        "    else:\n"
        "        parts = [_clean_token(p) for p in stripped.split('|') if _clean_token(p)]\n"
        "        if len(parts) >= 3:\n"
        "            source, action, destination = parts[0], parts[1], parts[2]\n"
        "        elif ':' in stripped:\n"
        "            head, tail = stripped.split(':', 1)\n"
        "            ch_h = _clean_token(head)\n"
        "            ch_t = _clean_token(tail)[:80]\n"
        "            if ch_h: source = ch_h\n"
        "            if ch_t: action = ch_t\n"
        "    source = _clean_token(source) or f'line_{index}'\n"
        "    action = _clean_token(action) or 'observe_pathway'\n"
        "    destination = _clean_token(destination) or 'pod_ledger'\n"
        "    low_all = f'{action} {basis} {stripped}'.lower()\n"
        "    if basis != 'measured' and ('measured_bench' in low_all or 'benchmarked' in low_all):\n"
        "        basis = 'measured'\n"
        "    t_obj = {'source': source, 'action': action, 'destination': destination, 'epistemic_basis': basis, 'line_sha256': line_sha}\n"
        "    canon = json.dumps(t_obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)\n"
        "    t_obj['tidbit_sha256'] = hashlib.sha256(canon.encode('utf-8')).hexdigest()\n"
        "    return t_obj\n"
        "def verify_multi_bundle(bundle):\n"
        "    errs = []\n"
        "    entries = bundle.get('entries', [])\n"
        "    verifier_code = bundle.get('verifier_code', '')\n"
        "    expected_root = bundle.get('bundle_merkle_sha256', '')\n"
        "    expected_ver_sha = bundle.get('verifier_code_sha256', '')\n"
        "    expected_tidbits_root = bundle.get('tidbits_merkle_sha256', '')\n"
        "    if hashlib.sha256(verifier_code.encode('utf-8')).hexdigest() != expected_ver_sha:\n"
        "        errs.append('verifier_code_sha256 mismatch')\n"
        "    entry_roots = []\n"
        "    entry_tidbit_roots = []\n"
        "    for idx, item in enumerate(entries):\n"
        "        payload_text = item.get('payload_text', '')\n"
        "        raw = payload_text.encode('utf-8')\n"
        "        b3_hex, sha_hex, _ = dual_hash(raw)\n"
        "        lines = [ln for ln in payload_text.splitlines() if ln.strip()]\n"
        "        line_root = merkle_root([hashlib.sha256(ln.encode('utf-8')).hexdigest() for ln in lines])\n"
        "        if sha_hex != item.get('payload_sha256'):\n"
        "            errs.append(f'entry[{idx}] payload_sha256 mismatch')\n"
        "        if b3_hex != item.get('payload_blake3_or_fallback'):\n"
        "            errs.append(f'entry[{idx}] payload_blake3_or_fallback mismatch')\n"
        "        if line_root != item.get('lines_merkle_sha256'):\n"
        "            errs.append(f'entry[{idx}] lines_merkle_sha256 mismatch')\n"
        "        entry_roots.append(hashlib.sha256(f'{sha_hex}:{line_root}'.encode('utf-8')).hexdigest())\n"
        "        item_leaves = []\n"
        "        for l_idx, ln in enumerate(lines):\n"
        "            t_obj = extract_sad_tidbit(ln, l_idx)\n"
        "            if t_obj is not None:\n"
        "                item_leaves.append(t_obj['tidbit_sha256'])\n"
        "        item_root = merkle_root(item_leaves)\n"
        "        if item.get('tidbits_merkle_sha256') and item_root != item.get('tidbits_merkle_sha256'):\n"
        "            errs.append(f'entry[{idx}] tidbits_merkle_sha256 mismatch')\n"
        "        entry_tidbit_roots.append(item_root)\n"
        "    if merkle_root(entry_roots) != expected_root:\n"
        "        errs.append('bundle_merkle_sha256 mismatch')\n"
        "    if expected_tidbits_root and merkle_root(entry_tidbit_roots) != expected_tidbits_root:\n"
        "        errs.append('tidbits_merkle_sha256 mismatch')\n"
        "    return len(errs) == 0, errs\n"
        "def main(argv):\n"
        "    if len(argv) != 2:\n"
        "        print('Usage: embedded_multi_verifier <bundle.json>', file=sys.stderr)\n"
        "        return 2\n"
        "    p = Path(argv[1])\n"
        "    if not p.is_file():\n"
        "        print(f'FAIL: missing bundle {p}', file=sys.stderr)\n"
        "        return 2\n"
        "    try:\n"
        "        bundle = json.loads(p.read_text(encoding='utf-8'))\n"
        "    except (OSError, json.JSONDecodeError) as exc:\n"
        "        print(f'FAIL: unreadable/invalid JSON bundle {p}: {exc}', file=sys.stderr)\n"
        "        return 2\n"
        "    if not isinstance(bundle, dict):\n"
        "        print(f'FAIL: bundle root must be an object: {p}', file=sys.stderr)\n"
        "        return 2\n"
        "    ok, errs = verify_multi_bundle(bundle)\n"
        "    if ok:\n"
        "        print(f\"VERIFIED_MULTI_OK bundle_id={bundle.get('bundle_id')} entries={len(bundle.get('entries', []))} root={bundle.get('bundle_merkle_sha256')} tidbits_merkle={bundle.get('tidbits_merkle_sha256')}\")\n"
        "        return 0\n"
        "    for e in errs:\n"
        "        print(f'VERIFIED_MULTI_FAIL: {e}', file=sys.stderr)\n"
        "    return 1\n"
        "if __name__ == '__main__':\n"
        "    raise SystemExit(main(sys.argv))\n"
    )


EMBEDDED_MULTI_VERIFIER = build_embedded_verifier_source()


def discover_and_dedup(root: Path) -> tuple[list[Path], dict[str, list[str]]]:
    skip = {".git", "__pycache__", ".venv", "venv", "node_modules"}
    candidates: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in sorted(dirnames) if d not in skip]
        for name in sorted(filenames):
            low = name.lower()
            if "pathway" in low and (low.endswith(".jsonl") or low.endswith(".json")):
                candidates.append(Path(dirpath) / name)

    by_sha: dict[str, list[str]] = defaultdict(list)
    unique_files: list[Path] = []
    for fp in candidates:
        try:
            raw = fp.read_bytes()
        except OSError:
            continue
        sha_hex = hashlib.sha256(raw).hexdigest()
        if sha_hex not in by_sha:
            unique_files.append(fp)
        by_sha[sha_hex].append(str(fp))

    return unique_files, dict(by_sha)


def make_entry(label: str, payload_text: str) -> dict[str, Any]:
    raw = payload_text.encode("utf-8")
    b3_hex, sha_hex, b3_basis = dual_hash(raw)
    lines = [ln for ln in payload_text.splitlines() if ln.strip()]
    line_root = merkle_root([hashlib.sha256(ln.encode("utf-8")).hexdigest() for ln in lines])
    tidbits = [t for idx, ln in enumerate(lines) if (t := extract_sad_tidbit(ln, idx)) is not None]
    tidbit_root = merkle_root([t["tidbit_sha256"] for t in tidbits])
    basis_counts = Counter(t["epistemic_basis"] for t in tidbits)

    return {
        "label": label,
        "line_count": len(lines),
        "payload_bytes": len(raw),
        "payload_sha256": sha_hex,
        "payload_blake3_or_fallback": b3_hex,
        "blake3_basis": b3_basis,
        "lines_merkle_sha256": line_root,
        "tidbits_merkle_sha256": tidbit_root,
        "tidbit_count": len(tidbits),
        "epistemic_basis_counts": dict(basis_counts),
        "tidbits_sample": tidbits[:3],
        "payload_text": payload_text,
    }


def assemble_bundle(entries: list[dict[str, Any]]) -> dict[str, Any]:
    verifier_code = build_embedded_verifier_source()
    ver_sha = hashlib.sha256(verifier_code.encode("utf-8")).hexdigest()
    entry_roots = [
        hashlib.sha256(f"{e['payload_sha256']}:{e['lines_merkle_sha256']}".encode("utf-8")).hexdigest()
        for e in entries
    ]
    bundle_root = merkle_root(entry_roots)
    tidbits_root = merkle_root([e["tidbits_merkle_sha256"] for e in entries])

    total_basis: Counter[str] = Counter()
    for e in entries:
        for b_key, cnt in e.get("epistemic_basis_counts", {}).items():
            total_basis[b_key] += int(cnt)

    bundle_id = hashlib.sha256(f"{bundle_root}:{tidbits_root}:{ver_sha}".encode("utf-8")).hexdigest()[:16]
    return {
        "schema": "openroot.multi_pathway_bundle.v2",
        "bundle_id": bundle_id,
        "created_at_epoch": int(time.time()),
        "origin_host": platform.node(),
        "entry_count": len(entries),
        "total_lines": sum(e["line_count"] for e in entries),
        "total_tidbits": sum(e["tidbit_count"] for e in entries),
        "epistemic_basis_summary": dict(total_basis),
        "bundle_merkle_sha256": bundle_root,
        "tidbits_merkle_sha256": tidbits_root,
        "verifier_code_sha256": ver_sha,
        "entries": entries,
        "verifier_code": verifier_code,
    }


def run_embedded_verifier_on_file(bundle_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", build_embedded_verifier_source(), str(bundle_path)],
        capture_output=True,
        text=True,
    )


def run_adversarial_suite(clean_bundle: dict[str, Any]) -> dict[str, bool]:
    results: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="openroot_adv_") as td:
        tdir = Path(td)

        b1 = json.loads(json.dumps(clean_bundle))
        b1["entries"][0]["payload_text"] += '\n{"mutated":true}\n'
        p1 = tdir / "tamper_payload.json"
        p1.write_text(json.dumps(b1), encoding="utf-8")
        results["payload_mutation_rejected"] = run_embedded_verifier_on_file(p1).returncode != 0

        b2 = json.loads(json.dumps(clean_bundle))
        b2["bundle_merkle_sha256"] = "0" * 64
        p2 = tdir / "tamper_merkle.json"
        p2.write_text(json.dumps(b2), encoding="utf-8")
        results["merkle_root_mutation_rejected"] = run_embedded_verifier_on_file(p2).returncode != 0

        b2t = json.loads(json.dumps(clean_bundle))
        b2t["tidbits_merkle_sha256"] = "f" * 64
        p2t = tdir / "tamper_tidbits_merkle.json"
        p2t.write_text(json.dumps(b2t), encoding="utf-8")
        results["tidbits_merkle_mutation_rejected"] = run_embedded_verifier_on_file(p2t).returncode != 0

        b3 = json.loads(json.dumps(clean_bundle))
        b3["verifier_code"] = b3["verifier_code"] + "\n# tampered verifier comment\n"
        p3 = tdir / "tamper_verifier.json"
        p3.write_text(json.dumps(b3), encoding="utf-8")
        results["verifier_code_mutation_rejected"] = run_embedded_verifier_on_file(p3).returncode != 0

        p4 = tdir / "truncated.json"
        p4.write_text(json.dumps(clean_bundle)[:120], encoding="utf-8")
        results["truncated_json_rejected"] = run_embedded_verifier_on_file(p4).returncode != 0

    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Stress-test pathway deduplication, Stage 1 S/A/D tidbit Merkle sealing, and verification."
    )
    parser.add_argument("--root", type=Path, default=Path("/home/jesse/openroot"), help="Workspace root for Stage 0 dedup")
    parser.add_argument("--stress-lines", type=int, default=10000, help="Synthetic pathway lines to seal & recompute")
    parser.add_argument("--bundle-out", type=Path, default=None, help="Optional output path for the sealed stress bundle")
    args = parser.parse_args()

    if args.stress_lines < 1:
        raise ValueError("--stress-lines must be >= 1")

    t_start = time.perf_counter()
    unique_files, groups = discover_and_dedup(args.root)
    dup_groups = {k: v for k, v in groups.items() if len(v) > 1}
    extra_copies = sum(len(v) - 1 for v in dup_groups.values())

    entries: list[dict[str, Any]] = []
    for fp in unique_files:
        try:
            txt = fp.read_text(encoding="utf-8", errors="replace")
            if txt.strip():
                entries.append(make_entry(str(fp), txt))
        except OSError:
            continue

    stress_lines_list = [
        json.dumps(
            {
                "seq": i,
                "source": f"src_{i % 13}",
                "action": "seal_and_route",
                "destination": f"node_{'a15' if i % 2 else 'optiplex3060'}",
                "epistemic_basis": "measured" if i % 2 == 0 else "hypothesis_pending_bench",
                "sad_weight": round((i % 97) / 100.0, 2),
            },
            separators=(",", ":"),
        )
        for i in range(args.stress_lines)
    ]
    entries.append(make_entry(f"synthetic_stress_{args.stress_lines}_lines", "\n".join(stress_lines_list) + "\n"))

    t_seal0 = time.perf_counter()
    bundle = assemble_bundle(entries)
    seal_ms = (time.perf_counter() - t_seal0) * 1000.0

    with tempfile.TemporaryDirectory(prefix="openroot_stress_") as td:
        clean_path = args.bundle_out if args.bundle_out else (Path(td) / "stress_bundle.json")
        clean_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = clean_path.with_suffix(clean_path.suffix + f".tmp.{os.getpid()}")
        tmp_path.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp_path, clean_path)

        t_ver0 = time.perf_counter()
        ver_proc = run_embedded_verifier_on_file(clean_path)
        ver_ms = (time.perf_counter() - t_ver0) * 1000.0

        adv = run_adversarial_suite(bundle)

    total_ms = (time.perf_counter() - t_start) * 1000.0
    total_lines = bundle["total_lines"]
    recompute_rate = (total_lines / (ver_ms / 1000.0)) if ver_ms > 0 else 0.0

    print("OPENROOT PATHWAY STRESS & STAGE-1 TIDBIT REPORT")
    print(f"  Unique pathway files sealed : {len(entries) - 1} (+1 synthetic stress stream of {args.stress_lines} lines)")
    print(f"  Duplicate hash groups       : {len(dup_groups)} ({extra_copies} extra copies detected)")
    print(f"  Total lines / S-A-D tidbits : {total_lines} / {bundle['total_tidbits']}")
    print(f"  Epistemic basis summary     : {bundle['epistemic_basis_summary']}")
    print(f"  Bundle Merkle SHA-256       : {bundle['bundle_merkle_sha256']}")
    print(f"  Tidbits Merkle SHA-256      : {bundle['tidbits_merkle_sha256']}")
    print(f"  Verifier Code SHA-256       : {bundle['verifier_code_sha256']}")
    print(f"  Seal latency                : {seal_ms:.2f} ms")
    print(f"  Embedded recompute/verify   : {ver_ms:.2f} ms ({recompute_rate:,.1f} lines/sec)")
    print(f"  Adversarial tamper checks   : {adv}")
    print(f"  Total end-to-end runtime    : {total_ms:.2f} ms")
    if args.bundle_out:
        print(f"  Saved portable bundle       : {args.bundle_out} ({args.bundle_out.stat().st_size} bytes)")

    if ver_proc.returncode != 0 or not all(adv.values()):
        print(ver_proc.stdout + ver_proc.stderr, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
