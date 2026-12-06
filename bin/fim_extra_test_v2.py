import json, time, urllib.request
URL = "http://127.0.0.1:8012/infill"
def chunk(i):
    body = "\n".join(f"def helper_{i}_{j}(x):\n    return x * {i} + {j}" for j in range(6))
    return {"filename": f"shared_{i}.py", "text": body}
def call(extra, tag):
    p = {"input_prefix": "def total(xs):\n    s = 0\n    for x in xs:\n", "input_suffix": "\n    return s\n",
         "input_extra": extra, "n_predict": 16, "temperature": 0, "cache_prompt": True}
    t = time.time()
    r = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(p).encode(), {"Content-Type": "application/json"}), timeout=300)
    d = json.load(r); tm = d.get("timings", {})
    print(f"{tag:22s} wall={time.time()-t:6.1f}s processed={tm.get('prompt_n')} cached={d.get('tokens_cached')}")
base = [chunk(i) for i in range(5)]
call(base, "cold (5 chunks)")
call(base, "identical repeat")
call(base + [chunk(5)], "append chunk")
call(base[1:] + [chunk(5)], "drop oldest chunk")
call(base[1:] + [dict(chunk(5), text=chunk(5)["text"] + "\n# edited")], "edit newest chunk")
call([dict(base[1], text=base[1]["text"] + "\n# edited")] + base[2:] + [chunk(5)], "edit oldest (again)")
