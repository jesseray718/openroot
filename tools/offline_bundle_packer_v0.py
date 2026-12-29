#!/usr/bin/env python3
"""offline_bundle_packer_v0.py - Package access portal + diagrams into <50MB tar.gz archive.

Target deployment scenario: zero-connectivity environments pre-loaded SD cards community distribution model.
Creates single archive containing all assets needed for fully offline operation after extraction.

Usage:
    python3 offline_bundle_packer_v0.py build          # Create bundle from current repo state
    python3 offline_bundle_packer_v0.py verify         # Verify extracted bundle integrity  
    python3 offline_bundle_packer_v0.py list           # Show available bundles with sizes
"""
import os, sys, tarfile, hashlib, shutil, json
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.resolve()
DIST_DIR = REPO_ROOT / "distribution"
os.makedirs(DIST_DIR, exist_ok=True)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def build_bundle():
    """Package HTML portal + SVG diagrams + audio player into compressed archive."""
    print("BUILDING OFFLINE ACCESS BUNDLE")
    
    components = [
        ("docs/access_portal/index.html", "index.html"),
        ("docs/visual_guides/material_sorting_chart.svg", "material_sorting_chart.svg"),
        ("docs/visual_guides/base_layout_top_view.svg", "base_layout_top_view.svg"),
        ("docs/visual_guides/consistency_check_photo_placeholder.svg", "consistency_check_photo_placeholder.svg"),
        ("tools/audio_guide_player_v0.py", "audio_guide_player_v0.py"),
    ]
    
    staging_dir = DIST_DIR / ("bundle_staging_" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"))
    staging_dir.mkdir(parents=True)
    
    included_files = []
    total_size_bytes = 0
    
    for src_path, dest_name in components:
        full_src = REPO_ROOT / src_path
        if not full_src.exists():
            print("WARNING: Skipping missing component: " + str(src_path))
            continue
        
        dest_path = staging_dir / dest_name
        shutil.copy2(full_src, dest_path)
        
        size = dest_path.stat().st_size
        total_size_bytes += size
        included_files.append({"name": dest_name, "source": str(src_path), "size_bytes": size})
        print("  Included: " + dest_name + " (" + str(size // 1024) + " KB)")
    
    # Add README explaining contents
    timestamp = datetime.now(timezone.utc).isoformat()
    actual_mb = total_size_bytes / (1024 * 1024)
    readme_content = """OFFLINE ACCESS BUNDLE — OPENROOT META-MESH ECOSYSTEM

This archive contains all assets needed for fully offline operation of the voice-guided appropriate technology construction instruction system. Extract and run locally without any network connectivity required.

CONTENTS:
- index.html: Self-contained web portal with embedded guide data (no external fetches needed)
- *.svg: Visual assembly diagrams transcending language barriers via universal symbols
- audio_guide_player_v0.py: Multi-backend TTS script for spoken construction guidance

USAGE AFTER EXTRACTION:
1. Open index.html in any modern browser (Chrome/Firefox/Safari/Edge)
2. Tap large buttons to navigate through step-by-step build instructions
3. Audio plays automatically when entering new steps (Web Speech API integration)
4. All diagrams displayed inline without requiring server hosting

SIZE TARGET: *** | ACTUAL SIZE: {actual:.1f} MB
BUILD TIMESTAMP: {ts}
INCLUDED FILES COUNT: ***

NO DEPENDENCIES BEYOND STANDARD BROWSER RUNTIME REQUIRED.
""".format(actual=actual_mb, ts=timestamp, num_files=len(included_files))
    
    with open(staging_dir / "README.txt", 'w') as rf:
        rf.write(readme_content)
    
    # Create tar.gz bundle
    bundle_ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bundle_name = "openroot_access_bundle_" + bundle_ts + ".tar.gz"
    bundle_path = DIST_DIR / bundle_name
    
    with tarfile.open(bundle_path, "w:gz") as tar:
        tar.add(str(staging_dir), arcname=".")
    
    bundle_size = bundle_path.stat().st_size
    bundle_sha = file_sha256(bundle_path)
    
    # Write checksum sidecar
    checksum_file = DIST_DIR / (bundle_name + ".sha256")
    with open(checksum_file, 'w') as cf:
        cf.write(bundle_sha + "  " + bundle_name + "\n")
    
    # Cleanup staging
    shutil.rmtree(staging_dir)
    
    print("\nBUNDLE CREATED SUCCESSFULLY")
    print("Name: " + bundle_name)
    print("Size: " + str(bundle_size // 1024) + " KB (" + str(round(bundle_size/(1024*1024), 2)) + " MB)")
    print("SHA256: " + bundle_sha[:32] + "...")
    print("Checksum file: " + str(checksum_file.name))
    print("\nDeploy by copying " + bundle_name + " to target device extracting running local web server or direct browser open.")
    
    return True


def verify_bundle(bundle_path=None):
    """Verify integrity of existing bundle against recorded checksum."""
    if bundle_path is None:
        bundles = sorted([f for f in os.listdir(DIST_DIR) if f.startswith('openroot_access_bundle_') and f.endswith('.tar.gz')])
        if not bundles:
            print("No bundles found in distribution directory.")
            return False
        bundle_path = DIST_DIR / bundles[-1]
    else:
        bundle_path = Path(bundle_path)
    
    if not bundle_path.exists():
        print("ERROR: Bundle not found: " + str(bundle_path))
        return False
    
    checksum_path = Path(str(bundle_path) + ".sha256")
    if not checksum_path.exists():
        print("WARNING: No checksum file found for " + bundle_path.name + ". Cannot verify integrity.")
        return False
    
    expected_sha = checksum_path.read_text().split()[0]
    actual_sha = file_sha256(bundle_path)
    
    if actual_sha == expected_sha:
        print("VERIFIED: " + bundle_path.name)
        print("SHA256 matches recorded checksum: " + bundle_sha[:32] + "...")
        return True
    else:
        print("FAILED VERIFICATION")
        print("Expected: " + expected_sha[:32] + "...")
        print("Actual:   " + actual_sha[:32] + "...")
        return False


def list_bundles():
    """Show available bundles with metadata."""
    bundles = sorted([f for f in os.listdir(DIST_DIR) if f.startswith('openroot_access_bundle_') and f.endswith('.tar.gz')])
    
    if not bundles:
        print("No bundles available yet. Run 'build' first.")
        return
    
    print("\nAVAILABLE OFFLINE BUNDLES:\n")
    for bn in bundles:
        bp = DIST_DIR / bn
        size_kb = bp.stat().st_size / 1024
        has_checksum = (DIST_DIR / (bn + ".sha256")).exists()
        ts_match = bn.replace("openroot_access_bundle_", "").replace(".tar.gz", "")
        readable_ts = ts_match.replace("_", "T").replace("T", " at ")[:-7] + " UTC"
        
        status_icon = "[OK]" if has_checksum else "[?]"
        print(status_icon + " " + bn)
        print("     Size: " + str(int(size_kb)) + " KB | Created: " + readable_ts)
        if has_checksum:
            cs_line = (DIST_DIR / (bn + ".sha256")).read_text().strip()
            print("     SHA256: " + cs_line[:40] + "...")
        print()


if __name__ == "__main__":
    args = sys.argv[1:]
    
    if not args or "--help" in args or "-h" in args:
        print(__doc__)
        sys.exit(0)
    
    cmd_map = {
        "build": lambda: build_bundle(),
        "verify": lambda: verify_bundle(args[1] if len(args) > 1 else None),
        "list": lambda: list_bundles()
    }
    
    if args[0] in cmd_map:
        success = cmd_map[args[0]]()
        sys.exit(0 if success else 1)
    else:
        print("Unknown command: " + str(args[0]))
        print("Available commands: build / verify / list")
        sys.exit(1)