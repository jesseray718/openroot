import json, os, subprocess, sys, threading, time, urllib.request
M = ["python3", os.path.expanduser("~/openroot/bin/fim_ctx_manager_v3.py")]
OLL = "http://127.0.0.1:11434"
def sh(*a, inp=None):
    return subprocess.run(M + list(a), input=inp, capture_output=True, text=True).stdout.strip()
def get(p):
    return json.load(urllib.request.urlopen(OLL + p, timeout=30))
model = sys.argv[1] if len(sys.argv) > 1 else max(get("/api/tags")["models"], key=lambda m: m["size"])["name"]
print("model:", model)
for i in range(5):
    body = "\n".join(f"def defer_{i}_{j}(x):\n    return x * {i} + {j}" for j in range(8))
    print(sh("append", "--agent", "filler2", "--file", "d.md", inp=body))
print(sh("status"))
def gen():
    d = json.dumps({"model": model, "prompt": "Write a long essay about rivers.", "stream": False,
                    "options": {"num_thread": 3, "num_predict": 150}}).encode()
    urllib.request.urlopen(urllib.request.Request(OLL + "/api/generate", d, {"Content-Type": "application/json"}), timeout=600).read()
th = threading.Thread(target=gen); th.start()
t0 = time.time()
while time.time() - t0 < 180 and not get("/api/ps").get("models"):
    time.sleep(1)
time.sleep(8)
print("--- infill while model generating ---")
print(sh("infill", "--prefix", "MAX_REQUESTS = ", "--suffix", "\n", "--n", "8"))
th.join()
print("--- infill after generation finished ---")
print(sh("infill", "--prefix", "MAX_REQUESTS = ", "--suffix", "\n", "--n", "8"))
