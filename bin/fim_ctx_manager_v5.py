import os, argparse, json, sys, time, pathlib, urllib.request
BASE = pathlib.Path(os.environ.get("FIM_CTX_DIR", str(pathlib.Path.home() / "openroot/workareas/fim_ctx2")))
LOG, ST = BASE / "log.jsonl", BASE / "state.json"
HI, LO, HARD = 1500, 900, 1800
BUSY = 0.35
DEFER_RATIO = 0.33

def post(server, path, payload, timeout=300):
    req = urllib.request.Request(server + path, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))

def ntok(server, text):
    try:
        return len(post(server, "/tokenize", {"content": text}, 30)["tokens"])
    except Exception:
        return len(text) // 3 + 1

def records():
    if not LOG.exists():
        return []
    return [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]

def split(recs):
    entries = [r for r in recs if r.get("type", "entry") == "entry"]
    gone = {r["target"] for r in recs if r.get("type") == "unpin"}
    pinned = [e for e in entries if e.get("pinned") and e["seq"] not in gone]
    return entries, pinned

def get_start():
    return json.loads(ST.read_text())["start"] if ST.exists() else 0

def cpu_busy():
    def rd():
        v = list(map(int, open("/proc/stat").readline().split()[1:]))
        return sum(v), v[3] + v[4]
    t1, i1 = rd(); time.sleep(1); t2, i2 = rd()
    return 1 - (i2 - i1) / max(1, t2 - t1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://127.0.0.1:8012")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("append")
    a.add_argument("--agent", required=True)
    a.add_argument("--file", required=True)
    a.add_argument("--text")
    a.add_argument("--pin", action="store_true")
    u = sub.add_parser("unpin")
    u.add_argument("--seq", type=int, required=True)
    sub.add_parser("status")
    i = sub.add_parser("infill")
    i.add_argument("--prefix", required=True)
    i.add_argument("--suffix", default="")
    i.add_argument("--n", type=int, default=64)
    i.add_argument("--no-slide", action="store_true")
    i.add_argument("--force-slide", action="store_true")
    args = ap.parse_args()
    BASE.mkdir(parents=True, exist_ok=True)
    recs = records()
    entries, pinned = split(recs)
    start = get_start()
    last_seen = json.loads(ST.read_text()).get("last_seen", -1) if ST.exists() else -1

    if args.cmd == "append":
        text = args.text if args.text is not None else sys.stdin.read()
        e = {"type": "entry", "seq": len(entries), "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "agent": args.agent, "filename": args.file, "text": text,
             "tokens": ntok(args.server, text), "pinned": args.pin}
        with open(LOG, "a") as f:
            f.write(json.dumps(e) + "\n")
        note = " (pinned: next infill re-prefills everything after it)" if args.pin else ""
        print(f"appended seq={e['seq']} tokens={e['tokens']} agent={args.agent}{note}")
        return
    if args.cmd == "unpin":
        with open(LOG, "a") as f:
            f.write(json.dumps({"type": "unpin", "target": args.seq, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
        print(f"unpinned seq={args.seq} (appended record)")
        return

    pin_ids = {e["seq"] for e in pinned}
    rolling = [e for e in entries if e["seq"] >= start and e["seq"] not in pin_ids]
    pin_tok = sum(e["tokens"] for e in pinned)
    total = pin_tok + sum(e["tokens"] for e in rolling)
    if args.cmd == "status":
        print(f"entries={len(entries)} pinned={len(pinned)}({pin_tok} tok) window_start={start} "
              f"rolling={len(rolling)} window_tokens={total} slide_at>{HI} slide_to<={LO}")
        return

    if total > HI and not args.no_slide:
        busy = None if args.force_slide else cpu_busy()
        new_tok = sum(e["tokens"] for e in rolling if e["seq"] > last_seen)
        if busy is not None and busy > BUSY and total <= HARD and new_tok <= DEFER_RATIO * LO:
            print(f"DEFER slide: cpu busy {busy:.0%}, window_tokens={total}, new_tokens={new_tok} (hard limit {HARD})")
        else:
            old = start
            while total > LO and len(rolling) > 1:
                total -= rolling[0]["tokens"]
                rolling = rolling[1:]
            start = rolling[0]["seq"]
            ST.write_text(json.dumps({"start": start}))
            print(f"SLIDE start {old}->{start} window_tokens={total} pinned_kept={len(pinned)} new_tokens={new_tok} (expect full re-prefill)")
    win = pinned + rolling
    extra = [{"filename": f"{e['agent']}/{e['filename']}", "text": e["text"]} for e in win]
    t = time.time()
    d = post(args.server, "/infill", {"input_prefix": args.prefix, "input_suffix": args.suffix,
             "input_extra": extra, "n_predict": args.n, "temperature": 0, "cache_prompt": True})
    tm = d.get("timings", {})
    ST.write_text(json.dumps({"start": start, "last_seen": entries[-1]["seq"] if entries else -1}))
    print(f"wall={time.time()-t:.1f}s processed={tm.get('prompt_n')} cached={d.get('tokens_cached')} window_tokens={total}")
    print(d.get("content", ""))

main()
