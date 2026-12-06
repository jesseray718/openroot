#!/usr/bin/env python3
import argparse, hashlib, json, os, pathlib, platform, re, subprocess, sys, time, urllib.request
HOME = pathlib.Path.home()
ROOT = pathlib.Path(os.environ.get("OPENROOT", HOME / "openroot"))
BENCH = ROOT / "corpus/bench"
LOADER = ROOT / "bin/load_bundle_fts5.py"
DEFDB = os.environ.get("SAD_DB", str(HOME / "openroot_data/sad_tidbits_fts5.sqlite3"))
OLL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
STOP = set("the a an of to in on for and or is are was were what which how does do did with from by at as it its this that be can you we".split())

def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def H(o): return sha(json.dumps(o, sort_keys=True, separators=(",", ":")))
def words(s): return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) >= 3 and w not in STOP]

def retrieve(q, db, basis, limit):
    t = list(dict.fromkeys(re.findall(r"[a-z0-9_]{3,}", q.lower())))
    t = [x for x in t if x not in STOP]
    if not t: sys.exit("no searchable terms in question")
    cmd = [sys.executable, str(LOADER), "query", "--db", db, "--match", " OR ".join('"%s"' % x for x in t), "--limit", str(limit)]
    if basis: cmd += ["--basis", basis]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit("query failed: " + r.stderr[-300:])
    return t, json.loads(r.stdout[r.stdout.index("{"):])["results"]

def full_raw(row):
    pv = row.get("raw_preview", "")
    m = re.fullmatch(r"line_(\d+)", row.get("source", ""))
    p = pathlib.Path(row.get("entry_label", ""))
    if m and p.is_file():
        ls = p.read_text(errors="replace").splitlines(); n = int(m.group(1))
        for i in (n - 1, n):
            if 0 <= i < len(ls) and ls[i].startswith(pv[:60]): return ls[i], True
    return pv, False

def rerank(q, rows, P):
    qw = set(words(q)); scored = []
    for r in rows:
        lab = set(words(pathlib.Path(r.get("entry_label", "")).name + " " + r.get("action", "")))
        s = -float(r["bm25_score"]) + P["w_label"] * len(qw & lab)
        if r.get("epistemic_basis") != "measured": s *= P["hypo_penalty"]
        scored.append((s, r))
    scored.sort(key=lambda x: (-x[0], x[1]["tidbit_id"]))
    out, seen = [], set()
    for s, r in scored:
        k = sha(r.get("raw_preview", ""))
        if k in seen: continue
        seen.add(k)
        txt, ok = full_raw(r)
        out.append({"id": r["tidbit_id"], "label": pathlib.Path(r.get("entry_label", "")).name, "basis": r.get("epistemic_basis"),
                    "score": round(s, 4), "preview_sha": k, "text": txt, "full": ok})
        if len(out) >= P["top_k"]: break
    return out

def manifest(q, ev): return H({"q": sha(q), "ev": [[e["id"], e["preview_sha"]] for e in ev]})

