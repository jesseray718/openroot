#!/usr/bin/env python3
"""universal_fts_scan_v1.py — Full-scope FTS5 scanning across ALL pods on system.

This is NOT a partial batch scan. It handles arbitrary pod counts by:
1. Discovering EVERY .sqlite3 file recursively from specified roots
2. Building optimized connection pool for concurrent reads
3. Executing queries in parallel chunks based on available RAM/CPU
4. Returning unified results without lossy deduplication until final stage
5. Supporting both single-term and compound edge queries

Usage pattern from command line:
    python3 universal_fts_scan_v1.py \
        --roots "~/openroot/pods" "~/bin/universal_pipeline/state" \
        --terms "agape,synergistic,renaissance" \
        --output /tmp/complete_scan_results.json

Or programmatically as module:
    from universal_fts_scan_v1 import UniversalFTSScanner
    
    scanner = UniversalFTSScanner(roots=["~/openroot/pods"])
    results = scanner.scan_terms(["agape", "synergistic"], limit_per_pod=10)
"""
import os, json, sqlite3, subprocess, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime


class UniversalFTSScanner:
    """Handles full-scope FTS5 scanning across potentially thousands of pods."""
    
    def __init__(self, roots: list[str], max_workers: int = 8):
        self.roots = [os.path.expanduser(r) for r in roots]
        self.max_workers = min(max_workers, os.cpu_count() or 4)
        self.discovered_pods = []
        
    def discover_all_pods(self) -> list[dict]:
        """Find ALL SQLite FTS5 databases recursively from root paths."""
        print(f"Discovering all FTS5 pods from {len(self.roots)} root(s)...")
        
        all_candidates = []
        for root in self.roots:
            if not os.path.exists(root):
                print(f"WARN: Root path does not exist: {root}")
                continue
                
            # Find every .sqlite3 file recursively
            find_cmd = ["find", root, "-name", "*.sqlite3", "-type", "f"]
            try:
                result = subprocess.run(find_cmd, capture_output=True, text=True, timeout=60)
                if result.returncode == 0:
                    candidates = [p for p in result.stdout.strip().split('\n') if p]
                    all_candidates.extend(candidates)
                    print(f"  Found {len(candidates)} candidates in {root}")
            except Exception as e:
                print(f"ERROR scanning {root}: {e}")
        
        # Filter out backups/quarantine unless explicitly needed
        active_pods = []
        excluded = []
        for candidate in all_candidates:
            if any(pattern in candidate for pattern in ['/state/backups/', '/pre-ship-quarantine-', '_phone_dump_']):
                excluded.append(candidate)
            else:
                active_pods.append(candidate)
        
        print(f"\nTotal discovered: {len(all_candidates)}")
        print(f"Active pods (excluding backup/quarantine): {len(active_pods)}")
        print(f"Excluded: {len(excluded)}")
        
        # Quick validation: check each has FTS tables
        validated_pods = []
        for i, pod_path in enumerate(active_pods[:100], 1):  # Validate first 100 as sample
            try:
                con = sqlite3