#!/usr/bin/env python3
"""
Max-Leverage Minimal-Cost Fast Loop.
Reuses cached state and /proc telemetry in milliseconds to pick the highest-ROI
next action, preserve node coherence/reciprocity, and emit a compact receipt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blake2b_256_hex(raw: str) -> str:
    return hashlib.blake2b(raw.encode("utf-8"), digest_size=32).hexdigest()


def atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path) -> Dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_sys_fast() -> Dict[str, Any]:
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

    mem_avail_mb = round(mem_avail_kb / 1024.0, 1) if mem_avail_kb else None
    mem_ratio = round(mem_avail_kb / mem_total_kb, 4) if mem_total_kb > 0 else None
    return {
        "load_1m": round(load_1m, 3),
        "mem_avail_mb": mem_avail_mb,
        "mem_ratio": mem_ratio,
    }


def pick_highest_roi_action(node_id: str, sys_info: Dict[str, Any], home: Path) -> Dict[str, str]:
    openroot = home / "openroot"
    mem_mb = sys_info.get("mem_avail_mb")
    coh_exists = (openroot / "state/coherence/latest_coherence.json").exists()
    yld_exists = (openroot / "state/permaculture/latest_yield.json").exists()
    opt_coh_exists = (home / "openroot/state/optiplex_coherence.json").exists()

    if not coh_exists:
        return {
            "id": "seed_coherence",
            "cmd": f"python3 ~/openroot/bin/agape_coherence_engine.py --node-id {node_id}",
            "why": "Seed local coherence snapshot with zero heavy compute",
        }
    if not yld_exists:
        return {
            "id": "seed_permaculture_cycle",
            "cmd": f"python3 ~/openroot/bin/agape_permaculture_repeater.py --node-id {node_id} --interval 0.5 --cycles 1",
            "why": "Seed one 12-principle Agape yield cycle",
        }
    if node_id == "localhost" and (mem_mb is not None and mem_mb < 1000):
        return {
            "id": "offload_heavy_to_optiplex",
            "cmd": "bash ~/bin/a15_cohesion_sync.sh && ~/bin/node_synergy_view.sh",
            "why": "Keep A15 memory light while pulling fresh OptiPlex telemetry/pods/yield",
        }
    if node_id == "localhost" and not opt_coh_exists:
        return {
            "id": "sync_optiplex_coherence",
            "cmd": "bash ~/bin/a15_cohesion_sync.sh",
            "why": "Pull latest OptiPlex coherence + yield snapshots for dual-node alignment",
        }
    return {
        "id": "packet_handoff_ready",
        "cmd": f"python3 ~/openroot/bin/round1_triage_and_packet.py --node-id {node_id}",
        "why": "Refresh pre-packeted context so downstream AI skips cold recompute",
    }


class MaxLeverageRunner:
    def __init__(self, state_dir: Path, node_id: str) -> None:
        self.state_dir = state_dir
        self.node_id = node_id
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.latest_path = self.state_dir / "latest_leverage.json"
        self.ledger_path = self.state_dir / "max_leverage_ledger.jsonl"
        self.stop = False

    def handle_sig(self, _signum: int, _frame: Any) -> None:
        self.stop = True

    def step(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        home = Path.home()
        sys_info = read_sys_fast()
        action = pick_highest_roi_action(self.node_id, sys_info, home)

        coh = read_json(home / "openroot/state/coherence/latest_coherence.json")
        yld = read_json(home / "openroot/state/permaculture/latest_yield.json")

        prev_hash = None
        if self.ledger_path.exists():
            try:
                lines = [ln for ln in self.ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
                if lines:
                    prev_hash = json.loads(lines[-1]).get("ph")
            except (OSError, ValueError):
                prev_hash = None

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        rec: Dict[str, Any] = {
            "ts_utc": utc_now(),
            "node_id": self.node_id,
            "telemetry": sys_info,
            "coherence_score": coh.get("coherence_score") if coh else None,
            "agape_index": yld.get("agape_index") if yld else None,
            "next_action": action,
            "elapsed_ms": elapsed_ms,
            "basis": "measured",
            "algo": "blake2b-256",
            "prev": prev_hash,
        }
        rec["ph"] = blake2b_256_hex(json.dumps({k: v for k, v in rec.items() if k != "ph"}, sort_keys=True))

        with open(self.ledger_path, "a", encoding="utf-8") as lf:
            lf.write(json.dumps(rec) + "\n")
        atomic_write_json(self.latest_path, rec)
        return rec

    def run(self, loop: bool, interval: float) -> None:
        signal.signal(signal.SIGINT, self.handle_sig)
        signal.signal(signal.SIGTERM, self.handle_sig)
        while not self.stop:
            rec = self.step()
            print(json.dumps(rec), flush=True)
            if not loop:
                break
            slept = 0.0
            while not self.stop and slept < interval:
                chunk = min(0.5, interval - slept)
                time.sleep(chunk)
                slept += chunk


def main() -> int:
    p = argparse.ArgumentParser(description="Max-Leverage Minimal-Cost Fast Loop")
    p.add_argument("--node-id", default=os.uname().nodename if hasattr(os, "uname") else "node")
    p.add_argument("--loop", action="store_true", help="Run continuously until interrupted")
    p.add_argument("--interval", type=float, default=60.0, help="Seconds between loop ticks")
    p.add_argument(
        "--state-dir",
        type=Path,
        default=Path.home() / "openroot" / "state" / "max_leverage",
    )
    args = p.parse_args()
    runner = MaxLeverageRunner(state_dir=args.state_dir, node_id=args.node_id)
    runner.run(loop=args.loop, interval=max(0.5, args.interval))
    return 0



def _append_leverage_receipt(ledger_path: Path, summary: dict) -> str:
    import hashlib, json
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    prev_hash = None
    if ledger_path.exists():
        lines = [ln for ln in ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            try:
                prev_hash = json.loads(lines[-1]).get("ph")
            except Exception:
                prev_hash = None
    rec = {**summary, "type": "max_leverage_pass", "prev": prev_hash, "algo": "blake2b-256"}
    payload = json.dumps({k: v for k, v in rec.items() if k != "ph"}, sort_keys=True).encode("utf-8")
    rec["ph"] = hashlib.blake2b(payload, digest_size=32).hexdigest()
    with open(ledger_path, "a", encoding="utf-8") as f:
        _append_leverage_receipt(Path.home() / "openroot/state/max_leverage/max_leverage_ledger.jsonl", dict(rec) if isinstance(rec, dict) else {"summary_str": str(rec)})
        f.write(json.dumps(rec) + "\n")
    return rec["ph"]

if __name__ == "__main__":
    sys.exit(main())

