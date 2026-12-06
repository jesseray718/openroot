#!/usr/bin/env python3
"""
OpenRouter & Toolkit Synergy Suite
1. Maps local storage, environment, and existing Openroot state/pods/scripts fast.
2. Synthesizes a clear, concise GitHub-wide capability & showcase brief.
3. Checks/wires OpenRouter configuration & free/low-cost model candidates.
4. Builds a pre-packeted prompt + data bundle (and optional hybrid autodossier /
   OpenRouter chat call) engineered to produce large reports, files, or functions
   at zero or minimal cost without ground-level recompute.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_FREE_FIRST_MODELS = [
    "openrouter/free",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def blake2b_256_hex(text: str) -> str:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=32).hexdigest()


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def read_json_safe(path: Path) -> Dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def map_storage_and_env(home: Path) -> Dict[str, Any]:
    usage = shutil.disk_usage(home)
    load_1m = None
    try:
        load_1m = float(Path("/proc/loadavg").read_text(encoding="utf-8").split()[0])
    except OSError:
        pass

    mem_total_kb = 0.0
    mem_avail_kb = 0.0
    try:
        for ln in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if ln.startswith("MemTotal:"):
                mem_total_kb = float(ln.split()[1])
            elif ln.startswith("MemAvailable:"):
                mem_avail_kb = float(ln.split()[1])
    except OSError:
        pass

    openroot = home / "openroot"
    bin_dir = openroot / "bin"
    pods_dir = home / "pods"
    alt_pods_dir = openroot / "pods"

    bin_scripts = sorted(p.name for p in bin_dir.iterdir() if p.is_file()) if bin_dir.exists() else []
    pod_files = []
    for d in (pods_dir, alt_pods_dir):
        if d.exists():
            pod_files.extend(sorted(str(p) for p in d.rglob("*.sqlite3")))

    # Collect compact snapshots from prior loops if present
    prior_state = {
        "coherence": read_json_safe(openroot / "state/coherence/latest_coherence.json"),
        "permaculture_yield": read_json_safe(openroot / "state/permaculture/latest_yield.json"),
        "optiplex_pulse": read_json_safe(home / "openroot/state/optiplex_pulse.json"),
        "optiplex_yield": read_json_safe(home / "openroot/state/optiplex_yield.json"),
        "optiplex_coherence": read_json_safe(home / "openroot/state/optiplex_coherence.json"),
        "max_leverage": read_json_safe(openroot / "state/max_leverage/latest_leverage.json"),
    }

    return {
        "ts_utc": utc_now(),
        "node": os.uname().nodename if hasattr(os, "uname") else "unknown",
        "python": sys.version.split()[0],
        "load_1m": load_1m,
        "mem_avail_mb": round(mem_avail_kb / 1024.0, 1) if mem_avail_kb else None,
        "mem_total_mb": round(mem_total_kb / 1024.0, 1) if mem_total_kb else None,
        "disk": {
            "total_gb": round(usage.total / (1024**3), 2),
            "free_gb": round(usage.free / (1024**3), 2),
            "used_pct": round((usage.used / usage.total) * 100.0, 1) if usage.total else None,
        },
        "has_openroot_api_key": bool(os.environ.get("OPENROUTER_API_KEY", "").strip()),
        "has_gh_cli": shutil.which("gh") is not None,
        "has_ollama": shutil.which("ollama") is not None,
        "bin_script_count": len(bin_scripts),
        "key_scripts_present": [
            s for s in (
                "agape_permaculture_repeater.py",
                "agape_coherence_engine.py",
                "round1_triage_and_packet.py",
                "max_leverage_loop.py",
                "one_pass_leverage.sh",
                "autodossier.py",
                "fts5_bm25_dossier_v2.py",
                "llama_dossier_runner_v2.py",
            )
            if s in bin_scripts
        ],
        "sqlite_pods": pod_files[:20],
        "sqlite_pod_count": len(pod_files),
        "prior_state": prior_state,
    }


def build_github_showcase(env_map: Dict[str, Any]) -> str:
    lines = [
        "# Openroot & Agape Ecosystem — Capability Showcase",
        f"- **Node Snapshot:** `{env_map['node']}` @ `{env_map['ts_utc']}` | Python `{env_map['python']}`",
        f"- **Compute & Storage:** Load `{env_map['load_1m']}` | MemAvail `{env_map['mem_avail_mb']} MB` | Disk Free `{env_map['disk']['free_gb']} GB` ({env_map['disk']['used_pct']}% used)",
        f"- **Pods & Tooling:** `{env_map['sqlite_pod_count']}` SQLite pods detected | `{env_map['bin_script_count']}` scripts in `~/openroot/bin`",
        "",
        "## Core Capabilities",
        "1. **Agape-Core Permaculture Repeater:** Cycles 12 permaculture principles with harmonic reciprocity, user-service protection, and atomic JSON/JSONL persistence.",
        "2. **Fast Coherence & Max-Leverage Loops:** Prioritizes high-leverage/low-cost actions (`leverage / cost`), chains `blake2b-256` receipts, and respects node load/memory slack.",
        "3. **Round-1 Triage & Pre-Packeted Handoffs:** Detects friction early, offers immediate free baseline steps, and packages pre-gathered context so downstream AI skips cold recompute.",
        "4. **Hybrid Autodossier & Low-Cost Routing:** Combines local SQLite/FTS5 evidence and cached state with OpenRouter free/low-cost model routing for large reports, files, and functions.",
    ]
    return "\n".join(lines) + "\n"


def formulate_targeted_questions(goal: str, env_map: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Learns to ask high-precision questions that pull actionable, verifiable answers
    with minimal token waste.
    """
    mem_mb = env_map.get("mem_avail_mb")
    used_pct = (env_map.get("disk") or {}).get("used_pct")
    has_key = env_map.get("has_openroot_api_key")

    questions = [
        {
            "id": "Q1_STORAGE_LEVERAGE",
            "question": f"Given disk usage {used_pct}% and MemAvailable {mem_mb} MB on {env_map['node']}, which exact directories/files should be archived or offloaded first with sha256 verification and zero active-script breakage?",
        },
        {
            "id": "Q2_GITHUB_SHOWCASE",
            "question": "Which 4-6 scripts, pods, and ledgers best represent the system's real capabilities for a concise GitHub overview/README without overstating unmeasured claims?",
        },
        {
            "id": "Q3_OPENROUTER_ROUTING",
            "question": f"With OPENROUTER_API_KEY present={has_key}, what model fallback chain (starting with free/low-cost models) and max_tokens budget gives maximum output capacity per penny for large reports/files/functions?",
        },
        {
            "id": "Q4_HYBRID_AUTODOSSIER",
            "question": f"Using the precomputed packet for goal '{goal}', how do we structure a multi-section output (report, file, or module) in one pass without re-probing already-measured facts?",
        },
    ]
    return questions


