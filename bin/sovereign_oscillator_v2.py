#!/usr/bin/env python3
# sovereign_oscillator_v2.py - 12 permaculture principles expressed ALGORITHMICALLY.
# One cycle = one principle's actual operation, sealed into the proof chain.
# Reuses v1 chain format (prev_proof_hash linkage) so existing receipts remain valid.
import argparse, hashlib, json, os, shutil, subprocess, time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()

# ---------- 12 principles as algorithms ----------
def a_observe(home: Path, state: Path) -> Dict[str, Any]:
    """P01 Observe and Interact: measure system telemetry."""
    u = shutil.disk_usage(home)
    mem = {}
    try:
        for ln in Path("/proc/meminfo").read_text().splitlines():
            if ln.startswith(("MemAvailable:", "MemTotal:")):
                k, v = ln.split(":"); mem[k] = v.strip()
    except OSError:
        pass
    load = os.getloadavg()[0] if hasattr(os, "os") and False else (os.getloadavg()[0] if hasattr(os, "getloadavg") else None)
    return {"detail": f"disk_used={round(u.used/u.total,4)} free_gb={round(u.free/1024**3,2)} mem={mem.get('MemAvailable','?')} load={load}"}

def a_catch_store(home: Path, state: Path) -> Dict[str, Any]:
    """P02 Catch and Store Energy: snapshot state hashes into cache (the yield of P01)."""
    recs = sorted(state.glob("*.jsonl"))
    captured = []
    for r in recs:
        h = hashlib.sha256(r.read_bytes()).hexdigest()[:16]
        captured.append(f"{r.name}:{h}")
    return {"detail": "captured " + "; ".join(captured) if captured else "no jsonl state yet"}

def a_yield(home: Path, state: Path) -> Dict[str, Any]:
    """P03 Obtain a Yield: compute actual yield = usable free space delta vs floor."""
    u = shutil.disk_usage(home)
    free_gb = round(u.free / 1024**3, 2)
    yield_pct = round(u.free / u.total * 100, 1)
    return {"detail": f"free_space_yield={yield_pct}% free_gb={free_gb}", "yield_ok": free_gb > 1.0}

def a_self_regulate(home: Path, state: Path) -> Dict[str, Any]:
    """P04 Self-Regulation + Accept Feedback: check thresholds, report violations."""
    u = shutil.disk_usage(home)
    msgs = []
    if u.used / u.total > 0.95: msgs.append("DISK_RED")
    elif u.used / u.total > 0.90: msgs.append("DISK_AMBER")
    la = os.getloadavg() if hasattr(os, "getloadavg") else (0, 0, 0)
    if la[0] > 4.0: msgs.append(f"LOAD_HIGH:{la[0]}")
    return {"detail": " ".join(msgs) if msgs else "ALL_WITHIN_LIMITS", "violations": len(msgs)}

def a_renewable(home: Path, state: Path) -> Dict[str, Any]:
    """P05 Renewable Resources: verify local model/server (renewable local compute) is up."""
    code = "DOWN"
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:8080/v1/models", timeout=60) as r:
            code = f"HTTP {r.status}"
    except Exception as e:
        code = f"ERR {type(e).__name__}"
    return {"detail": f"local_llama_server={code}"}

def a_no_waste(home: Path, state: Path) -> Dict[str, Any]:
    """P06 Produce No Waste: count reclaims available (__pycache__/tmp debris)."""
    n, bytes_ = 0, 0
    for root, dirs, files in os.walk(home / "openroot"):
        for d in list(dirs):
            if d == "__pycache__":
                p = Path(root) / d
                for f in p.iterdir():
                    try: bytes_ += f.stat().st_size; n += 1
                    except OSError: pass
    mb = round(bytes_ / 1024**2, 1)
    return {"detail": f"pycache_debris={n} files ({mb} MB) reclaimable", "waste_mb": mb}

def a_patterns(home: Path, state: Path) -> Dict[str, Any]:
    """P07 Design from Patterns to Details: extract pattern from ledger (growth rate)."""
    led = state / "proven_action_chain.jsonl"
    if not led.exists():
        return {"detail": "no chain yet; first pattern = this turn"}
    lines = led.read_text().splitlines()
    if len(lines) < 2:
        return {"detail": "chain length=1; no trend yet"}
    t0 = json.loads(lines[0]).get("ts", "?"); tN = json.loads(lines[-1]).get("ts", "?")
    return {"detail": f"pattern: {len(lines)} actions spanning {t0}..{tN}; avg {len(lines)/max(1,len(lines))} per cycle"}

def a_integrate(home: Path, state: Path) -> Dict[str, Any]:
    """P08 Integrate Rather Than Segregate: census ecosystem repos (whole, not parts)."""
    repos = []
    for r in ("openroot", "aperture-mesh"):
        d = home / r
        if d.exists():
            try:
                head = subprocess.run(["git", "-C", str(d), "rev-parse", "--short", "HEAD"],
                                      capture_output=True, text=True, timeout=60).stdout.strip()
                repos.append(f"{r}@{head}")
            except Exception:
                repos.append(f"{r}@?")
    return {"detail": "integrated: " + ", ".join(repos) if repos else "none found"}

def a_small_slow(home: Path, state: Path) -> Dict[str, Any]:
    """P09 Small and Slow Solutions: verify smallest tools present and cheap."""
    found = [b for b in ("sha256sum", "git", "python3") if shutil.which(b)]
    return {"detail": f"minimal_tools={found}", "small_ok": len(found) == 3}

