#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""kernel_probe_v1.py - measure the locally installed Ollama models on THIS machine, one at a time.
Dry run unless --live. Never pulls, deletes or edits models; writes only under --out.
Measured (basis=measured): cold load seconds, warm decode tok/s, prompt tok/s, approximate RAM delta,
package joules from RAPL when readable (counter wrap handled; units are microjoules).
Skipped with a stated reason: cloud/remote models, embedding models, models that do not fit MemAvailable."""
import argparse, hashlib, json, os, sqlite3, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

RAPL_FALLBACK_RANGE_UJ = 262143328850
PROMPT_COLD = "Write a bash function named safe_copy that copies a file to a destination only if the destination does not exist, prints COPIED or SKIPPED, and returns 0 either way. Output only code."
PROMPT_WARM = "In three sentences, explain what a Merkle root proves and what it does not prove."
RECIPE = "blake2b256_compactjson_v1"


def b2(s):
    return hashlib.blake2b(s.encode("utf-8"), digest_size=32).hexdigest()


def http(base, path, body=None, timeout=300):
    url = base.rstrip("/") + path
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read()), None
    except urllib.error.HTTPError as e:
        return None, "HTTP %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:300])
    except Exception as e:
        return None, "%s: %s" % (type(e).__name__, e)


def mem_available_mb():
    for ln in open("/proc/meminfo"):
        if ln.startswith("MemAvailable:"):
            return int(ln.split()[1]) // 1024
    return None


def rapl_uj():
    for cmd in (["/usr/local/bin/rapl_read.sh"], ["sudo", "-n", "/usr/local/bin/rapl_read.sh"]):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if r.returncode == 0 and r.stdout.strip().isdigit():
                return int(r.stdout.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
    return None


def rapl_range_uj():
    try:
        return int(Path("/sys/class/powercap/intel-rapl:0/max_energy_range_uj").read_text())
    except Exception:
        return RAPL_FALLBACK_RANGE_UJ


def classify(m, max_gb, avail_mb):
    name, size = m.get("name", ""), int(m.get("size") or 0)
    d = m.get("details") or {}
    if m.get("remote_host") or name.endswith(("-cloud", ":cloud")):
        return "SKIP_REMOTE", "remote/cloud model; offline-first policy"
    if "embed" in name or d.get("family") in ("nomic-bert", "bert"):
        return "SKIP_EMBEDDING", "embedding model; not a generation probe"
    if size and size > max_gb * 1024 ** 3:
        return "SKIP_OVER_CAP", "size %.2f GB over --max-gb %.1f" % (size / 1024 ** 3, max_gb)
    need = size / 1048576 * 1.2 + 1500
    if avail_mb is not None and need > avail_mb:
        return "SKIP_NO_FIT", "needs ~%d MB, MemAvailable %d MB" % (need, avail_mb)
    return "PROBE", ""


def one_call(base, model, prompt, n, think_off):
    body = {"model": model, "prompt": prompt, "stream": False, "keep_alive": "5m",
            "options": {"temperature": 0, "num_predict": n, "num_ctx": 2048, "seed": 1}}
    if think_off:
        body["think"] = False
    t0 = time.time()
    out, err = http(base, "/api/generate", body, timeout=900)
    return out, err, time.time() - t0


def probe_model(base, m, n):
    name = m["name"]
    show, _ = http(base, "/api/show", {"model": name}, timeout=30)
    think_off = bool(show and "thinking" in (show.get("capabilities") or []))
    mem0, e0, rng = mem_available_mb(), rapl_uj(), rapl_range_uj()
    cold, err, wall_c = one_call(base, name, PROMPT_COLD, n, think_off)
    if err:
        return {"status": "ERROR", "error_body": err}
    mem1 = mem_available_mb()
    warm, err, wall_w = one_call(base, name, PROMPT_WARM, n, think_off)
    e1 = rapl_uj()
    http(base, "/api/generate", {"model": name, "keep_alive": 0}, timeout=60)
    if err:
        return {"status": "ERROR", "error_body": err}
    ns = lambda d, k: (d.get(k) or 0) / 1e9
    tps = lambda d: round(d.get("eval_count", 0) / ns(d, "eval_duration"), 2) if ns(d, "eval_duration") else None
    energy = round(((e1 - e0) % rng) / 1e6, 2) if (e0 is not None and e1 is not None) else None
    return {"status": "OK", "think_param": False if think_off else None,
            "cold_load_s": round(ns(cold, "load_duration"), 2), "cold_wall_s": round(wall_c, 2),
            "warm_tok_s": tps(warm), "cold_tok_s": tps(cold),
            "prompt_tok_s": round(warm.get("prompt_eval_count", 0) / ns(warm, "prompt_eval_duration"), 2) if ns(warm, "prompt_eval_duration") else None,
            "eval_count": warm.get("eval_count"), "warm_wall_s": round(wall_w, 2),
            "mem_delta_mb": (mem0 - mem1) if (mem0 is not None and mem1 is not None) else None,
            "energy_j_both_calls": energy, "energy_unit_note": "joules from microjoule counter, wrap-corrected"}


def append_chain(path, rec):
    prev = None
    if path.exists():
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        if lines:
            prev = json.loads(lines[-1]).get("ph")
    rec = dict(rec, hash_recipe=RECIPE, prev=prev)
    rec["ph"] = b2(json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--base", default=os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434"))
    ap.add_argument("--models", default="", help="comma list; default = all installed")
    ap.add_argument("--tokens", type=int, default=96)
    ap.add_argument("--max-gb", type=float, default=10.0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    root = Path(os.environ.get("OPENROOT", str(Path.home() / "openroot")))
    out = Path(a.out) if a.out else root / "data" / "kernel"
    tags, err = http(a.base, "/api/tags", timeout=15)
    if err:
        print("OLLAMA_UNREACHABLE", err); return 2
    ver, _ = http(a.base, "/api/version", timeout=10)
    want = [x.strip() for x in a.models.split(",") if x.strip()]
    models = sorted(tags.get("models", []), key=lambda m: int(m.get("size") or 0))
    if want:
        models = [m for m in models if m["name"] in want]
    avail = mem_available_mb()
    plan = [(m, *classify(m, a.max_gb, avail)) for m in models]
    print("MEM_AVAILABLE_MB=%s MODELS=%d" % (avail, len(plan)))
    for m, st, why in plan:
        print("  %-14s %-28s %6.2f GB %s" % (st, m["name"], int(m.get("size") or 0) / 1024 ** 3, why))
    if not a.live:
        print("DRY-RUN OK - add --live (one model at a time, each ~1-3 min on CPU)"); return 0
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(out / "kernel_probe.db")
    db.execute("""CREATE TABLE IF NOT EXISTS probe(ts TEXT, model TEXT, size_bytes INT, status TEXT, reason TEXT,
        cold_load_s REAL, warm_tok_s REAL, prompt_tok_s REAL, mem_delta_mb INT, energy_j REAL, think_param TEXT,
        error_body TEXT, ollama_version TEXT, basis TEXT, prompt_cold_sha256 TEXT, prompt_warm_sha256 TEXT)""")
    chain = out / "kernel_probe.jsonl"
    sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
    for m, st, why in plan:
        res = {"status": st, "reason": why}
        if st == "PROBE":
            print("PROBING", m["name"], flush=True)
            res.update(probe_model(a.base, m, a.tokens))
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "model": m["name"],
               "size_bytes": int(m.get("size") or 0), "ollama_version": (ver or {}).get("version"),
               "basis": "measured" if res.get("status") == "OK" else "not_measured",
               "prompt_cold_sha256": sha(PROMPT_COLD), "prompt_warm_sha256": sha(PROMPT_WARM), **res}
        append_chain(chain, rec)
        db.execute("INSERT INTO probe VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (rec["ts"], rec["model"], rec["size_bytes"], rec["status"], rec.get("reason", ""), rec.get("cold_load_s"),
                    rec.get("warm_tok_s"), rec.get("prompt_tok_s"), rec.get("mem_delta_mb"), rec.get("energy_j_both_calls"),
                    str(rec.get("think_param")), rec.get("error_body"), rec["ollama_version"], rec["basis"],
                    rec["prompt_cold_sha256"], rec["prompt_warm_sha256"]))
        db.commit()
        print("  %-26s %-14s warm_tok_s=%s load_s=%s ram_mb=%s J=%s" % (rec["model"], rec["status"], rec.get("warm_tok_s"),
              rec.get("cold_load_s"), rec.get("mem_delta_mb"), rec.get("energy_j_both_calls")))
    db.close()
    print("CHAIN=%s sha256=%s" % (chain, hashlib.sha256(chain.read_bytes()).hexdigest()[:16]))
    print("KERNEL_PROBE_COMPLETE"); return 0


if __name__ == "__main__":
    sys.exit(main())
