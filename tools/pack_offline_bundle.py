#!/usr/bin/env python3
import argparse, hashlib, tarfile
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="distribution/openroot_access_bundle.tar.gz")
    args = ap.parse_args()

    root = Path(".").resolve()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    targets = ["docs/access_portal", "docs/visual_guides", "tools/audio_guide_player_v0.py", "receipts/accessibility_tiers.json"]
    with tarfile.open(out, "w:gz") as tf:
        for t in targets:
            p = root / t
            if p.exists():
                tf.add(p, arcname=t)

    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (out.parent / f"{out.name}.sha256").write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    print(f"Packed {out} sha256={digest[:16]}...")

if __name__ == "__main__":
    main()
