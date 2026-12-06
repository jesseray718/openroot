#!/usr/bin/env python3
"""Single-process SHA-256 chain scanner for workspace files."""

from __future__ import annotations

import hashlib
import json
import os
import sys


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect_files(target_dir: str, max_depth: int | None) -> list[str]:
    norm_root = os.path.normpath(target_dir)
    root_depth = len(norm_root.split(os.sep))
    collected: list[str] = []

    for dirpath, dirnames, filenames in os.walk(norm_root, followlinks=False):
        dirnames.sort()
        norm_cur = os.path.normpath(dirpath)
        cur_depth = len(norm_cur.split(os.sep)) - root_depth
        if max_depth is not None and cur_depth >= max_depth:
            dirnames[:] = []
        for name in sorted(filenames):
            fp = os.path.join(dirpath, name)
            if os.path.isfile(fp) and not os.path.islink(fp):
                collected.append(fp)

    collected.sort(key=lambda p: p.encode("utf-8"))
    return collected


def scan_dir(target_dir: str, out_jsonl: str, max_depth: int | None) -> tuple[int, int, str]:
    prev_hash = sha256_bytes(f"GENESIS:{target_dir}".encode("utf-8"))
    files = collect_files(target_dir, max_depth)

    tmp_path = f"{out_jsonl}.tmp.{os.getpid()}" if out_jsonl else None
    out_fh = open(tmp_path, "w", encoding="utf-8") if tmp_path else sys.stdout

    index = 0
    total_bytes = 0

    try:
        for filepath in files:
            st = os.stat(filepath)
            size_bytes = st.st_size
            mtime_epoch = int(st.st_mtime)

            h = hashlib.sha256()
            lines = 0
            with open(filepath, "rb") as fh:
                while True:
                    chunk = fh.read(65536)
                    if not chunk:
                        break
                    h.update(chunk)
                    lines += chunk.count(b"\n")

            file_sha = h.hexdigest()
            base = os.path.basename(filepath)
            ext_name = base.rsplit(".", 1)[1] if "." in base and not base.startswith(".") else ""

            payload_obj = {
                "seq": index,
                "path": filepath,
                "ext": ext_name,
                "bytes": size_bytes,
                "lines": lines,
                "mtime": mtime_epoch,
                "sha256": file_sha,
                "prev_chain": prev_hash,
            }
            payload = json.dumps(payload_obj, separators=(",", ":"), ensure_ascii=False)
            chain_hash = sha256_bytes(f"{prev_hash}|{payload}".encode("utf-8"))

            record_obj = dict(payload_obj)
            record_obj["chain_hash"] = chain_hash
            out_fh.write(json.dumps(record_obj, separators=(",", ":"), ensure_ascii=False) + "\n")

            prev_hash = chain_hash
            index += 1
            total_bytes += size_bytes
    finally:
        if out_fh is not sys.stdout:
            out_fh.close()

    if tmp_path and out_jsonl:
        os.replace(tmp_path, out_jsonl)

    return index, total_bytes, prev_hash


def main(argv: list[str]) -> int:
    if len(argv) < 2 or len(argv) > 4:
        print("Usage: scan_chain.py <target_dir> <out_jsonl_or_empty> [max_depth]", file=sys.stderr)
        return 2
    target_dir = argv[1]
    out_jsonl = argv[2]
    max_depth = int(argv[3]) if len(argv) == 4 and argv[3] != "" else None
    count, total_bytes, head_chain = scan_dir(target_dir, out_jsonl, max_depth)
    print(f"{count}\t{total_bytes}\t{head_chain}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
