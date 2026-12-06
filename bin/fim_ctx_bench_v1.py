import hashlib, json, os, pathlib, re, subprocess, sys, threading, time, urllib.request
HOME = pathlib.Path.home()
MGR = HOME / "openroot/bin/fim_ctx_manager_v4.py"
BENCH = HOME / "openroot/corpus/bench"
SERVER, OLL = "http://127.0.0.1:8012", "http://127.0.0.1:11434"
model = next((a for a in sys.argv[1:] if not a.startswith("--")), "openroot-coder:latest")
skip_defer = "--no-defer" in sys.argv
ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
wd = HOME / f"openroot/workareas/fim_bench_{ts}"; wd.mkdir(parents=True)
env = dict(os.environ, FIM_CTX_DIR=str(wd))

def h(o): return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
def sha_file(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def post(url, payload, timeout=600):
    r = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=timeout))
def get(url): return json.load(urllib.request.urlopen(url, timeout=30))
def meminfo():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"): return int(l.split()[1]) // 1024
def busy():
    def rd():
        v = list(map(int, open("/proc/stat").readline().split()[1:])); return sum(v), v[3] + v[4]
    t1, i1 = rd(); time.sleep(2); t2, i2 = rd()
    return 1 - (i2 - i1) / max(1, t2 - t1)
def chunk(i):
    return {"filename": f"shared_{i}.py", "text": "\n".join(f"def helper_{i}_{j}(x):\n    return x * {i} + {j}" for j in range(6))}
def direct(extra):
    p = {"input_prefix": "def total(xs):\n    s = 0\n    for x in xs:\n", "input_suffix": "\n    return s\n",
         "input_extra": extra, "n_predict": 16, "temperature": 0, "cache_prompt": True}
    t = time.time(); d = post(SERVER + "/infill", p); tm = d.get("timings", {})
    return {"processed": tm.get("prompt_n"), "cached": d.get("tokens_cached"), "wall_s": round(time.time() - t, 1)}
def mgr(*a, inp=None):
    return subprocess.run(["python3", str(MGR), *a], input=inp, capture_output=True, text=True, env=env).stdout.strip()
def parse(out):
    m = re.search(r"wall=([\d.]+)s processed=(\d+) cached=(\d+) window_tokens=(\d+)\s*(.*)", out, re.S)
    act = "SLIDE" if "SLIDE" in out else "DEFER" if "DEFER" in out else "none"
    if not m: return {"action": act, "error": out[-200:]}
    return {"action": act, "wall_s": float(m[1]), "processed": int(m[2]), "cached": int(m[3]), "window_tokens": int(m[4]), "answer": m[5].strip()}
def wtok(): return int(re.search(r"window_tokens=(\d+)", mgr("status")).group(1))
Q = ("--prefix", "MAX_REQUESTS = ", "--suffix", "\n", "--n", "8")

res = {"mem_available_mib_start": meminfo()}
print("A: extra-context cache cases ...", flush=True)
direct([{"filename": "zz.py", "text": "zz = 1\n" * 40}])
base = [chunk(i) for i in range(5)]
ed = lambda c: dict(c, text=c["text"] + "\n# edited")
res["extra_cache"] = {
    "cold": direct(base), "repeat": direct(base), "append": direct(base + [chunk(5)]),
    "drop_oldest": direct(base[1:] + [chunk(5)]), "edit_newest": direct(base[1:] + [ed(chunk(5))]),
    "edit_oldest": direct([ed(base[1])] + base[2:] + [chunk(5)])}
print(json.dumps(res["extra_cache"]), flush=True)

print("B: pinned slide ...", flush=True)
ctrl = parse(mgr("infill", *Q))
mgr("append", "--agent", "planner", "--file", "config.md", "--pin", "--text", "# agreed limit\nMAX_REQUESTS = 4172\n")
for i in range(14):
    mgr("append", "--agent", "filler", "--file", "chunk.md", inp="\n".join(f"def filler_{i}_{j}(x):\n    return x * {i} + {j}" for j in range(8)))
before = wtok(); sl = parse(mgr("infill", *Q)); rp = parse(mgr("infill", *Q))
res["pinned_slide"] = {"control_answer": ctrl.get("answer"), "window_before": before, "slide": sl, "repeat": rp}
print(json.dumps(res["pinned_slide"]), flush=True)

print("C: deferred slide ...", flush=True)
try:
    if skip_defer: raise RuntimeError("--no-defer")
    get(OLL + "/api/ps")
    n = 0
    while wtok() <= 1500 and n < 12:
        mgr("append", "--agent", "filler3", "--file", "e.md", inp="\n".join(f"def d_{n}_{j}(x):\n    return x * {n} + {j}" for j in range(8))); n += 1
    pre = wtok(); stop = threading.Event(); cnt = {"ok": 0, "err": 0}
    def gen():
        while not stop.is_set():
            try:
                post(OLL + "/api/generate", {"model": model, "prompt": "Count from 1 to 400, one number per line.", "stream": False,
                     "options": {"num_thread": 3, "num_predict": 150}}); cnt["ok"] += 1
            except Exception:
                cnt["err"] += 1; time.sleep(2)
    th = threading.Thread(target=gen); th.start()
    t0 = time.time()
    while time.time() - t0 < 180 and not get(OLL + "/api/ps").get("models"): time.sleep(1)
    time.sleep(6)
    cpu = round(100 * busy())
    dfr = parse(mgr("infill", *Q))
    stop.set(); th.join()
    idle = parse(mgr("infill", *Q))
    res["deferred_slide"] = {"model": model, "window_before": pre, "cpu_busy_pct": cpu, "generations": cnt, "while_busy": dfr, "after_idle": idle}
except Exception as e:
    res["deferred_slide"] = {"skipped": str(e)}
print(json.dumps(res["deferred_slide"]), flush=True)

ps = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout.splitlines()
srv = next((l for l in ps if "llama-server" in l and "8012" in l), "unknown")
cpu_name = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), "unknown")
files = sorted(BENCH.glob("fim_ctx_receipt-*.json"))
prev = json.loads(files[-1].read_text())["entry_hash"] if files else "6c592486f21c25a5b1880f2263727351f401c871aa60666d698f87b31494027c"
body = {"event": "FIM_CTX_BENCH", "basis": "measured",
        "source": "fim_ctx_bench_v1.py self-timed (script sha256 %s, manager sha256 %s)" % (sha_file(sys.argv[0])[:16], sha_file(MGR)[:16]),
        "hardware": {"cpu": cpu_name, "cores": os.cpu_count()},
        "fim_server": {"model": (re.search(r"-m (\S+)", srv) or [0, "unknown"])[1].split("/")[-1], "args": srv},
        "results": res, "units": "processed in tokens, wall_s in seconds, window_tokens in tokens, cpu_busy_pct in percent",
        "prev_hash": prev}
entry = dict(body, entry_hash=h(body))
out = BENCH / f"fim_ctx_receipt-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
out.write_text(json.dumps(entry, indent=1, sort_keys=True))
chk = json.loads(out.read_text()); eh = chk.pop("entry_hash")
print("SEALED entry_hash=" + entry["entry_hash"][:16])
print("verify control:", h(chk) == eh)
chk["results"]["extra_cache"]["cold"]["wall_s"] = 0.1
print("tamper edited :", h(chk) == eh, "<- expect False")
print("saved:", out)
