import json, time, urllib.request
URL = "http://127.0.0.1:8012/infill"
def chunk(i):
    body = "\n".join(f"def helper_{i}_{j}(x):\n    return x * {i} + {j}  # shared work item {i}" for j in range(12))
    return {"filename": f"shared_{i}.py", "text": body}
def call(extra, tag):
    p = {"input_prefix": "def total(xs):\n    s = 0\n    for x in xs:\n", "input_suffix": "\n    return s\n",
         "input_extra": extra, "n_predict": 16, "temperature": 0, "cache_prompt": True}
    t = time.time()
    r = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(p).encode(), {"Content-Type": "application/json"}), timeout=300)
    d = json.load(r); tm = d.get("timings", {})
    print(f"{tag:22s} wall={time.time()-t:6.1f}s processed={tm.get('prompt_n')} cached={d.get('tokens_cached')} prompt_ms={tm.get('prompt_ms')}")
base = [chunk(i) for i in range(8)]
call(base, "cold")
call(base, "identical repeat")
call(base + [chunk(8)], "append chunk")
edited = [dict(base[0], text=base[0]["text"] + "\n# edited")] + base[1:] + [chunk(8)]
call(edited, "edit oldest chunk")
call(base[1:] + [chunk(8)], "drop oldest chunk")
