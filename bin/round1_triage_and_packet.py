#!/usr/bin/env python3
"""
Round-1 Friction Triage & Pre-Packeted AI Handoff Bot.
1. Observes live system & state friction fast.
2. Applies safe, non-destructive Round-1 hygiene/readiness fixes (optional --apply-safe).
3. Emits a high-signal handoff packet (JSON + Markdown) so downstream AI/specialist
   stages skip ground-level recompute and build superlinearly on prior facts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blake2b_256_hex(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=32).hexdigest()


def load_json_if_exists(path: Path) -> Dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_telemetry() -> Dict[str, Any]:
    load_1m = 0.0
    try:
        load_1m = float(Path("/proc/loadavg").read_text(encoding="utf-8").split()[0])
    except OSError:
        pass

    mem_total_kb = 0.0
    mem_avail_kb = 0.0
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                mem_total_kb = float(line.split()[1])
            elif line.startswith("MemAvailable:"):
                mem_avail_kb = float(line.split()[1])
    except OSError:
        pass

    usage = shutil.disk_usage(Path.home())
    mem_avail_mb = round(mem_avail_kb / 1024.0, 1) if mem_avail_kb else None
    mem_ratio = round(mem_avail_kb / mem_total_kb, 4) if mem_total_kb > 0 else None
    disk_free_gb = round(usage.free / (1024**3), 2)
    disk_used_pct = round((usage.used / usage.total) * 100.0, 1) if usage.total > 0 else None

    return {
        "load_1m": round(load_1m, 3),
        "mem_avail_mb": mem_avail_mb,
        "mem_ratio": mem_ratio,
        "disk_free_gb": disk_free_gb,
        "disk_used_pct": disk_used_pct,
    }


def detect_friction_and_round1(home: Path, te: Dict[str, Any], apply_safe: bool) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    openroot = home / "openroot"

    # 1. Low memory / tight disk headroom (especially on A15)
    if te.get("mem_avail_mb") is not None and te["mem_avail_mb"] < 1200:
        findings.append({
            "id": "F01_LOW_MEM_HEADROOM",
            "severity": "medium",
            "observed": f"MemAvailable={te['mem_avail_mb']}MB (ratio={te.get('mem_ratio')})",
            "round1_fix": "Keep heavy model/FTS5 scans on optiplex3060; run light JSON/pulse loops on A15.",
            "free_assistance": "Offload large archives via a15_offload_verified_v1.sh and verify sha256 before --delete.",
            "applied": False,
        })

    if te.get("disk_used_pct") is not None and te["disk_used_pct"] >= 90.0:
        findings.append({
            "id": "F02_HIGH_DISK_USAGE",
            "severity": "high",
            "observed": f"Disk used {te['disk_used_pct']}% ({te['disk_free_gb']}GB free)",
            "round1_fix": "Audit large archives/dumps/quarantine in ~ and ~/openroot before generating new snapshots.",
            "free_assistance": "Run: du -sh ~/* ~/openroot/* 2>/dev/null | sort -h | tail -12",
            "applied": False,
        })

    # 2. Missing workareas/agape_pods directory seen in a15_edge_loop.py
    edge_dir = openroot / "workareas/agape_pods"
    if openroot.exists() and not edge_dir.exists():
        applied = False
        if apply_safe:
            edge_dir.mkdir(parents=True, exist_ok=True)
            applied = True
        findings.append({
            "id": "F03_MISSING_EDGE_HEARTBEAT_DIR",
            "severity": "low",
            "observed": f"Missing {edge_dir}",
            "round1_fix": "Ensure workareas/agape_pods exists before starting edge heartbeat loops.",
            "free_assistance": f"mkdir -p '{edge_dir}'",
            "applied": applied,
        })

    # 3. Stray shell/flag artifacts in $HOME
    stray_names = {
        "EOF", "PY", "echo", "grep", "try:", "-o", "-L",
        "--connect-timeout", "--max-time", "jesse@100.122.169.43", "jesse@00.22.69.43",
    }
    present_strays = [p.name for p in home.iterdir() if p.is_file() and p.name in stray_names]
    if present_strays:
        findings.append({
            "id": "F04_STRAY_SHELL_ARTIFACTS",
            "severity": "low",
            "observed": f"Found {len(present_strays)} stray files in {home}: {', '.join(sorted(present_strays)[:8])}",
            "round1_fix": "Park stray files into a dated quarantine folder rather than leaving them in $HOME.",
            "free_assistance": "Run park_strays_v1.sh in MODE=dry first, then inspect before MODE=live.",
            "applied": False,
        })

    # 4. Stale or missing pulse / coherence / yield state
    coh_state = load_json_if_exists(openroot / "state/coherence/latest_coherence.json")
    yld_state = load_json_if_exists(openroot / "state/permaculture/latest_yield.json")
    if coh_state is None and yld_state is None:
        findings.append({
            "id": "F05_COLD_STATE_CACHE",
            "severity": "low",
            "observed": "No local latest_coherence.json or latest_yield.json found yet",
            "round1_fix": "Seed initial coherence and permaculture state files for fast downstream reads.",
            "free_assistance": "Run agape_coherence_engine.py and agape_permaculture_repeater.py --cycles 1.",
            "applied": False,
        })

    return findings


def build_handoff_packet(
    node_id: str,
    goal: str,
    te: Dict[str, Any],
    findings: List[Dict[str, Any]],
    state_dir: Path,
    prior_runs: int,
) -> Dict[str, Any]:
    home = Path.home()
    openroot = home / "openroot"

    coh = load_json_if_exists(openroot / "state/coherence/latest_coherence.json")
    yld = load_json_if_exists(openroot / "state/permaculture/latest_yield.json")
    opt_pulse = load_json_if_exists(openroot / "state/optiplex_pulse.json")
    opt_yield = load_json_if_exists(openroot / "state/optiplex_yield.json")

    precomputed_facts = {
        "node_id": node_id,
        "telemetry": te,
        "coherence_score": coh.get("coherence_score") if coh else None,
        "agape_index": yld.get("agape_index") if yld else None,
        "peer_optiplex_pulse": opt_pulse,
        "peer_optiplex_yield": opt_yield,
        "superlinear_compounding_factor": round(1.0 + min(2.0, prior_runs * 0.15), 3),
    }

    # Specialized AI assignments pre-loaded with packet facts (skip ground-level discovery)
    specialist_assignments = [
        {
            "specialist": "systems_architect",
            "focus": "Cohesion & Latency Optimization",
            "skip_recompute": ["node_telemetry", "existing_state_paths", "round1_findings"],
            "task": f"Using precomputed_facts and round1_findings for goal '{goal}', propose the highest-leverage next script or sync refinement with exact file paths and rollback safety.",
        },
        {
            "specialist": "grounding_auditor",
            "focus": "Evidence, Hashes & Claim Discipline",
            "skip_recompute": ["hash_algorithm_policy", "observed_metrics"],
            "task": "Verify any claims against measured values only, label blake2b-256 honestly, and flag unverified assumptions.",
        },
    ]

    ts = utc_now()
    packet_core = {
        "ts_utc": ts,
        "node_id": node_id,
        "goal": goal,
        "prior_packet_runs": prior_runs,
        "round1_findings": findings,
        "precomputed_facts": precomputed_facts,
        "specialist_assignments": specialist_assignments,
        "basis": "measured",
        "algo": "blake2b-256",
    }
    packet_core["packet_hash"] = blake2b_256_hex(json.dumps(packet_core, sort_keys=True))

    # Write JSON packet
    pkt_json = state_dir / "handoff_packet.json"
    tmp_json = pkt_json.with_suffix(".tmp")
    tmp_json.write_text(json.dumps(packet_core, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_json, pkt_json)

    # Write ready-to-paste Markdown brief for any AI/model stage
    md_lines = [
        f"# Pre-Packeted AI Handoff ({node_id} @ {ts})",
        f"- **Goal:** {goal}",
        f"- **Compounding Multiplier:** {precomputed_facts['superlinear_compounding_factor']}x (prior packets: {prior_runs})",
        f"- **Packet Hash (blake2b-256):** `{packet_core['packet_hash']}`",
        "",
        "## Precomputed Telemetry & State (Do Not Re-Probe)",
        f"- Load (1m): `{te.get('load_1m')}` | MemAvailable: `{te.get('mem_avail_mb')} MB` | Disk Free: `{te.get('disk_free_gb')} GB` ({te.get('disk_used_pct')}% used)",
        f"- Local Coherence Score: `{precomputed_facts['coherence_score']}` | Local Agape Index: `{precomputed_facts['agape_index']}`",
        "",
        "## Round-1 Friction & Free Baseline Solutions",
    ]
    if not findings:
        md_lines.append("- No immediate friction thresholds triggered; system headroom nominal.")
    else:
        for f in findings:
            md_lines.append(
                f"- **{f['id']}** [{f['severity']}]: {f['observed']} -> *Round-1 Fix:* {f['round1_fix']} | *Free Aid:* `{f['free_assistance']}`"
            )

    md_lines.extend([
        "",
        "## Specialized AI Tasks (Start From Packet Above)",
    ])
    for s in specialist_assignments:
        md_lines.append(f"- **{s['specialist']} ({s['focus']}):** {s['task']}")

    pkt_md = state_dir / "handoff_prompt.md"
    tmp_md = pkt_md.with_suffix(".tmp")
    tmp_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    os.replace(tmp_md, pkt_md)

    # Append to packet ledger
    ledger = state_dir / "packet_ledger.jsonl"
    with open(ledger, "a", encoding="utf-8") as lf:
        lf.write(json.dumps({
            "ts_utc": ts,
            "node_id": node_id,
            "goal": goal,
            "findings_count": len(findings),
            "compounding_factor": precomputed_facts["superlinear_compounding_factor"],
            "packet_hash": packet_core["packet_hash"],
        }) + "\n")

    return {
        "packet_json": str(pkt_json),
        "packet_md": str(pkt_md),
        "packet_hash": packet_core["packet_hash"],
        "findings_count": len(findings),
        "compounding_factor": precomputed_facts["superlinear_compounding_factor"],
    }


def main() -> int:
    t0 = time.perf_counter()
    p = argparse.ArgumentParser(description="Round-1 Friction Triage & Pre-Packeted AI Handoff Bot")
    p.add_argument("--node-id", default=os.uname().nodename if hasattr(os, "uname") else "node")
    p.add_argument(
        "--goal",
        default="Keep A15 edge and OptiPlex 3060 in fast, low-overhead, grounded cohesion",
    )
    p.add_argument("--apply-safe", action="store_true", help="Apply safe non-destructive Round-1 fixes")
    p.add_argument(
        "--state-dir",
        type=Path,
        default=Path.home() / "openroot" / "state" / "handoff",
    )
    args = p.parse_args()

    args.state_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = args.state_dir / "packet_ledger.jsonl"
    prior_runs = 0
    if ledger_path.exists():
        prior_runs = sum(1 for ln in ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip())

    te = read_telemetry()
    findings = detect_friction_and_round1(Path.home(), te, apply_safe=args.apply_safe)
    pkt_meta = build_handoff_packet(args.node_id, args.goal, te, findings, args.state_dir, prior_runs)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    out = {
        "ts_utc": utc_now(),
        "node_id": args.node_id,
        "elapsed_ms": elapsed_ms,
        "telemetry": te,
        "round1_findings": findings,
        "handoff": pkt_meta,
    }
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
