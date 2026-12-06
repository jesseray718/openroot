#!/usr/bin/env python3
import argparse, hashlib, json, math, os, shutil, subprocess, sys, time, urllib.error, urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PRINCIPLES_12: List[Tuple[str, str]] = [
    ("P01", "Observe and Interact"),
    ("P02", "Catch and Store Energy"),
    ("P03", "Obtain a Yield"),
    ("P04", "Apply Self-Regulation and Accept Feedback"),
    ("P05", "Use and Value Renewable Resources and Services"),
    ("P06", "Produce No Waste"),
    ("P07", "Design from Patterns to Details"),
    ("P08", "Integrate Rather Than Segregate"),
    ("P09", "Use Small and Slow Solutions"),
    ("P10", "Use and Value Diversity"),
    ("P11", "Use Edges and Value the Marginal"),
    ("P12", "Creatively Use and Respond to Change"),
]

ECOSYSTEM_REPOS = [
    "openroot", "une", "aerocement", "black-locust-rmh", "wisdom-scaffold",
    "openroot-thesis", "openroot-dossier", "openroot-canon", "renaissance-protocol",
]

def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()

def merkle_root(hashes: List[str]) -> str:
    if not hashes:
        return "0" * 64
    level = sorted(hashes)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        level = [sha256_bytes((level[i] + level[i + 1]).encode("utf-8")) for i in range(0, len(level), 2)]
    return level[0]

@dataclass
class MicroOscillator:
    name: str
    gain: float = 1.0
    base_interval_s: int = 30
    min_interval_s: int = 5
    max_interval_s: int = 600
    interval_s: int = 30
    cycle: int = 0

    def clone(self, new_name: str) -> "MicroOscillator":
        return MicroOscillator(new_name, self.gain, self.base_interval_s, self.min_interval_s, self.max_interval_s, self.interval_s, 0)

    def tune(self, pressure: float, success: bool, latency_ms: float) -> Dict[str, Any]:
        self.cycle += 1
        prev = self.gain
        delta = 0.06 if (success and pressure < 0.80 and latency_ms < 2500.0) else -0.10
        if pressure >= 0.90:
            delta -= 0.08
        self.gain = round(max(0.25, min(3.0, self.gain + delta)), 4)
        p_scale = max(0.5, min(1.75, 1.0 + (0.60 - pressure) * 0.6))
        g_scale = max(0.5, min(1.5, 1.0 / max(0.5, self.gain)))
        self.interval_s = int(max(self.min_interval_s, min(self.max_interval_s, round(self.base_interval_s * p_scale * g_scale))))
        return {"osc": self.name, "cycle": self.cycle, "gain": self.gain, "gain_delta": round(self.gain - prev, 4), "interval_s": self.interval_s}

