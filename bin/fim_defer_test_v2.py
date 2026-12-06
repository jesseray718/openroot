import json, os, re, subprocess, sys, threading, time, urllib.request
M = ["python3", os.path.expanduser("~/openroot/bin/fim_ctx_manager_v3.py")]
OLL = "http://127.0.0.1:11434"
def sh(*a, inp=None):
    return subprocess.run(M + list(a), input=inp, capture_output=True, text=True).stdout.strip()
def get(p):
    return json.load(urllib.request.urlopen(OLL + p, timeout=30))
def busy():
    def rd():
        v = list(map(int, open("/proc/stat").readline().split()[1:])); return sum(v), v[3] + v[4]
    t1, i1 = rd(); time.sleep(2); t2, i2 = rd()
    return 1 - (i2 - i1) / max(1, t2 - t1)
model = sys.argv[1] if len(sys.argv) > 1 else "openroot-coder:latest"
st = sh("status"); n = 0
while int(re.search(r"window_tokens=(\d+)", st).group(1)) <= 1500 and n < 10:
    body = "\n".join(f"def defer2_{n}_{j}(x):\n    return x * {n} + {j}" for j in range(8))
    sh("append", "--agent", "filler3", "--file", "e.md", inp=body); st = sh("status"); n += 1
print(st)
stop = threading.Event(); count = [0]
def gen():
    while not stop.is_set():
        d = json.dumps({"model": model, "prompt": "Count from 1 to 400, one number per line.", "stream": False,
                        "options": {"num_thread": 3, "num_predict": 150}}).encode()
        urllib.request.urlopen(urllib.request.Request(OLL + "/api/generate", d, {"Content-Type": "application/json"}), timeout=600).read()
        count[0] += 1
th = threading.Thread(target=gen); th.start()
t0 = time.time()
while time.time() - t0 < 180 and not get("/api/ps").get("models"):
    time.sleep(1)
time.sleep(6)
print("cpu busy before infill: %.0f%%" % (100 * busy()))
print("--- infill while model generating ---")
print(sh("infill", "--prefix", "MAX_REQUESTS = ", "--suffix", "\n", "--n", "8"))
stop.set(); th.join()
print("generations completed:", count[0])
