#!/usr/bin/env python3
"""errata_pod_v1.py - the cheater pod: every identified failure becomes a permanent case, pinned pod cells and a regression test. NO model calls.
  build  [--exam EXAM.jsonl|latest] [--prod workset|all] [--rounds 3] [--pin-heldout]
  pin    --q QUESTION --a ANSWER --why REASON [--bad TEXT]    add any mistake (a bad answer, a bounce, a miss) from any source
  verify [--prod workset|all]                                 re-test every case plus the dispatcher/bots contract; exit 1 on any miss
  status
Files in ~/openroot/state/errata/: cases.jsonl (append-only, hash-chained), errata.pod.sqlite3 (derived from the cases, rebuilt atomically), ledger.jsonl.
The pod is NOT wired into retrieval; wiring is a separate, explicit step.
'Unrepeatable' means: the exact question and its plural/tense variants always retrieve the pinned answer (verify fails if not). New paraphrases are not covered.
Held-out failures are logged, not pinned, unless --pin-heldout (a pinned question is no longer a fair test)."""
import argparse, datetime, glob, hashlib, json, os, re, sqlite3, subprocess, sys

H = os.path.expanduser("~")
for p in (os.path.join(H, "openroot", "bin"), H):
    sys.path.insert(0, p)
import bot_lab_v1 as L

G = L.G


def safe_prep(con):
    # gap_loop's prep, restricted to real fts5(...) tables (not fts5vocab) and test-queried first, so one odd pod cannot crash a run
    info = []
    for (t,) in con.execute("select name from sqlite_master where type='table' and lower(sql) like '%using fts5(%'").fetchall()[:3]:
        try:
            cols = [c[1] for c in con.execute('pragma table_info("%s")' % t) if c[1].lower() not in G.SKIP]
            if not cols:
                continue
            v = "temp.v%d" % len(info)
            try:
                con.execute('create virtual table %s using fts5vocab(main,"%s","row")' % (v, t))
                con.execute("select doc from %s where term=?" % v, ("zz",)).fetchone()
            except Exception:
                v = None
            con.execute('select rowid from "%s" where "%s" match ? limit 1' % (t, t), ('"zz"',)).fetchall()
            cut = " || ' ' || ".join("coalesce(\"%s\", '')" % c for c in cols)
            info.append((t, "substr(%s, 1, %d)" % (cut, G.SIZE + 100), v))
        except Exception:
            continue
    return info


G.prep = safe_prep


def all_pods():
    out = []
    for r in ("~/openroot/pods", "~/pods", "~/.local/state/openroot-fulltext-v2", "~/.local/state/openroot-fulltext-delta"):
        out += glob.glob(os.path.expanduser(r) + "/**/*.sqlite3", recursive=True)
    return sorted({p for p in out if not p.endswith(("-wal", "-shm", "-journal")) and "/openroot-lab/" not in p and "/staged/" not in p and "/errata/" not in p})


DIR = os.environ.get("ERRATA_DIR", os.path.join(H, "openroot", "state", "errata"))
CASES, LEDGER, POD = (os.path.join(DIR, n) for n in ("cases.jsonl", "ledger.jsonl", "errata.pod.sqlite3"))


def utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rows(path):
    return [json.loads(l) for l in open(path) if l.strip()] if os.path.exists(path) else []


def chain_ok(path):
    prev = "0" * 64
    for e in rows(path):
        h = e.pop("hash", None)
        if e.get("prev") != prev or sha(json.dumps(e, sort_keys=True).encode()) != h:
            return False
        prev = h
    return True


def append(path, kind, **kw):
    os.makedirs(DIR, exist_ok=True)
    r = rows(path)
    e = {"n": len(r) + 1, "utc": utc(), "kind": kind, "prev": r[-1]["hash"] if r else "0" * 64}
    e.update(kw)
    e["hash"] = sha(json.dumps(e, sort_keys=True).encode())
    with open(path, "a") as f:
        f.write(json.dumps(e, sort_keys=True) + "\n")
    return e


def prod_list(mode):
    if mode == "all":
        return all_pods()
    return [p for p in G.jload(os.path.join(H, "openroot-loop", "workset.json"), {"pods": []})["pods"] if os.path.exists(p)]


def qtext(q):
    return re.sub(r"[?]", "", q).strip()


