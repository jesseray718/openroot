#!/usr/bin/env python3
"""Integrated multi-scale system benchmark for OpenRoot sealing, chaining, FTS5 search, and replay gates."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

try:
    import blake3 as _blake3_pkg  # type: ignore[import-not-found]
except ImportError:
    _blake3_pkg = None


def read_package_rapl_uj() -> int | None:
    """Read package-level RAPL energy in microjoules without double-counting sub-domains."""
    base = Path("/sys/class/powercap")
    if not base.is_dir():
        return None
    pkg_values: list[int] = []
    for zone_dir in sorted(base.glob("intel-rapl:*")):
        if ":" in zone_dir.name.split("intel-rapl:", 1)[1]:
            continue
        name_file = zone_dir / "name"
        energy_file = zone_dir / "energy_uj"
        if not energy_file.is_file():
            continue
        try:
            zone_name = name_file.read_text(encoding="utf-8").strip() if name_file.is_file() else ""
            if zone_name.startswith("package") or not zone_name:
                pkg_values.append(int(energy_file.read_text(encoding="utf-8").strip()))
        except (OSError, ValueError):
            continue
    return sum(pkg_values) if pkg_values else None


def dual_digest(data: bytes) -> tuple[str, str, str]:
    """Return (blake3_hex, sha256_hex, blake3_basis)."""
    sha_hex = hashlib.sha256(data).hexdigest()
    if _blake3_pkg is not None:
        return _blake3_pkg.blake3(data).hexdigest(), sha_hex, "measured_blake3"
    h = hashlib.blake2b(digest_size=32)
    h.update(b"openroot-blake3-fallback-v1\x00")
    h.update(data)
    return h.hexdigest(), sha_hex, "derived_blake2b_fallback"


def merkle_root_hex(leaves: list[str]) -> str:
    """Compute a deterministic binary/padded Merkle root over hex digests."""
    if not leaves:
        return hashlib.sha256(b"EMPTY_MERKLE_TREE").hexdigest()
    layer = list(leaves)
    while len(layer) > 1:
        nxt: list[str] = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else left
            nxt.append(hashlib.sha256(f"{left}:{right}".encode("utf-8")).hexdigest())
        layer = nxt
    return layer[0]


def run_once(inspect_sh: Path, sample_count: int) -> tuple[dict[str, float], str, str]:
    """Run one benchmark iteration and return (metric_map, digest_mode, energy_basis)."""
    if sample_count < 1:
        raise ValueError("--samples values must be >= 1")

    t_wall_start = time.perf_counter()
    metrics: dict[str, float] = {}
    digest_mode = "derived_blake2b_fallback"
    energy_basis = "estimate_unmetered"
    energy_j = 0.0

    with tempfile.TemporaryDirectory(prefix="openroot_bench_") as tmpdir:
        tmp = Path(tmpdir)
        corpus_dir = tmp / "corpus"
        corpus_dir.mkdir()

        t_setup_start = time.perf_counter()
        domains = ["aerocement", "thermal_cascade", "pod_core", "ledger_ops"]
        for i in range(sample_count):
            dom = domains[i % len(domains)]
            fp = corpus_dir / f"tidbit_{i:05d}_{dom}.md"
            fp.write_text(
                f"# Tidbit {i} ({dom})\n"
                f"Source: component_{i % 7}\n"
                f"Action: verify_seal_and_route\n"
                f"Destination: pod_index_{i % 5}\n"
                f"Parameter ratio_k={100 + i} density_kg_m3={450 + (i % 250)}\n",
                encoding="utf-8",
            )
        metrics["fixture_setup_time"] = round((time.perf_counter() - t_setup_start) * 1000.0, 3)

        rapl_start = read_package_rapl_uj()
        t_pipe_start = time.perf_counter()

        chain_jsonl = tmp / "chain.jsonl"
        t0 = time.perf_counter()
        subprocess.run(
            [str(inspect_sh), "scan", str(corpus_dir), "--out-jsonl", str(chain_jsonl)],
            capture_output=True,
            text=True,
            check=True,
        )
        metrics["chain_scan_latency"] = round((time.perf_counter() - t0) * 1000.0, 3)

        t0 = time.perf_counter()
        subprocess.run(
            [str(inspect_sh), "verify-chain", str(chain_jsonl), "--genesis-dir", str(corpus_dir)],
            capture_output=True,
            text=True,
            check=True,
        )
        metrics["chain_verify_latency"] = round((time.perf_counter() - t0) * 1000.0, 3)

        tampered_jsonl = tmp / "tampered.jsonl"
        lines = chain_jsonl.read_text(encoding="utf-8").splitlines()
        row0 = json.loads(lines[0])
        row0["bytes"] += 99
        lines[0] = json.dumps(row0, separators=(",", ":"))
        tampered_jsonl.write_text("\n".join(lines) + "\n", encoding="utf-8")

        t0 = time.perf_counter()
        tamper_res = subprocess.run(
            [str(inspect_sh), "verify-chain", str(tampered_jsonl), "--genesis-dir", str(corpus_dir)],
            capture_output=True,
            text=True,
        )
        metrics["tamper_rejection_latency"] = round((time.perf_counter() - t0) * 1000.0, 3)
        if tamper_res.returncode == 0:
            raise RuntimeError("Benchmark failed: tampered chain was not rejected")

        db_path = tmp / "bench_pod.sqlite3"
        conn = sqlite3.connect(str(db_path))
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.executescript(
            """
            CREATE TABLE tidbits (
                tidbit_id TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                blake3_hex TEXT NOT NULL,
                sha256_hex TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE tidbits_fts USING fts5(
                tidbit_id UNINDEXED,
                domain,
                title,
                body,
                content='tidbits',
                content_rowid='rowid'
            );
            CREATE TRIGGER tidbits_ai AFTER INSERT ON tidbits BEGIN
                INSERT INTO tidbits_fts(rowid, tidbit_id, domain, title, body)
                VALUES (new.rowid, new.tidbit_id, new.domain, new.title, new.body);
            END;
            """
        )

        t0 = time.perf_counter()
        leaf_hashes: list[str] = []
        with conn:
            for idx, fp in enumerate(sorted(corpus_dir.iterdir())):
                raw = fp.read_bytes()
                b3, s256, digest_mode = dual_digest(raw)
                tid = f"t:{b3[:24]}"
                conn.execute(
                    "INSERT INTO tidbits(tidbit_id, domain, title, body, blake3_hex, sha256_hex) VALUES (?, ?, ?, ?, ?, ?)",
                    (tid, domains[idx % len(domains)], f"Tidbit {idx}", raw.decode("utf-8"), b3, s256),
                )
                leaf_hashes.append(s256)
        root_sha = merkle_root_hex(leaf_hashes)
        metrics["pod_ingest_and_merkle_root_latency"] = round((time.perf_counter() - t0) * 1000.0, 3)

        queries = ["aerocement", "thermal_cascade", "verify_seal_and_route", "density_kg_m3", "pod_index_2"]
        q_count = max(50, sample_count // 100)
        t0 = time.perf_counter()
        for q_idx in range(q_count):
            q = queries[q_idx % len(queries)]
            conn.execute(
                "SELECT tidbit_id, bm25(tidbits_fts) AS score FROM tidbits_fts WHERE tidbits_fts MATCH ? ORDER BY score LIMIT 5",
                (q,),
            ).fetchall()
        metrics["fts5_query_batch_latency"] = round((time.perf_counter() - t0) * 1000.0, 3)

        replay_cache = {f"{root_sha}|aerocement": "cached_answer_seal_v1"}
        t0 = time.perf_counter()
        hit_val = replay_cache.get(f"{root_sha}|aerocement")
        miss_val = replay_cache.get(f"{'0' * 64}|aerocement")
        metrics["root_keyed_replay_gate_latency"] = round((time.perf_counter() - t0) * 1000.0, 4)
        if hit_val is None or miss_val is not None:
            raise RuntimeError("Benchmark failed: replay root-key gate behaved unexpectedly")

        metrics["pipeline_active_time"] = round((time.perf_counter() - t_pipe_start) * 1000.0, 3)
        rapl_end = read_package_rapl_uj()
        if rapl_start is not None and rapl_end is not None and rapl_end >= rapl_start:
            energy_j = (rapl_end - rapl_start) / 1_000_000.0
            energy_basis = "measured"
        conn.close()

    metrics["total_benchmark_wall_time"] = round((time.perf_counter() - t_wall_start) * 1000.0, 3)
    metrics["package_energy_delta"] = round(energy_j, 6)
    return metrics, digest_mode, energy_basis


def run_benchmark(inspect_sh: Path, sample_count: int, repeat: int, env_meta: dict[str, str]) -> dict[str, Any]:
    iters = [run_once(inspect_sh, sample_count) for _ in range(repeat)]
    digest_mode = iters[-1][1]
    energy_basis = iters[-1][2]
    keys = list(iters[0][0].keys())

    claims: list[dict[str, Any]] = []
    for k in keys:
        vals = [m[k] for m, _, _ in iters]
        med = round(statistics.median(vals), 4 if k == "root_keyed_replay_gate_latency" else (6 if k == "package_energy_delta" else 3))
        unit = "J" if k == "package_energy_delta" else "ms"
        basis = energy_basis if k == "package_energy_delta" else "measured"
        notes = f"median of {repeat} run(s); digest_mode={digest_mode}" if k == "pod_ingest_and_merkle_root_latency" else f"median of {repeat} run(s)"
        claims.append({"name": k, "value": med, "unit": unit, "basis": basis, "notes": notes})

    stable_config = {
        "schema": "openroot.system_bench.v2",
        "sample_count": sample_count,
        "repeat": repeat,
        **env_meta,
    }
    stable_merkle = hashlib.sha256(json.dumps(stable_config, sort_keys=True).encode("utf-8")).hexdigest()
    claims_merkle = merkle_root_hex(
        [hashlib.sha256(json.dumps(c, sort_keys=True).encode("utf-8")).hexdigest() for c in claims]
    )

    return {
        "schema": "openroot.system_bench.v2",
        "run_id": str(uuid.uuid4()),
        "sample_count": sample_count,
        "repeat": repeat,
        "stable_config_merkle_sha256": stable_merkle,
        "claims_merkle_sha256": claims_merkle,
        "environment": env_meta,
        "claims": claims,
    }


def print_scaling_table(reports: list[dict[str, Any]]) -> None:
    metric_rows = [
        ("fixture_setup_time", "Fixture setup (ms)"),
        ("pipeline_active_time", "Pipeline active (ms)"),
        ("chain_scan_latency", "Chain scan (ms)"),
        ("chain_verify_latency", "Chain verify (ms)"),
        ("tamper_rejection_latency", "Tamper reject (ms)"),
        ("pod_ingest_and_merkle_root_latency", "Pod ingest+Merkle (ms)"),
        ("fts5_query_batch_latency", "FTS5 query batch (ms)"),
        ("root_keyed_replay_gate_latency", "Replay gate (ms)"),
        ("package_energy_delta", "Package energy (J)"),
        ("total_benchmark_wall_time", "Total wall time (ms)"),
    ]

    by_tier = [(int(r["sample_count"]), {c["name"]: float(c["value"]) for c in r["claims"]}, r) for r in reports]
    label_w = 24
    col_w = 14
    header = f"{'Metric':<{label_w}}" + "".join(f"{n:>{col_w}}" for n, _, _ in by_tier)
    print("OPENROOT SCALING SUMMARY")
    print(header)
    print("-" * len(header))

    for key, label in metric_rows:
        line = f"{label:<{label_w}}"
        for _, cmap, _ in by_tier:
            val = cmap.get(key, 0.0)
            if key == "root_keyed_replay_gate_latency":
                fmt = f"{val:.4f}"
            elif key == "package_energy_delta":
                fmt = f"{val:.6f}"
            else:
                fmt = f"{val:.3f}"
            line += f"{fmt:>{col_w}}"
        print(line)

    tput_line = f"{'Active throughput (t/s)':<{label_w}}"
    for n, cmap, _ in by_tier:
        active_ms = cmap.get("pipeline_active_time", 0.0)
        tput = (n / (active_ms / 1000.0)) if active_ms > 0 else 0.0
        tput_line += f"{tput:>{col_w}.1f}"
    print(tput_line)
    print("-" * len(header))

    for n, _, rep in by_tier:
        print(f"Stable [{n}]: {rep['stable_config_merkle_sha256']} | Claims [{n}]: {rep['claims_merkle_sha256']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run multi-scale integrated OpenRoot system benchmark.")
    parser.add_argument(
        "--inspect-sh",
        type=Path,
        default=Path("/home/jesse/openroot/bin/inspect_workspace.sh"),
        help="Path to inspect_workspace.sh",
    )
    parser.add_argument("--samples", type=int, nargs="+", default=[120, 1000, 5000], help="Sample counts")
    parser.add_argument("--repeat", type=int, default=1, help="Repetitions per sample tier (reports median)")
    parser.add_argument("--json", action="store_true", help="Print JSON scaling receipt")
    args = parser.parse_args()

    resolved_sh = args.inspect_sh.resolve()
    if not resolved_sh.is_file():
        raise FileNotFoundError(f"Missing inspect_workspace.sh at {resolved_sh}")
    if args.repeat < 1:
        raise ValueError("--repeat must be >= 1")

    env_meta = {
        "platform": platform.platform(),
        "host": platform.node(),
        "kernel": platform.release(),
        "python_version": sys.version.split()[0],
        "inspect_sh_path": str(resolved_sh),
        "inspect_sh_sha256": hashlib.sha256(resolved_sh.read_bytes()).hexdigest(),
    }

    reports = [run_benchmark(resolved_sh, n, args.repeat, env_meta) for n in args.samples]
    scaling_merkle = merkle_root_hex([r["claims_merkle_sha256"] for r in reports])

    if args.json:
        print(
            json.dumps(
                {
                    "schema": "openroot.system_bench_suite.v2",
                    "scaling_merkle_sha256": scaling_merkle,
                    "runs": reports,
                },
                indent=2,
            )
        )
    else:
        print_scaling_table(reports)
        print(f"Suite Merkle SHA-256: {scaling_merkle}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