def ask(model, prompt, n):
    body = json.dumps({"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0, "num_predict": n, "num_thread": 3}}).encode()
    req = urllib.request.Request(OLL + "/api/generate", body, {"Content-Type": "application/json"})
    t = time.time(); d = json.load(urllib.request.urlopen(req, timeout=900))
    return d["response"].strip(), round(time.time() - t, 1), d.get("eval_count")

def check(ans, ev):
    cites = {int(c) for c in re.findall(r"\[E(\d+)\]", ans)}
    etext = " ".join(e["text"] for e in ev)
    nums = set(re.findall(r"\d+(?:\.\d+)?", re.sub(r"\[E\d+\]", "", ans)))
    c = {"insufficient": ans.upper().startswith("INSUFFICIENT"), "cites_valid": bool(cites) and all(1 <= x <= len(ev) for x in cites),
         "numbers_unsupported": sorted(n for n in nums if n not in etext)}
    c["status"] = ("insufficient_evidence" if c["insufficient"] else "grounded_check_passed" if c["cites_valid"] and not c["numbers_unsupported"] else "failed_check")
    return c

def latest_prev():
    fs = sorted(BENCH.glob("*receipt-*.json"), key=lambda p: p.stat().st_mtime)
    for p in reversed(fs):
        try: return json.loads(p.read_text()).get("entry_hash")
        except Exception: continue
    return None

def cmd_ask(a):
    P = {"w_label": a.w_label, "hypo_penalty": 0.5, "top_k": a.top_k, "limit": a.limit, "basis": a.basis}
    t0 = time.time(); terms, rows = retrieve(a.question, a.db, a.basis, a.limit); ev = rerank(a.question, rows, P); rs = round(time.time() - t0, 2)
    print(f"retrieved {len(rows)} candidates -> kept {len(ev)} in {rs}s  full_text={sum(e['full'] for e in ev)}/{len(ev)}")
    for i, e in enumerate(ev, 1): print(f"  [E{i}] {e['score']:>8} {e['basis']:<26} {e['label']}  {e['text'][:70]!r}")
    if a.dry_retrieve or not ev: return
    dos = "# Dossier\n" + "\n".join(f"[E{i}] id={e['id']} basis={e['basis']} file={e['label']}\n{e['text'][:700]}\n" for i, e in enumerate(ev, 1))
    prompt = ("Answer the question using ONLY the evidence below. Cite evidence only as [E1], [E2], never by name; example: \"Foo took 5 s [E1].\" "
              "If the evidence does not contain the answer, reply exactly INSUFFICIENT.\n\n" + dos + "\nQuestion: " + a.question + "\nAnswer:")
    ans, asks, ntok = ask(a.model, prompt, a.num_predict); ck = check(ans, ev)
    print(f"\nANSWER ({asks}s, {ntok} tok): {ans}\nCHECKS: {json.dumps(ck)}")
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    entry = {"schema": "loop_e2e_v1", "ts": ts, "host": platform.node(), "question": a.question, "params": P, "bundle_ref": a.bundle_ref,
             "manifest_sha": manifest(a.question, ev), "evidence": [{k: e[k] for k in ("id", "label", "basis", "score", "preview_sha")} for e in ev],
             "dossier_sha": sha(dos), "model": a.model, "prompt_sha": sha(prompt), "answer": ans, "answer_sha": sha(ans), "checks": ck,
             "timings": {"retrieve_rerank_s": rs, "ask_s": asks}, "prev": latest_prev()}
    entry["entry_hash"] = H(entry); eh = entry["entry_hash"]
    BENCH.mkdir(parents=True, exist_ok=True)
    rp = BENCH / f"loop_e2e_receipt-{ts}.json"; rp.write_text(json.dumps(entry, indent=1, sort_keys=True))
    me = sha(pathlib.Path(__file__).read_text())[:16]
    L = [("LOOP_RETRIEVE", "measured", {"candidates": len(rows), "kept": len(ev), "manifest_sha": entry["manifest_sha"], "retrieve_rerank_s": rs, "params": P}, "line_1"),
         ("LOOP_ANSWER", "hypothesis_pending_bench", {"question": a.question, "answer": ans, "checks": ck, "ask_s": asks}, "line_2"),
         ("LOOP_SEALED", "measured", {"bundle_ref": a.bundle_ref, "dossier_sha": entry["dossier_sha"], "prev": entry["prev"]}, f"loop_e2e_v2.py (script sha256 {me})")]
    pw = BENCH / f"pathway_loop_e2e-{ts}-{eh[:12]}.jsonl"
    pw.write_text("\n".join(json.dumps({"action": x, "basis": b, "data": d, "destination": "pod_ledger", "entry_hash": eh, "source": s}, sort_keys=True) for x, b, d, s in L) + "\n")
    chk = json.loads(rp.read_text()); old = chk.pop("entry_hash"); print("SEALED entry_hash=" + eh[:16], "| verify:", H(chk) == old)
    print("receipt:", rp); print("pathway:", pw)

def cmd_replay(a):
    e = json.loads(pathlib.Path(a.receipt).read_text())
    if a.tamper: e["answer"] += " (edited)"
    eh = e.pop("entry_hash")
    if H(e) != eh: print("TAMPERED: entry_hash mismatch, refuse reuse"); sys.exit(2)
    t0 = time.time(); P = e["params"]; q = e["question"]
    _, rows = retrieve(q, a.db, P["basis"], P["limit"]); ev = rerank(q, rows, P)
    old = [(x["id"], x["preview_sha"]) for x in e["evidence"]]
    if a.simulate_stale: old[0] = (old[0][0], "0" * 64)
    new = [(x["id"], x["preview_sha"]) for x in ev]
    cand = {r["tidbit_id"]: sha(r.get("raw_preview", "")) for r in rows}
    bad = [i for i, s in old if cand.get(i) != s]
    v = "EXACT" if new == old else "PINNED" if not bad else "DIVERGED"
    ref = ("match" if a.bundle_ref == e["bundle_ref"] else f"differs (sealed={e['bundle_ref']} local={a.bundle_ref})") if a.bundle_ref else "not given"
    print(f"verdict={v} model_calls=0 wall={round(time.time() - t0, 2)}s bundle_ref={ref}")
    if v == "DIVERGED": print("evidence missing or changed:", bad, "-> revalidate with `ask`; do NOT reuse the sealed answer"); sys.exit(3)
    if v == "PINNED": print("ranking differs on this corpus but every pinned evidence row is intact")
    print(f"sealed answer ({e['checks']['status']}, not human-verified): {e['answer']}")

ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
x = sp.add_parser("ask"); x.add_argument("question"); x.add_argument("--db", default=DEFDB); x.add_argument("--basis", default="measured")
x.add_argument("--model", default="openroot-coder:latest"); x.add_argument("--num-predict", type=int, default=160)
x.add_argument("--w-label", type=float, default=2.0); x.add_argument("--top-k", type=int, default=6); x.add_argument("--limit", type=int, default=40)
x.add_argument("--bundle-ref", default=None); x.add_argument("--dry-retrieve", action="store_true"); x.set_defaults(f=cmd_ask)
y = sp.add_parser("replay"); y.add_argument("receipt"); y.add_argument("--db", default=DEFDB); y.add_argument("--bundle-ref", default=None)
y.add_argument("--tamper", action="store_true"); y.add_argument("--simulate-stale", action="store_true"); y.set_defaults(f=cmd_replay)
a = ap.parse_args(); a.f(a)
