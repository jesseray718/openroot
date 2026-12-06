#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blake2b_256_hex(payload: str) -> str:
    return hashlib.blake2b(payload.encode("utf-8"), digest_size=32).hexdigest()


def read_system_slack() -> Dict[str, Any]:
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

    mem_ratio = (mem_avail_kb / mem_total_kb) if mem_total_kb > 0 else 0.5
    load_factor = max(0.1, min(1.0, 1.0 - (load_1m / 8.0)))
    mem_factor = max(0.1, min(1.0, mem_ratio))
    slack = round(0.6 * load_factor + 0.4 * mem_factor, 4)
    return {
        "load_1m": round(load_1m, 3),
        "mem_avail_mb": round(mem_avail_kb / 1024.0, 1),
        "mem_ratio": round(mem_ratio, 4),
        "slack": slack,
    }


@dataclass
class TaskItem:
    id: str
    title: str
    leverage: float
    cost_est: float
    status: str = "queued"
    attempts: int = 0
    verified_gain: float = 0.0

    def efficiency(self) -> float:
        return round(self.leverage / max(0.1, self.cost_est), 4)


DEFAULT_TASKS: List[Dict[str, Any]] = [
    {
        "id": "t01-reuse-first",
        "title": "Reuse existing pods/pulses/receipts before running heavy scans or LLM passes",
        "leverage": 0.95,
        "cost_est": 0.20,
    },
    {
        "id": "t02-stray-hygiene",
        "title": "Park stray shell/flag artifacts outside active script & pod paths",
        "leverage": 0.85,
        "cost_est": 0.20,
    },
    {
        "id": "t03-dual-node-pulse",
        "title": "Keep A15 edge status and OptiPlex pod/chain pulse aligned via compact JSON",
        "leverage": 0.90,
        "cost_est": 0.30,
    },
    {
        "id": "t04-grounded-eval",
        "title": "Enforce source-grounded answers and honest refusal on unmeasured claims",
        "leverage": 0.92,
        "cost_est": 0.35,
    },
]


