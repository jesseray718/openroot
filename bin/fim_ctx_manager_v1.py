import argparse, json, sys, time, pathlib, urllib.request
BASE = pathlib.Path.home() / "openroot/workareas/fim_ctx"
LOG, ST = BASE / "log.jsonl", BASE / "state.json"
HI, LO = 1500, 900

def post(server, path, payload, timeout=300):
    req = urllib.request.Request(server + path, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))

def ntok(server, text):
    try:
        return len(post(server, "/tokenize", {"content": text}, 30)["tokens"])
    except Exception:
        return len(text) // 3 + 1

def load():
    if not LOG.exists():
        return []
    return [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]

def get_start():
    return json.loads(ST.read_text())["start"] if ST.exists() else 0

def set_start(n):
    ST.write_text(json.dumps({"start": n}))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://127.0.0.1:8012")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("append")
    a.add_argument("--agent", required=True)
    a.add_argument("--file", required=True)
    a.add_argument("--text")
    sub.add_parser("status")
    i = sub.add_parser("infill")
    i.add_argument("--prefix", required=True)
    i.add_argument("--suffix", default="")
    i.add_argument("--n", type=int, default=64)
    i.add_argument("--no-slide", action="store_true")
    args = ap.parse_args()
    BASE.mkdir(parents=True, exist_ok=True)
    entries, start = load(), get_start()

    if args.cmd == "append":
        text = args.text if args.text is not None else sys.stdin.read()
        e = {"seq": len(entries), "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "agent": args.agent, "filename": args.file, "text": text, "tokens": ntok(args.server, text)}
        with open(LOG, "a") as f:
            f.write(json.dumps(e) + "\n")
        print(f"appended seq={e['seq']} tokens={e['tokens']} agent={args.agent}")
        return

    win = entries[start:]
    total = sum(e["tokens"] for e in win)
    if args.cmd == "status":
        print(f"entries={len(entries)} window_start={start} window_entries={len(win)} window_tokens={total} slide_at>{HI} slide_to<={LO}")
        return

    if total > HI and not args.no_slide:
        old = start
        while total > LO and start < len(entries) - 1:
            total -= entries[start]["tokens"]
            start += 1
        set_start(start)
        win = entries[start:]
        print(f"SLIDE start {old}->{start} window_tokens={total} (expect a full re-prefill on this request)")
    extra = [{"filename": f"{e['agent']}/{e['filename']}", "text": e["text"]} for e in win]
    t = time.time()
    d = post(args.server, "/infill", {"input_prefix": args.prefix, "input_suffix": args.suffix,
             "input_extra": extra, "n_predict": args.n, "temperature": 0, "cache_prompt": True})
    tm = d.get("timings", {})
    print(f"wall={time.time()-t:.1f}s processed={tm.get('prompt_n')} cached={d.get('tokens_cached')} window_tokens={total}")
    print(d.get("content", ""))

main()