def build_prompt_and_packet(
    goal: str,
    deliverable_type: str,
    env_map: Dict[str, Any],
    showcase_md: str,
    questions: List[Dict[str, str]],
) -> Dict[str, Any]:
    """
    Packages precomputed data + engineered prompt so a downstream model can emit
    large reports, files, or functions immediately without ground-level recompute.
    """
    packet_payload = {
        "ts_utc": utc_now(),
        "goal": goal,
        "deliverable_type": deliverable_type,
        "environment": env_map,
        "targeted_questions": questions,
        "instructions": {
            "do_not_reprobe_already_measured_facts": True,
            "cite_only_provided_facts_or_mark_unverified": True,
            "maximize_useful_artifact_depth_per_token": True,
        },
        "algo": "blake2b-256",
    }
    packet_payload["packet_hash"] = blake2b_256_hex(
        json.dumps({k: v for k, v in packet_payload.items() if k != "packet_hash"}, sort_keys=True)
    )

    engineered_prompt = (
        f"You are operating inside a pre-packeted engineering pipeline (packet_hash={packet_payload['packet_hash']}).\n"
        f"Goal: {goal}\n"
        f"Requested Deliverable Type: {deliverable_type} (produce a thorough, complete, ready-to-save artifact with clear structure, "
        f"exact paths/interfaces where known, and explicit notes wherever a detail is not in the packet).\n"
        f"Rules: Do NOT ask to re-check basic telemetry already provided below; build directly on it.\n\n"
        f"=== SYSTEM SHOWCASE & TELEMETRY ===\n{showcase_md}\n"
        f"=== PRECOMPUTED PACKET JSON ===\n{json.dumps(packet_payload, indent=2)}\n\n"
        f"=== TARGETED QUESTIONS TO ANSWER & FULFILL ===\n"
        + "\n".join(f"- [{q['id']}] {q['question']}" for q in questions)
    )

    return {
        "packet": packet_payload,
        "engineered_prompt": engineered_prompt,
    }


