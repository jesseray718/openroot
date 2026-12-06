#!/usr/bin/env python3
"""
Persistent Agape-Core Permaculture Principle Repeater.
Cycles through all 12 permaculture principles continuously, binding each step
to an algorithmic Agape kernel governing inter-node reciprocity and service
to users.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import signal
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List


PRINCIPLES_12: List[tuple[int, str, str]] = [
    (1, "Observe and Interact", "Sample real node/user signals before acting; avoid blind actuation."),
    (2, "Catch and Store Energy", "Buffer surplus compute, data, and energy during low-load windows."),
    (3, "Obtain a Yield", "Deliver tangible, verifiable value to users and downstream nodes."),
    (4, "Apply Self-Regulation and Accept Feedback", "Dampen runaway loops; honor backpressure, errors, and limits."),
    (5, "Use and Value Renewable Resources and Services", "Favor reusable, low-cost, self-renewing flows over scarce churn."),
    (6, "Produce No Waste", "Route logs, artifacts, and byproducts into reuse or compact summaries."),
    (7, "Design from Patterns to Details", "Align system topology and schedules first; refine parameters second."),
    (8, "Integrate Rather Than Segregate", "Link complementary nodes, pods, and tools so each strengthens others."),
    (9, "Use Small and Slow Solutions", "Prefer incremental, reversible steps and bounded blast radius."),
    (10, "Use and Value Diversity", "Maintain redundant paths, varied models/tools, and resilient fallbacks."),
    (11, "Use Edges and Value the Marginal", "Inspect boundary conditions, quiet queues, and edge cases for insight."),
    (12, "Creatively Use and Respond to Change", "Adapt gracefully to drift, outages, and evolving user needs."),
]


@dataclass
class AgapeState:
    """
    Algorithmic expression of Agape:
      - service_to_users: prioritizes user utility, clarity, and low friction
      - node_reciprocity: mutual aid & fair resource sharing across peers
      - non_extraction: caps self-consumption so peers/users are not starved
      - regenerative_margin: net surplus left behind after a cycle completes
    """
    service_to_users: float = 0.85
    node_reciprocity: float = 0.85
    non_extraction: float = 0.90
    regenerative_margin: float = 0.80

    def agape_index(self) -> float:
        # Harmonic-weighted blend so severe neglect in any pillar pulls down the score
        vals = [
            max(1e-3, min(1.0, self.service_to_users)),
            max(1e-3, min(1.0, self.node_reciprocity)),
            max(1e-3, min(1.0, self.non_extraction)),
            max(1e-3, min(1.0, self.regenerative_margin)),
        ]
        inv_mean = sum(1.0 / v for v in vals) / len(vals)
        return round(min(1.0, max(0.0, 1.0 / inv_mean)), 4)

    def step_update(self, principle_num: int, load_1m: float, mem_ratio: float) -> Dict[str, float]:
        # Pressure rises when system load is high or free memory is tight
        pressure = min(1.0, max(0.0, (load_1m / 4.0) * 0.5 + (1.0 - mem_ratio) * 0.5))

        # Agape rule: under pressure, protect user service & peer fairness;
        # never extract more than (1 - pressure * 0.35) of available slack.
        extraction_cap = max(0.25, 1.0 - 0.35 * pressure)

        delta_user = 0.0
        delta_node = 0.0
        delta_non_ext = 0.0
        delta_regen = 0.0

        if principle_num in (1, 3, 9, 12):
            # Directly serves user clarity, yield delivery, safe pacing, or adaptability
            delta_user += 0.025 * extraction_cap
            delta_regen += 0.015 * (1.0 - pressure * 0.5)
        if principle_num in (2, 5, 6, 8, 10):
            # Strengthens inter-node sharing, low-waste reuse, and diversity
            delta_node += 0.025 * extraction_cap
            delta_non_ext += 0.020 * extraction_cap
            delta_regen += 0.015
        if principle_num in (4, 7, 11):
            # Self-regulation, pattern coherence, and edge awareness prevent overload
            delta_non_ext += 0.025
            delta_user += 0.015 * extraction_cap
            delta_node += 0.015 * extraction_cap

        # Gentle natural drift toward equilibrium so values stay bounded & responsive
        damp = 0.03
        self.service_to_users = round(
            min(1.0, max(0.1, self.service_to_users + delta_user - damp * (self.service_to_users - 0.85))),
            4,
        )
        self.node_reciprocity = round(
            min(1.0, max(0.1, self.node_reciprocity + delta_node - damp * (self.node_reciprocity - 0.85))),
            4,
        )
        self.non_extraction = round(
            min(1.0, max(0.1, self.non_extraction + delta_non_ext - damp * (self.non_extraction - 0.90))),
            4,
        )
        self.regenerative_margin = round(
            min(1.0, max(0.1, self.regenerative_margin + delta_regen - damp * (self.regenerative_margin - 0.80))),
            4,
        )

        return {
            "pressure": round(pressure, 4),
            "extraction_cap": round(extraction_cap, 4),
            "agape_index": self.agape_index(),
        }


def read_node_telemetry() -> Dict[str, float]:
    load_1m = 0.0
    try:
        with open("/proc/loadavg", "r", encoding="utf-8") as f:
            load_1m = float(f.read().split()[0])
    except OSError:
        load_1m = 0.0

    mem_total_kb = 0.0
    mem_avail_kb = 0.0
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    mem_total_kb = float(line.split()[1])
                elif line.startswith("MemAvailable:"):
                    mem_avail_kb = float(line.split()[1])
    except OSError:
        pass

    mem_ratio = (mem_avail_kb / mem_total_kb) if mem_total_kb > 0 else 0.5
    return {
        "load_1m": round(load_1m, 3),
        "mem_avail_mb": round(mem_avail_kb / 1024.0, 1),
        "mem_ratio": round(mem_ratio, 4),
    }


class PermacultureRepeater:
    def __init__(self, state_dir: Path, node_id: str, interval_sec: float, max_cycles: int | None):
        self.state_dir = state_dir
        self.node_id = node_id
        self.interval_sec = interval_sec
        self.max_cycles = max_cycles
        self.stop_requested = False

        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.snapshot_path = self.state_dir / "repeater_state.json"
        self.log_path = self.state_dir / "repeater_pulse.jsonl"
        self.yield_path = self.state_dir / "latest_yield.json"

        self.step_index = 0
        self.cycle_count = 0
        self.agape = AgapeState()
        self._load_snapshot()

    def request_stop(self, _signum: int, _frame: object) -> None:
        self.stop_requested = True

    def _load_snapshot(self) -> None:
        if not self.snapshot_path.exists():
            return
        try:
            data = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
            self.step_index = int(data.get("step_index", 0))
            self.cycle_count = int(data.get("cycle_count", 0))
            ag = data.get("agape", {})
            self.agape = AgapeState(
                service_to_users=float(ag.get("service_to_users", 0.85)),
                node_reciprocity=float(ag.get("node_reciprocity", 0.85)),
                non_extraction=float(ag.get("non_extraction", 0.90)),
                regenerative_margin=float(ag.get("regenerative_margin", 0.80)),
            )
        except (OSError, ValueError, TypeError):
            pass

    def _save_snapshot(self, last_record: Dict[str, object]) -> None:
        payload = {
            "node_id": self.node_id,
            "step_index": self.step_index,
            "cycle_count": self.cycle_count,
            "agape": asdict(self.agape),
            "agape_index": self.agape.agape_index(),
            "last_record": last_record,
        }
        tmp_path = self.snapshot_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_path, self.snapshot_path)

    def _emit_yield(self, record: Dict[str, object]) -> None:
        # Compact user-facing service summary updated every step
        yield_payload = {
            "ts_utc": record["ts_utc"],
            "node_id": self.node_id,
            "cycle": record["cycle"],
            "principle_num": record["principle_num"],
            "principle_name": record["principle_name"],
            "agape_index": record["agape_index"],
            "service_to_users": self.agape.service_to_users,
            "node_reciprocity": self.agape.node_reciprocity,
            "guidance": record["guidance"],
            "digest": record["digest"],
        }
        tmp_yield = self.yield_path.with_suffix(".tmp")
        tmp_yield.write_text(json.dumps(yield_payload, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_yield, self.yield_path)

    def run_once(self) -> Dict[str, object]:
        pos = self.step_index % len(PRINCIPLES_12)
        p_num, p_name, p_desc = PRINCIPLES_12[pos]
        cycle_num = (self.step_index // len(PRINCIPLES_12)) + 1

        telemetry = read_node_telemetry()
        kernel_metrics = self.agape.step_update(
            principle_num=p_num,
            load_1m=telemetry["load_1m"],
            mem_ratio=telemetry["mem_ratio"],
        )

        ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        phase_rad = round((2.0 * math.pi * pos) / len(PRINCIPLES_12), 4)

        raw_digest = hashlib.sha256(
            f"{self.node_id}|{ts_utc}|{cycle_num}|{p_num}|{kernel_metrics['agape_index']}".encode("utf-8")
        ).hexdigest()[:16]

        record: Dict[str, object] = {
            "ts_utc": ts_utc,
            "node_id": self.node_id,
            "step_index": self.step_index,
            "cycle": cycle_num,
            "phase_rad": phase_rad,
            "principle_num": p_num,
            "principle_name": p_name,
            "guidance": p_desc,
            "telemetry": telemetry,
            "kernel": kernel_metrics,
            "agape_pillars": asdict(self.agape),
            "agape_index": kernel_metrics["agape_index"],
            "digest": raw_digest,
        }

        with open(self.log_path, "a", encoding="utf-8") as lf:
            lf.write(json.dumps(record) + "\n")

        self.step_index += 1
        completed_cycles = self.step_index // len(PRINCIPLES_12)
        self.cycle_count = completed_cycles

        self._emit_yield(record)
        self._save_snapshot(record)
        return record

    def loop(self) -> None:
        signal.signal(signal.SIGINT, self.request_stop)
        signal.signal(signal.SIGTERM, self.request_stop)

        while not self.stop_requested:
            rec = self.run_once()
            print(
                f"[{rec['ts_utc']}] {self.node_id} c{rec['cycle']} "
                f"P{rec['principle_num']:02d} ({rec['principle_name']}) | "
                f"agape={rec['agape_index']:.4f} | "
                f"load={rec['telemetry']['load_1m']} mem_avail={rec['telemetry']['mem_avail_mb']}MB",
                flush=True,
            )

            if self.max_cycles is not None and self.cycle_count >= self.max_cycles:
                break

            slept = 0.0
            while not self.stop_requested and slept < self.interval_sec:
                chunk = min(0.5, self.interval_sec - slept)
                time.sleep(chunk)
                slept += chunk


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Persistent Agape-Core Permaculture Principle Repeater")
    parser.add_argument(
        "--node-id",
        default=os.uname().nodename if hasattr(os, "uname") else "node",
        help="Identifier for this node (e.g., optiplex3060 or a15-termux)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=15.0,
        help="Seconds between principle steps (default: 15.0)",
    )
    parser.add_argument(
        "--cycles",
        type=int,
        default=None,
        help="Optional number of full 12-principle cycles before exiting (default: run forever)",
    )
    parser.add_argument(
        "--state-dir",
        type=Path,
        default=Path.home() / "openroot" / "state" / "permaculture",
        help="Directory for state snapshot, JSONL pulse log, and yield summary",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repeater = PermacultureRepeater(
        state_dir=args.state_dir,
        node_id=args.node_id,
        interval_sec=max(0.2, args.interval),
        max_cycles=args.cycles,
    )
    repeater.loop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