class PathSnapshotEngine:
    def __init__(self, roots: List[Path], max_files: int = 4000, max_hash_bytes: int = 262144) -> None:
        self.roots = roots
        self.max_files = max_files
        self.max_hash_bytes = max_hash_bytes

    def capture(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        entries: List[Dict[str, Any]] = []
        leaf_hashes: List[str] = []
        prune = {".git", "__pycache__", "node_modules", ".venv", "venv", ".cache"}
        for root in self.roots:
            if not root.exists():
                continue
            for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
                dirnames[:] = sorted(d for d in dirnames if d not in prune)
                for fn in sorted(filenames):
                    if len(entries) >= self.max_files:
                        break
                    fp = Path(dirpath) / fn
                    try:
                        st = fp.lstat()
                    except OSError:
                        continue
                    if not os.path.isfile(fp):
                        continue
                    size = int(st.st_size)
                    mtime = round(float(st.st_mtime), 3)
                    if size <= self.max_hash_bytes:
                        try:
                            digest = sha256_bytes(fp.read_bytes())
                        except OSError:
                            digest = "unreadable"
                    else:
                        digest = f"large:{size}:{mtime}"
                    rec = {"path": str(fp), "size": size, "mtime": mtime, "digest": digest}
                    entries.append(rec)
                    leaf_hashes.append(sha256_json(rec))
                if len(entries) >= self.max_files:
                    break
        return {
            "ts": utc_now(),
            "roots": [str(r) for r in self.roots],
            "file_count": len(entries),
            "total_bytes": sum(e["size"] for e in entries),
            "snapshot_root": merkle_root(leaf_hashes),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

class ToolAuthority:
    def __init__(self, search_roots: List[Path]) -> None:
        self.search_roots = search_roots

    def _git(self, args: List[str], cwd: Path) -> Tuple[int, str]:
        try:
            p = subprocess.run(["git"] + args, cwd=str(cwd), capture_output=True, text=True, timeout=3)
            return p.returncode, (p.stdout or p.stderr or "").strip()[:300]
        except Exception as exc:
            return 1, str(exc)[:150]

    def collect(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        usage = shutil.disk_usage(Path.home())
        disk_used_ratio = round((usage.used / usage.total) if usage.total else 0.0, 4)
        disk_free_gb = round(usage.free / (1024**3), 2)
        mem_avail_mb: Optional[float] = None
        try:
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemAvailable:"):
                    mem_avail_mb = round(float(line.split()[1]) / 1024.0, 1)
                    break
        except OSError:
            pass
        load_1m: Optional[float] = round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else None
        repos: Dict[str, Any] = {}
        for root in self.search_roots:
            if not root.exists():
                continue
            for name in ECOSYSTEM_REPOS:
                d = root / name
                if d.exists() and name not in repos:
                    rc, head = self._git(["rev-parse", "--short", "HEAD"], d)
                    _, dirty = self._git(["status", "--porcelain"], d)
                    repos[name] = {"path": str(d), "git_ok": rc == 0, "head": head if rc == 0 else "non-git", "dirty_lines": len(dirty.splitlines()) if dirty else 0}
        payload = {"disk_free_gb": disk_free_gb, "disk_used_ratio": disk_used_ratio, "mem_avail_mb": mem_avail_mb, "load_1m": load_1m, "repos": repos, "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}
        payload["authority_hash"] = sha256_json(payload)
        return payload

class OfflineCoderBridge:
    def __init__(self, endpoint: str = "http://127.0.0.1:8080", model: str = "qwen3-coder", timeout_s: float = 60.0) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s

    def synthesize(self, p_code: str, p_name: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.perf_counter()
        prompt = (
            f"Principle: {p_code} ({p_name})\nSnapshot: {ctx.get('snapshot_root')}\n"
            f"Authority: {ctx.get('authority_hash')}\nProven: {ctx.get('proven_count')}\n"
            f"DiskUsed: {ctx.get('disk_used_ratio')}, MemAvailMB: {ctx.get('mem_avail_mb')}\n"
            f"Repos: {sorted(ctx.get('repos', {}).keys())}\n"
            "Emit one concise engineering action (<= 40 words)."
        )
        body = {"model": self.model, "messages": [{"role": "system", "content": "Concise systems engineer."}, {"role": "user", "content": prompt}], "max_tokens": 110, "temperature": 0.2}
        try:
            req = urllib.request.Request(f"{self.endpoint}/v1/chat/completions", data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                if txt:
                    return {"source": f"llama.cpp:{self.endpoint}", "ok": True, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2), "directive": txt, "digest": sha256_bytes(txt.encode("utf-8"))}
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            pass
        fb = f"[{p_code} {p_name}] proven={ctx.get('proven_count')} disk_used={ctx.get('disk_used_ratio')} repos={len(ctx.get('repos', {}))} -> verify {str(ctx.get('snapshot_root'))[:12]}"
        return {"source": "deterministic-fallback", "ok": False, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2), "directive": fb, "digest": sha256_bytes(fb.encode("utf-8"))}

class ProvenProofLedger:
    def __init__(self, ledger_path: Path, worklog_path: Path) -> None:
        self.ledger_path = ledger_path
        self.worklog_path = worklog_path
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.worklog_path.parent.mkdir(parents=True, exist_ok=True)

    def verify_existing(self) -> Tuple[int, str, List[str]]:
        count = 0
        head = "0" * 64
        errs: List[str] = []
        if not self.ledger_path.exists():
            return 0, head, errs
        for idx, ln in enumerate([x for x in self.ledger_path.read_text(encoding="utf-8").splitlines() if x.strip()]):
            try:
                rec = json.loads(ln)
                proof = rec.get("proof_hash", "")
                if rec.get("prev_proof_hash", "") != head:
                    errs.append(f"line {idx+1}: prev_proof_hash mismatch")
                    break
                core = {k: v for k, v in rec.items() if k != "proof_hash"}
                if sha256_json(core) != proof:
                    errs.append(f"line {idx+1}: proof_hash mismatch")
                    break
                count += 1
                head = proof
            except Exception as exc:
                errs.append(f"line {idx+1}: {exc}")
                break
        return count, head, errs

    def append_turn(self, turn_idx: int, principle: Tuple[str, str], snap: Dict[str, Any], auth: Dict[str, Any], coder: Dict[str, Any], oscs: Dict[str, Any]) -> Dict[str, Any]:
        proven_before, prev_proof, errs = self.verify_existing()
        intact = len(errs) == 0
        headroom = max(0.0, 1.0 - float(auth.get("disk_used_ratio", 0.5)))
        coherence = round(max(0.0, min(1.0, 0.55 * headroom + 0.45 * (1.0 if coder.get("ok") else 0.75))), 4)
        superlinear = round(1.0 + math.log1p(proven_before) * (0.25 + coherence), 4)
        entry: Dict[str, Any] = {
            "ts": utc_now(), "turn": turn_idx, "principle_id": principle[0], "principle_name": principle[1],
            "chain_intact": intact, "chain_errors": errs, "proven_before": proven_before,
            "proven_after": proven_before + (1 if intact else 0), "coherence": coherence,
            "superlinear_factor": superlinear, "snapshot_root": snap["snapshot_root"],
            "snapshot_files": snap["file_count"], "authority_hash": auth["authority_hash"],
            "coder_source": coder["source"], "coder_digest": coder["digest"], "oscillators": oscs,
            "prev_proof_hash": prev_proof,
        }
        entry["proof_hash"] = sha256_json(entry)
        if intact:
            with self.ledger_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, separators=(",", ":")) + "\n")
        with self.worklog_path.open("a", encoding="utf-8") as wf:
            wf.write(json.dumps({"ts": entry["ts"], "turn": turn_idx, "principle": f"{principle[0]}: {principle[1]}", "superlinear_factor": superlinear, "proof_hash": entry["proof_hash"], "directive": coder["directive"]}, separators=(",", ":")) + "\n")
        return entry

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--turns", type=int, default=1)
    ap.add_argument("--sleep", type=int, default=10)
    ap.add_argument("--llm-url", default="http://127.0.0.1:8080")
    ap.add_argument("--model", default="qwen3-coder")
    ap.add_argument("--state-dir", type=Path, default=Path.home() / "openroot" / "oscillator" / "sovereign_optiplex")
    args = ap.parse_args()

    home = Path.home()
    roots = [home / "openroot" / "oscillator" / "sovereign_optiplex", home / "openroot", home]
    snap_eng = PathSnapshotEngine(roots=roots)
    auth_eng = ToolAuthority(search_roots=roots + [Path("/opt"), Path("/srv")])
    coder_eng = OfflineCoderBridge(endpoint=args.llm_url, model=args.model)
    ledger = ProvenProofLedger(args.state_dir / "proven_proof_chain.jsonl", args.state_dir / "worklog_12p.jsonl")

    m_osc = MicroOscillator("master", base_interval_s=args.sleep)
    s_osc, a_osc, c_osc = m_osc.clone("snapshot"), m_osc.clone("authority"), m_osc.clone("coder")

    proven_base, _, _ = ledger.verify_existing()
    limit = 1 if args.once else args.turns
    done = 0
    try:
        while limit == 0 or done < limit:
            turn = proven_base + done + 1
            p = PRINCIPLES_12[(turn - 1) % len(PRINCIPLES_12)]
            snap = snap_eng.capture()
            ts = s_osc.tune(min(1.0, snap["file_count"] / 4000.0), bool(snap["snapshot_root"]), snap["elapsed_ms"])
            auth = auth_eng.collect()
            ta = a_osc.tune(float(auth["disk_used_ratio"]), True, auth["elapsed_ms"])
            ctx = {"snapshot_root": snap["snapshot_root"], "authority_hash": auth["authority_hash"], "proven_count": proven_base + done, "disk_used_ratio": auth["disk_used_ratio"], "mem_avail_mb": auth["mem_avail_mb"], "repos": auth["repos"]}
            coder = coder_eng.synthesize(p[0], p[1], ctx)
            tc = c_osc.tune(0.25 if coder["ok"] else 0.75, coder["ok"], coder["latency_ms"])
            entry = ledger.append_turn(turn, p, snap, auth, coder, {"snapshot": ts, "authority": ta, "coder": tc})
            print(f"[{entry['ts']}] turn={entry['turn']} {entry['principle_id']}({entry['principle_name']}) proven={entry['proven_after']} superlinear={entry['superlinear_factor']} coh={entry['coherence']} snap={entry['snapshot_root'][:10]} proof={entry['proof_hash'][:10]} coder={coder['source']}", flush=True)
            done += 1
            if limit != 0 and done >= limit:
                break
            time.sleep(max(1, min(args.sleep, tc["interval_s"])))
    except KeyboardInterrupt:
        print("\nStopped cleanly.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
