import hashlib, json, pathlib, time
PREV = "6c592486f21c25a5b1880f2263727351f401c871aa60666d698f87b31494027c"
def h(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
body = {
    "event": "FIM_CTX_RESULTS", "basis": "operator_reported",
    "source": "terminal output pasted 2026-11-30 12:47-13:03 CST, transcribed not re-measured",
    "hardware": {"cpu": "Intel(R) Core(TM) i5-8500 CPU @ 3.00GHz", "cores": 6},
    "fim_server": {"model": "qwen2.5-coder-1.5b-q8_0", "args": "-c 4096 -t 2 -ngl 0 --cache-reuse 256"},
    "results": {
        "extra_budget_probe": {"cold": [2074, 44.8], "append_chunk": [2074, 45.1], "cached_total": 2078},
        "extra_cache_v2": {"cold": [596, 12.3], "repeat": [1, 0.4], "append": [139, 3.3],
                           "drop_oldest": [596, 12.0], "edit_newest": [30, 1.0], "edit_oldest": [482, 10.0]},
        "manager_v1_slide": {"window_tokens": [2143, 800], "processed": 851, "wall_s": 17.5, "fact_survived": False},
        "manager_v2_pinned_slide": {"window_tokens": [2110, 814], "processed": 871, "wall_s": 17.9, "fact_survived": True},
        "visibility": {"control": "1000000", "after_append": "4172", "append_processed": 31, "append_wall_s": 1.0},
    },
    "units": "results lists are [processed_tokens, wall_s]; window_tokens is [before, after]",
    "prev_hash": PREV,
}
entry = dict(body, entry_hash=h(body))
ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
out = pathlib.Path.home() / f"openroot/corpus/bench/fim_ctx_receipt-{ts}.json"
out.write_text(json.dumps(entry, indent=1, sort_keys=True))
chk = json.loads(out.read_text()); eh = chk.pop("entry_hash")
print("SEALED entry_hash=" + entry["entry_hash"][:16])
print("verify control:", h(chk) == eh)
chk["results"]["manager_v2_pinned_slide"]["fact_survived"] = False
print("tamper edited :", h(chk) == eh, "<- expect False")
print("saved:", out)