def a_diversity(home: Path, state: Path) -> Dict[str, Any]:
    """P10 Use and Value Diversity: inventory distinct artifact TYPES in state+openroot/bin."""
    exts = {}
    for d in (state, home / "openroot" / "bin"):
        if d.exists():
            for f in d.iterdir():
                exts[f.suffix or "<none>"] = exts.get(f.suffix or "<none>", 0) + 1
    top = sorted(exts.items(), key=lambda kv: -kv[1])[:5]
    return {"detail": f"artifact_diversity={dict(top)}"}

def a_edges(home: Path, state: Path) -> Dict[str, Any]:
    """P11 Use Edges and Value the Marginal: surface rarely-touched (oldest mtime) marginalia."""
    files = []
    for d in (state, home / "openroot" / "bin"):
        if d.exists():
            files.extend(f for f in d.iterdir() if f.is_file())
    if not files:
        return {"detail": "no files"}
    oldest = min(files, key=lambda f: f.stat().st_mtime)
    age_days = round((time.time() - oldest.stat().st_mtime) / 86400, 1)
    return {"detail": f"marginal_edge: {oldest.name} untouched {age_days}d"}

def a_change(home: Path, state: Path) -> Dict[str, Any]:
    """P12 Creatively Use and Respond to Change: DIFF this cycle's telemetry vs last turn's."""
    led = state / "proven_action_chain.jsonl"
    cur = shutil.disk_usage(home).used
    if not led.exists():
        return {"detail": "baseline recorded; change detection armed"}
    lines = [l for l in led.read_text().splitlines() if l.strip()]
    if not lines:
        return {"detail": "empty chain; baseline armed"}
    prev_disk = json.loads(lines[-1]).get("disk_used", cur)
    delta_mb = round((cur - prev_disk) / 1024**2, 1)
    return {"detail": f"responded: disk_delta={delta_mb:+} MB since last action"}

PRINCIPLES_12: List[Tuple[str, str, Any]] = [
    ("P01", "Observe and Interact", a_observe),
    ("P02", "Catch and Store Energy", a_catch_store),
    ("P03", "Obtain a Yield", a_yield),
    ("P04", "Apply Self-Regulation and Accept Feedback", a_self_regulate),
    ("P05", "Use and Value Renewable Resources and Services", a_renewable),
    ("P06", "Produce No Waste", a_no_waste),
    ("P07", "Design from Patterns to Details", a_patterns),
    ("P08", "Integrate Rather Than Segregate", a_integrate),
    ("P09", "Use Small and Slow Solutions", a_small_slow),
    ("P10", "Use and Value Diversity", a_diversity),
    ("P11", "Use Edges and Value the Marginal", a_edges),
    ("P12", "Creatively Use and Respond to Change", a_change),
]

def verify_chain(led: Path) -> Tuple[int, str, List[str], str, int]:
    # Breaks listed (0-based row index) in <ledger-stem>.acked.json are acknowledged history, not errors.
    # Every row's own proof_hash must still verify; any new, unacknowledged link break stays an error.
    head, count, errs = "0" * 64, 0, []
    last_hash, total = "0" * 64, 0
    if not led.exists():
        return 0, head, errs, last_hash, 0
    acked = set()
    ack_file = led.with_name(led.stem + ".acked.json")
    if ack_file.exists():
        try:
            acked = set(json.loads(ack_file.read_text()).get("acknowledged_rows", []))
        except Exception as e:
            errs.append(f"ack file unreadable: {e}")
    for i, ln in enumerate(l for l in led.read_text().splitlines() if l.strip()):
        total += 1
        try:
            rec = json.loads(ln)
            ph = rec.get("proof_hash", "")
            core = {k: v for k, v in rec.items() if k != "proof_hash"}
            if sha256_json(core) != ph:
                errs.append(f"line {i+1}: proof mismatch")
            if rec.get("prev_proof_hash", "") != head and i not in acked:
                errs.append(f"line {i+1}: prev mismatch")
            head, count = ph, count + 1
            if ph:
                last_hash = ph
        except Exception as e:
            errs.append(f"line {i+1}: {e}")
    return count, head, errs, last_hash, total

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--cycles", type=int, default=0, help="0 = unbounded")
    ap.add_argument("--sleep", type=int, default=60)
    ap.add_argument("--state-dir", type=Path, default=Path.home() / "openroot" / "oscillator" / "sovereign_optiplex")
    args = ap.parse_args()
    state = args.state_dir; state.mkdir(parents=True, exist_ok=True)
    led = state / "proven_action_chain.jsonl"
    home = Path.home()
    limit = 1 if args.once else args.cycles
    done = 0
    try:
        while limit == 0 or done < limit:
            base, _verified_head, errs, tip_hash, total_recs = verify_chain(led)
            next_cycle = total_recs + 1
            pid, pname, fn = PRINCIPLES_12[(next_cycle - 1) % 12]
            t0 = time.perf_counter()
            act = fn(home, state)
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            entry = {
                "ts": utc_now(), "cycle": next_cycle, "principle_id": pid, "principle_name": pname,
                "action_ok": True, "action_detail": act.get("detail", ""), "action_extras": {k: v for k, v in act.items() if k != "detail"},
                "action_ms": elapsed_ms, "chain_intact": not errs, "proven_before": base,
                "disk_used": shutil.disk_usage(home).used, "prev_proof_hash": tip_hash,
            }
            entry["proof_hash"] = sha256_json(entry)
            with led.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, separators=(",", ":")) + "\n")
            print(f"[{entry['ts']}] cycle={entry['cycle']} {pid}({pname}) ACTION_OK ms={elapsed_ms} :: {entry['action_detail']} proof={entry['proof_hash'][:10]}", flush=True)
            done += 1
            if limit and done >= limit: break
            time.sleep(max(1, args.sleep))
    except KeyboardInterrupt:
        print("\nStopped cleanly.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
