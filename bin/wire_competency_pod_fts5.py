#!/usr/bin/env python3
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

DOSSIER_SCRIPT = Path.home() / "openroot/bin/fts5_bm25_dossier.py"
POD_ROOT = Path.home() / "openroot/state/competency_pod"
SAMPLE_OUT = Path("/tmp/competency_pod_dossier.json")


def patch_roots(script_path: Path) -> bool:
    if not script_path.exists():
        return False
    src = script_path.read_text(encoding="utf-8")
    target = 'Path.home() / ".local/state/openroot-fulltext-v2"'
    addition = f'{target},\n        Path.home() / "openroot/state/competency_pod"'
    if 'openroot/state/competency_pod' in src or target not in src:
        return False
    updated = src.replace(target, addition, 1)
    tmp = script_path.with_suffix(".tmp")
    tmp.write_text(updated, encoding="utf-8")
    tmp.chmod(0o755)
    tmp.replace(script_path)
    return True


def check_endpoints() -> dict:
    urls = [
        "http://127.0.0.1:8080/health",
        "http://127.0.0.1:8012/health",
        "http://127.0.0.1:11434/api/tags",
    ]
    status = {}
    for u in urls:
        try:
            with urllib.request.urlopen(u, timeout=2) as resp:
                status[u] = f"UP ({resp.status})"
        except Exception as exc:
            status[u] = f"DOWN ({exc})"
    return status


def main() -> int:
    q = " ".join(sys.argv[1:]).strip() or (
        "How do open-cell aerated GFRC, wet labyrinth thermal siphon, and FTS5 cells work?"
    )
    patched = patch_roots(DOSSIER_SCRIPT)

    sys.path.insert(0, str(DOSSIER_SCRIPT.parent))
    import fts5_bm25_dossier as d  # type: ignore

    roots = [
        Path.home() / "pods",
        Path.home() / "openroot/pods",
        Path.home() / ".local/state/openroot-fulltext-v2",
        POD_ROOT,
    ]
    dossier = d.build_pruned_dossier(q, roots)
    SAMPLE_OUT.write_text(json.dumps(dossier, indent=2) + "\n", encoding="utf-8")

    pod_db = POD_ROOT / "aerocement_commons_v1.sqlite"
    pod_cells = 0
    if pod_db.exists():
        con = sqlite3.connect(f"file:{pod_db}?mode=ro", uri=True, timeout=2)
        try:
            pod_cells = con.execute("SELECT COUNT(*) FROM cells").fetchone()[0]
        finally:
            con.close()

    print(
        json.dumps(
            {
                "ok": True,
                "patched_fts5_bm25_dossier": patched,
                "competency_pod_cells": pod_cells,
                "fts5_pods_scanned": dossier.get("fts5_pods_scanned"),
                "raw_hits": dossier.get("raw_hits"),
                "pruned_count": dossier.get("pruned_count"),
                "elapsed_ms": dossier.get("elapsed_ms"),
                "sample_out": str(SAMPLE_OUT),
                "endpoints": check_endpoints(),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