def variants(c):
    out = [c["q"]]
    if c.get("file") and c.get("leaf"):
        kw = L.words(" ".join(c["leaf"].split(".")[-2:]))
        for kq in (kw, [L.inflect(w) for w in kw]):
            out.append("In %s, what is the %s?" % (" ".join(L.file_words(c["file"])), " ".join(kq)))
    return list(dict.fromkeys(out))


def cells(c):
    key = " ".join(L.words(c["leaf"].split(".")[-1])) if c.get("leaf") else ""
    out = [("errata#%s#a" % c["cid"], "%s: %s" % (key or qtext(c["q"]).lower(), c["answer"]))]
    for i, v in enumerate(variants(c)):
        out.append(("errata#%s#q%d" % (c["cid"], i), "%s %s: %s" % (qtext(v), key, c["answer"])))
    return out


def build_pod(cs):
    os.makedirs(DIR, exist_ok=True)
    tmp = POD + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.execute("create virtual table cells_fts using fts5(filepath, text)")
    con.execute("create table meta(key text primary key, value text)")
    n = 0
    for c in cs:
        for fp, tx in cells(c):
            con.execute("insert into cells_fts(filepath, text) values(?, ?)", (fp, tx))
            n += 1
    last = rows(CASES)[-1]["hash"] if rows(CASES) else ""
    con.execute("insert into meta values('cases_head', ?)", (last,))
    con.commit()
    con.close()
    os.replace(tmp, POD)
    return n


def case_items(cs):
    items = []
    for c in cs:
        for i, v in enumerate(variants(c)):
            must = c["must"] if c.get("must") else [G.norm(c["answer"])]
            items.append({"id": "%s-%d" % (c["cid"], i), "split": "dev", "q": v, "answer": c["answer"], "must": must, "bad": c.get("bad", ""), "cid": c["cid"]})
    return items


def searcher(mode):
    pods = ([POD] if os.path.exists(POD) else []) + prod_list(mode)
    return G.Pods(pods), len(pods)


def check(S, items):
    res, p95 = G.evaluate(S, items, "recall")
    bad = []
    for it in items:
        r = res[it["id"]]
        ans = L.strict_answer(S.search(it["q"]), it)
        ok = r["pass"] and ans is not None and G.norm(ans) == G.norm(it["answer"]) and not (it["bad"] and G.norm(it["bad"]) in G.norm(ans))
        if not ok:
            bad.append((it, ans, r["top"]))
    return bad, p95


def contract_check():
    d = os.path.join(H, "openroot", "bin", "crew_dispatch_v1.sh")
    b = os.path.join(H, "openroot", "bin", "bots_v1.py")
    if not (os.path.exists(d) and os.path.exists(b)):
        return [("dispatcher or bots_v1.py missing", False)]
    cmds = sorted(set(re.findall(r"\$BOTS\s+([a-z][a-z-]*)", open(d, errors="replace").read())))
    out = []
    for c in cmds:
        rc = subprocess.run(["python3", b, c, "--help"], capture_output=True, timeout=30).returncode
        out.append(("dispatcher calls bots_v1.py %s" % c, rc == 0))
    st = subprocess.run(["python3", b, "selftest"], capture_output=True, timeout=60)
    out.append(("bots_v1.py selftest", st.returncode == 0))
    return out