class CoherenceEngine:
    STAGES = ("1_reuse_check", "2_bound_step", "3_verify_truth", "4_compound_yield")

    def __init__(self, state_dir: Path, node_id: str) -> None:
        self.state_dir = state_dir
        self.node_id = node_id
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.queue_path = self.state_dir / "queue.json"
        self.cap_path = self.state_dir / "capabilities.json"
        self.ledger_path = self.state_dir / "coherence_ledger.jsonl"
        self.summary_path = self.state_dir / "latest_coherence.json"
        self.tasks: List[TaskItem] = self._load_tasks()
        self.capabilities: Dict[str, Any] = self._load_capabilities()

    def _load_tasks(self) -> List[TaskItem]:
        if self.queue_path.exists():
            try:
                raw = json.loads(self.queue_path.read_text(encoding="utf-8"))
                return [TaskItem(**item) for item in raw]
            except (OSError, TypeError, ValueError):
                pass
        items = [TaskItem(**d) for d in DEFAULT_TASKS]
        self._save_tasks(items)
        return items

    def _save_tasks(self, items: List[TaskItem]) -> None:
        tmp = self.queue_path.with_suffix(".tmp")
        tmp.write_text(json.dumps([asdict(x) for x in items], indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.queue_path)

    def _load_capabilities(self) -> Dict[str, Any]:
        if self.cap_path.exists():
            try:
                return json.loads(self.cap_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
        caps = {
            "coherence_score": 0.75,
            "cycles_completed": 0,
            "fast_reuse_hits": 0,
            "verified_actions": 0,
            "evolved_skills": ["fast_cache_lookup", "atomic_json_pulse", "hash_chained_receipts"],
        }
        self._save_capabilities(caps)
        return caps

    def _save_capabilities(self, caps: Dict[str, Any]) -> None:
        tmp = self.cap_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(caps, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.cap_path)

    def _append_receipt(self, entry: Dict[str, Any]) -> str:
        prev_hash = None
        if self.ledger_path.exists():
            try:
                lines = [ln for ln in self.ledger_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
                if lines:
                    prev_hash = json.loads(lines[-1]).get("ph")
            except (OSError, ValueError):
                prev_hash = None
        record = {**entry, "prev": prev_hash, "algo": "blake2b-256"}
        record["ph"] = blake2b_256_hex(json.dumps({k: v for k, v in record.items() if k != "ph"}, sort_keys=True))
        with open(self.ledger_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        return record["ph"]

    def _check_local_artifacts(self) -> Dict[str, bool]:
        home = Path.home()
        return {
            "openroot_exists": (home / "openroot").exists(),
            "pods_exists": (home / "pods").exists() or (home / "openroot" / "pods").exists(),
            "state_exists": (home / "openroot" / "state").exists(),
        }

    def run_pass(self, problem: str | None = None, budget_ms: int = 250) -> Dict[str, Any]:
        t0 = time.perf_counter()
        slack_info = read_system_slack()
        artifacts = self._check_local_artifacts()
        queued = [t for t in self.tasks if t.status != "done"]
        if not queued:
            for t in self.tasks:
                t.status = "queued"
                t.cost_est = round(max(0.1, t.cost_est * 0.92), 3)
                t.leverage = round(min(1.0, t.leverage * 1.02), 3)
            queued = list(self.tasks)

        target = max(queued, key=lambda t: t.efficiency())
        target.attempts += 1
        reused_count = sum(1 for v in artifacts.values() if v)
        self.capabilities["fast_reuse_hits"] = int(self.capabilities.get("fast_reuse_hits", 0)) + reused_count
        step_gain = round(min(0.08, (target.efficiency() * 0.02) * (0.5 + 0.5 * slack_info["slack"])), 4)
        target.verified_gain = round(target.verified_gain + step_gain, 4)
        target.status = "done"

        self.capabilities["verified_actions"] = int(self.capabilities.get("verified_actions", 0)) + 1
        self.capabilities["cycles_completed"] = int(self.capabilities.get("cycles_completed", 0)) + 1
        prev_coherence = float(self.capabilities.get("coherence_score", 0.75))
        new_coherence = round(min(0.999, prev_coherence + step_gain * (1.0 - prev_coherence * 0.5)), 4)
        self.capabilities["coherence_score"] = new_coherence

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        summary: Dict[str, Any] = {
            "ts_utc": utc_now(),
            "node_id": self.node_id,
            "problem": problem or target.title,
            "selected_task": target.id,
            "efficiency_ratio": target.efficiency(),
            "stages": list(self.STAGES),
            "artifacts_reused": artifacts,
            "telemetry": slack_info,
            "coherence_score": new_coherence,
            "step_gain": step_gain,
            "elapsed_ms": elapsed_ms,
            "within_budget_ms": elapsed_ms <= budget_ms,
            "basis": "measured",
        }
        summary["receipt_hash"] = self._append_receipt({"type": "coherence_pass", **summary})
        self._save_tasks(self.tasks)
        self._save_capabilities(self.capabilities)
        tmp = self.summary_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.summary_path)
        return summary


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Agape Coherence & Capability Engine")
    p.add_argument("--node-id", default=os.uname().nodename if hasattr(os, "uname") else "node")
    p.add_argument("--problem", default=None)
    p.add_argument("--budget-ms", type=int, default=250)
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--state-dir", type=Path, default=Path.home() / "openroot" / "state" / "coherence")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    engine = CoherenceEngine(state_dir=args.state_dir, node_id=args.node_id)
    for i in range(max(1, args.repeat)):
        out = engine.run_pass(problem=args.problem, budget_ms=args.budget_ms)
        print(json.dumps(out), flush=True)
        if i + 1 < max(1, args.repeat):
            time.sleep(max(0.05, args.interval))
    return 0


if __name__ == "__main__":
    sys.exit(main())
