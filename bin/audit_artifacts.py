#!/usr/bin/env python3
"""Standalone read-only auditor for Markdown drafts, duplicate hashes, and section gates."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$", re.MULTILINE)
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


@dataclass
class FileDigest:
    path: str
    size_bytes: int
    line_count: int
    sha256: str


@dataclass
class MarkdownAuditReport:
    path: str
    size_bytes: int
    line_count: int
    estimated_tokens: int
    max_tokens_budget: int | None
    exceeded_token_budget: bool
    headings: list[str]
    missing_sections: list[str]
    self_referential_links: list[dict[str, str]]
    trailing_incomplete_line: bool
    reasons: list[str]
    status: str


def sha256_and_lines(filepath: Path) -> tuple[str, int, int]:
    h = hashlib.sha256()
    total_bytes = 0
    line_count = 0
    with filepath.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            total_bytes += len(chunk)
            line_count += chunk.count(b"\n")
            h.update(chunk)
    return h.hexdigest(), total_bytes, line_count


def iter_files(root: Path, extensions: set[str] | None = None) -> Iterable[Path]:
    skip_dirs = {".git", "__pycache__", ".venv", "venv", "node_modules", ".mypy_cache", ".pytest_cache"}
    for entry in sorted(root.rglob("*")):
        if any(part in skip_dirs for part in entry.parts):
            continue
        if not entry.is_file() or entry.is_symlink():
            continue
        if extensions is not None and entry.suffix.lower() not in extensions:
            continue
        yield entry


def collect_duplicates(root: Path) -> dict[str, list[FileDigest]]:
    by_size: dict[int, list[Path]] = defaultdict(list)
    for filepath in iter_files(root):
        by_size[filepath.stat().st_size].append(filepath)

    by_hash: dict[str, list[FileDigest]] = defaultdict(list)
    for size_bytes, paths in by_size.items():
        if len(paths) < 2:
            continue
        for filepath in paths:
            digest_hex, actual_bytes, line_count = sha256_and_lines(filepath)
            digest = FileDigest(
                path=str(filepath),
                size_bytes=actual_bytes,
                line_count=line_count,
                sha256=digest_hex,
            )
            by_hash[digest.sha256].append(digest)

    return {h: items for h, items in by_hash.items() if len(items) > 1}


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def audit_markdown(
    md_path: Path,
    required_sections: list[str],
    max_tokens: int | None = None,
) -> MarkdownAuditReport:
    raw_bytes = md_path.read_bytes()
    text = raw_bytes.decode("utf-8", errors="replace")
    lines = text.splitlines()

    headings: list[str] = []
    normalized_headings: set[str] = set()
    for match in HEADING_RE.finditer(text):
        title = match.group(2).strip()
        headings.append(title)
        normalized_headings.add(title.casefold())

    missing_sections: list[str] = []
    for req in required_sections:
        clean_req = req.strip()
        if not clean_req:
            continue
        if clean_req.casefold() not in normalized_headings:
            missing_sections.append(clean_req)

    self_refs: list[dict[str, str]] = []
    for label, target in LINK_RE.findall(text):
        if label.strip() == target.strip():
            self_refs.append({"label": label.strip(), "target": target.strip()})

    trailing_incomplete = False
    if lines:
        last_line = lines[-1].strip()
        if last_line and not last_line.endswith((".", "!", "?", ":", ";", "`", "|", "---", "***")):
            if not last_line.startswith(("#", "-", "*", ">")):
                trailing_incomplete = True

    est_tokens = estimate_tokens(text)
    exceeded_budget = bool(max_tokens is not None and est_tokens >= max_tokens)

    reasons: list[str] = []
    if exceeded_budget:
        reasons.append(f"token_budget_reached:{est_tokens}/{max_tokens}")
    if missing_sections:
        reasons.append("missing_sections:" + ",".join(missing_sections))
    if trailing_incomplete:
        reasons.append("abrupt_tail_line")

    status = "REJECTED" if reasons else "ACCEPTED"

    return MarkdownAuditReport(
        path=str(md_path),
        size_bytes=len(raw_bytes),
        line_count=len(lines),
        estimated_tokens=est_tokens,
        max_tokens_budget=max_tokens,
        exceeded_token_budget=exceeded_budget,
        headings=headings,
        missing_sections=missing_sections,
        self_referential_links=self_refs,
        trailing_incomplete_line=trailing_incomplete,
        reasons=reasons,
        status=status,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit Markdown drafts and find duplicate files by SHA-256."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    md_cmd = sub.add_parser("md", help="Audit a Markdown file against required headings and token budget.")
    md_cmd.add_argument("file", type=Path, help="Path to Markdown file")
    md_cmd.add_argument(
        "--require-section",
        action="append",
        default=[],
        help="Required section heading text (repeatable)",
    )
    md_cmd.add_argument(
        "--max-tokens",
        type=int,
        default=None,
        help="Optional estimated token cap to flag near/at-limit truncation",
    )
    md_cmd.add_argument("--json", action="store_true", help="Emit machine-readable JSON")

    dup_cmd = sub.add_parser("dupes", help="Find files with identical SHA-256 hashes under a directory.")
    dup_cmd.add_argument("directory", type=Path, help="Root directory to scan")
    dup_cmd.add_argument("--json", action="store_true", help="Emit machine-readable JSON")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "md":
        if not args.file.is_file():
            print(f"File not found: {args.file}", file=sys.stderr)
            return 1
        report = audit_markdown(args.file, args.require_section, args.max_tokens)
        if args.json:
            print(json.dumps(asdict(report), indent=2))
        else:
            print(f"STATUS: {report.status} ({report.path})")
            print(f"BYTES: {report.size_bytes} | LINES: {report.line_count} | EST_TOKENS: {report.estimated_tokens}")
            print(f"HEADINGS ({len(report.headings)}): {', '.join(report.headings) or '(none)'}")
            if report.missing_sections:
                print(f"MISSING_SECTIONS: {', '.join(report.missing_sections)}")
            if report.self_referential_links:
                print(f"SELF_REF_LINKS: {len(report.self_referential_links)}")
            if report.reasons:
                print(f"REASONS: {'; '.join(report.reasons)}")
        return 0 if report.status == "ACCEPTED" else 2

    if args.command == "dupes":
        if not args.directory.is_dir():
            print(f"Directory not found: {args.directory}", file=sys.stderr)
            return 1
        dupes = collect_duplicates(args.directory)
        if args.json:
            serializable = {
                digest: [asdict(item) for item in items]
                for digest, items in dupes.items()
            }
            print(json.dumps(serializable, indent=2))
        else:
            total_extra = sum(len(v) - 1 for v in dupes.values())
            print(f"DUPLICATE_GROUPS: {len(dupes)} | EXTRA_COPIES: {total_extra}")
            for digest, items in dupes.items():
                print(f"  SHA256 {digest[:16]}... ({len(items)} copies, {items[0].size_bytes} bytes each)")
                for item in items:
                    print(f"    - {item.path}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