def cmd_build(a):
    exam = a.exam
    if exam == "latest":
        fs = sorted(glob.glob(os.path.join(H, "openroot-lab", "*", "exam.jsonl")))
        if not fs:
            sys.exit("no lab exam found - run bot_lab_v1.py first, or pass --exam PATH")
        exam = fs[-1]
    items = [json.loads(l) for l in open(exam) if l.strip()]
    known = {c["cid"] for c in rows(CASES)}
    print("exam %s: %d questions; %d cases already pinned" % (exam, len(items), len(known)))
    for rnd in range(1, a.rounds + 1):
        S, n = searcher(a.prod)
        res, p95 = G.evaluate(S, items, "recall")
        miss = [i for i in items if not res[i["id"]]["pass"]]
        new, held = [], []
        for i in miss:
            cid = sha((G.norm(i["q"]) + "|" + i["answer"]).encode())[:12]
            if cid in known:
                continue
            if i["split"] == "heldout" and not a.pin_heldout:
                held.append(i["id"])
                continue
            c = {"cid": cid, "source": "lab-exam:" + sha(open(exam, "rb").read())[:8], "category": "recall miss", "q": i["q"], "answer": i["answer"], "must": i["must"],
                 "file": i.get("file", ""), "leaf": i.get("leaf", ""), "why": "not retrievable in the top %d among %d pods (round %d); top=%s" % (G.K, n, rnd, ",".join(res[i["id"]]["top"])), "bad": ""}
            append(CASES, "CASE", **c)
            known.add(cid)
            new.append(cid)
        cs = [{k: v for k, v in e.items() if k not in ("n", "utc", "prev", "hash", "kind")} for e in rows(CASES)]
        cells_n = build_pod(cs)
        bad, p2 = check(*searcher(a.prod)[:1], case_items(cs)) if cs else ([], 0.0)
        append(LEDGER, "ROUND", round=rnd, pods=n, exam_miss=len(miss), new_cases=len(new), heldout_unpinned=held, cases=len(cs), cells=cells_n, still_failing=[b[0]["id"] for b in bad], p95_ms=p2)
        print("round %d: %d exam misses among %d pods -> %d new cases pinned (%d held-out misses left unpinned); %d cells; regression %d/%d pass; p95 %.1f ms" %
              (rnd, len(miss), n, len(new), len(held), cells_n, len(case_items(cs)) - len(bad), len(case_items(cs)), p2))
        for it, ans, top in bad[:5]:
            print("   STILL FAILING %s: %s | bot answer=%r top=%s" % (it["id"], it["q"][:60], ans, ",".join(top)))
        if not new and not bad:
            break
    print("pod:", POD, "sha256", sha(open(POD, "rb").read())[:16] if os.path.exists(POD) else "-")
    print("chains intact: cases=%s ledger=%s" % (chain_ok(CASES), chain_ok(LEDGER)))


def cmd_pin(a):
    cid = sha((G.norm(a.q) + "|" + a.a).encode())[:12]
    if cid in {c["cid"] for c in rows(CASES)}:
        sys.exit("already pinned: " + cid)
    append(CASES, "CASE", cid=cid, source="manual", category="manual", q=a.q, answer=a.a, must=[G.norm(a.a)], file="", leaf="", why=a.why, bad=a.bad or "")
    cs = [{k: v for k, v in e.items() if k not in ("n", "utc", "prev", "hash", "kind")} for e in rows(CASES)]
    print("pinned %s; pod now has %d cells" % (cid, build_pod(cs)))


def cmd_verify(a):
    cs = [{k: v for k, v in e.items() if k not in ("n", "utc", "prev", "hash", "kind")} for e in rows(CASES)]
    ok = chain_ok(CASES) and chain_ok(LEDGER)
    print("chains intact:", ok)
    fails = 0 if ok else 1
    for name, good in contract_check():
        print("  %-48s %s" % (name, "ok" if good else "FAIL"))
        fails += 0 if good else 1
    if cs and os.path.exists(POD):
        bad, p95 = check(*searcher(a.prod)[:1], case_items(cs))
        print("regression: %d/%d case questions pass (p95 %.1f ms)" % (len(case_items(cs)) - len(bad), len(case_items(cs)), p95))
        for it, ans, top in bad[:8]:
            print("   FAIL %s: %s | bot answer=%r" % (it["id"], it["q"][:60], ans))
        fails += len(bad)
    else:
        print("no cases yet")
    print("VERIFY", "PASS" if not fails else "FAIL (%d)" % fails)
    sys.exit(0 if not fails else 1)


def cmd_status(a):
    cs = rows(CASES)
    print("cases %d (manual %d)  ledger rounds %d  chains intact cases=%s ledger=%s" % (len(cs), sum(1 for c in cs if c["source"] == "manual"), len(rows(LEDGER)), chain_ok(CASES), chain_ok(LEDGER)))
    print("pod:", POD, "exists" if os.path.exists(POD) else "not built", "(not wired into retrieval)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("--exam", default="latest"); b.add_argument("--prod", default="workset", choices=["workset", "all"]); b.add_argument("--rounds", type=int, default=3); b.add_argument("--pin-heldout", action="store_true")
    p = sp.add_parser("pin"); p.add_argument("--q", required=True); p.add_argument("--a", required=True); p.add_argument("--why", required=True); p.add_argument("--bad", default="")
    v = sp.add_parser("verify"); v.add_argument("--prod", default="workset", choices=["workset", "all"])
    sp.add_parser("status")
    a = ap.parse_args()
    {"build": cmd_build, "pin": cmd_pin, "verify": cmd_verify, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
