"""Stage 0 - content-hash dedupe, record-only. Deletes nothing."""
from __future__ import annotations
import hashlib, json, os, time
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Tuple, Optional

def file_sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()

def build_manifest(root: Path, skip_dirs: Optional[List[str]] = None) -> Dict[str, Dict]:
    skip = set(skip_dirs or [".git", "__pycache__", ".cache", "node_modules", "venv"])
    root = root.resolve(); out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip]
        for name in filenames:
            p = Path(dirpath) / name
            try:
                st = p.stat()
                out[str(p.relative_to(root))] = {"sha256": file_sha256(p), "size": st.st_size, "mtime": st.st_mtime}
            except (OSError, PermissionError): continue
    return out

def join_manifests(a: Dict[str, Dict], b: Dict[str, Dict], la: str = "a", lb: str = "b") -> Dict:
    by: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    for r, m in a.items(): by[m["sha256"]].append((la, r))
    for r, m in b.items(): by[m["sha256"]].append((lb, r))
    clusters = {h: v for h, v in by.items() if len(v) > 1}
    canonical = {}
    for h, locs in clusters.items():
        s = sorted(locs, key=lambda x: (0 if x[0] == la else 1, x[1]))
        for loc in s[1:]: canonical[f"{loc[0]}:{loc[1]}"] = f"{s[0][0]}:{s[0][1]}"
    return {"cluster_count": len(clusters), "duplicate_paths": sum(len(v) for v in clusters.values()),
            "clusters_cap50": {h: v for h, v in list(clusters.items())[:50]}, "canonical_map": canonical, "basis": "measured"}

def write_receipt(payload: Dict, out_dir: Path, name: str = "stage0_dedupe") -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"{name}_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    p.write_text(json.dumps(payload, indent=2, sort_keys=True)); return p