def call_openrouter_chat(
    prompt: str,
    models: List[str],
    max_tokens: int = 2048,
    temperature: float = 0.2,
    timeout_sec: int = 45,
) -> Dict[str, Any]:
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        return {
            "ok": False,
            "error": "OPENROUTER_API_KEY not set in environment; exported prompt packet saved locally for free/manual or later API execution.",
        }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    referer = os.environ.get("OPENROUTER_HTTP_REFERER", "").strip()
    title = os.environ.get("OPENROUTER_APP_TITLE", "OpenrootSynergySuite").strip()
    if referer:
        headers["HTTP-Referer"] = referer
    if title:
        headers["X-OpenRouter-Title"] = title

    body: Dict[str, Any] = {
        "model": models[0],
        "messages": [
            {
                "role": "system",
                "content": "You are a high-efficiency systems & software engineer. Use the supplied data packet directly without repeating basic probes, and produce complete, high-utility output.",
            },
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if len(models) > 1:
        body["models"] = models

    req = urllib.request.Request(
        OPENROUTER_CHAT_URL,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw)
            choice = (parsed.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            return {
                "ok": True,
                "model_used": parsed.get("model", models[0]),
                "content": msg.get("content", ""),
                "usage": parsed.get("usage", {}),
            }
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        return {"ok": False, "error": f"HTTP {e.code}: {err_body[:400]}"}
    except Exception as e:
        return {"ok": False, "error": f"Request failed: {e}"}


def run_hybrid_autodossier_hook(home: Path, prompt_file: Path, out_dir: Path) -> Dict[str, Any]:
    """
    Checks for local autodossier / v2 dossier scripts so you can invoke them
    with the generated prompt packet without duplicating logic.
    """
    bin_dir = home / "openroot" / "bin"
    candidates = [
        bin_dir / "llama_dossier_runner_v2.py",
        bin_dir / "fts5_bm25_dossier_v2.py",
        bin_dir / "autodossier.py",
    ]
    found = [str(p) for p in candidates if p.exists()]
    hint_cmd = None
    if found:
        hint_cmd = f"python3 '{found[0]}' --help # packet ready at {prompt_file}"
    return {
        "local_dossier_scripts_found": found,
        "packet_ready_at": str(prompt_file),
        "suggested_local_check": hint_cmd,
        "output_dir": str(out_dir),
    }


def main() -> int:
    t0 = time.perf_counter()
    p = argparse.ArgumentParser(description="OpenRouter & Toolkit Synergy Suite")
    p.add_argument(
        "--goal",
        default="Map storage/env, refine GitHub showcase, wire OpenRouter low-cost routing, and run hybrid autodossier packet",
    )
    p.add_argument(
        "--deliverable",
        choices=["report", "file", "function"],
        default="report",
        help="Target large output shape for engineered prompt packet",
    )
    p.add_argument(
        "--models",
        default="openrouter/free",
        help="Comma-separated OpenRouter model IDs (default: openrouter/free)",
    )
    p.add_argument("--max-tokens", type=int, default=2048)
    p.add_argument("--call-openrouter", action="store_true", help="Actually POST prompt packet to OpenRouter API")
    p.add_argument(
        "--state-dir",
        type=Path,
        default=Path.home() / "openroot" / "state" / "synergy_suite",
    )
    args = p.parse_args()

    home = Path.home()
    env_map = map_storage_and_env(home)
    showcase_md = build_github_showcase(env_map)
    questions = formulate_targeted_questions(args.goal, env_map)
    bundle = build_prompt_and_packet(args.goal, args.deliverable, env_map, showcase_md, questions)

    packet_path = args.state_dir / "prompt_packet.json"
    prompt_path = args.state_dir / "engineered_prompt.txt"
    showcase_path = args.state_dir / "github_showcase.md"

    atomic_write_text(packet_path, json.dumps(bundle["packet"], indent=2) + "\n")
    atomic_write_text(prompt_path, bundle["engineered_prompt"])
    atomic_write_text(showcase_path, showcase_md)

    dossier_info = run_hybrid_autodossier_hook(home, prompt_path, args.state_dir)

    api_result: Dict[str, Any] | None = None
    if args.call_openrouter:
        model_list = [m.strip() for m in args.models.split(",") if m.strip()] or DEFAULT_FREE_FIRST_MODELS
        api_result = call_openrouter_chat(
            prompt=bundle["engineered_prompt"],
            models=model_list,
            max_tokens=args.max_tokens,
        )
        if api_result.get("ok"):
            ext = {"report": "md", "file": "txt", "function": "py"}[args.deliverable]
            out_artifact = args.state_dir / f"generated_deliverable.{ext}"
            atomic_write_text(out_artifact, api_result.get("content", ""))
            api_result["saved_deliverable"] = str(out_artifact)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    summary = {
        "ts_utc": utc_now(),
        "elapsed_ms": elapsed_ms,
        "packet_hash": bundle["packet"]["packet_hash"],
        "artifacts": {
            "packet_json": str(packet_path),
            "engineered_prompt": str(prompt_path),
            "github_showcase": str(showcase_path),
        },
        "targeted_questions": questions,
        "autodossier": dossier_info,
        "openrouter": api_result if api_result is not None else {
            "configured_key": env_map["has_openroot_api_key"],
            "default_models": [m.strip() for m in args.models.split(",") if m.strip()],
            "called": False,
        },
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
