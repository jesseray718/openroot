#!/usr/bin/env python3
"""bot_lab_v1.py - bots-only test, gap analysis, engineered pods and a retest loop. NO model calls.
Ground truth = leaves of the system's own JSON reports (independent of every pod). Questions are generated from those leaves;
about half are lexically 'drifted' (plural/tense changes) to expose retrieval gaps. Designs are built per file as FTS5 pods (like your pod layout):
  A raw      the file text in 1500-char chunks (what gap_loop builds today)
  B cells    one cell per leaf ('path words: value')
  C aliases  B plus inflection aliases (plural/tense/suffix forms of every key word) in the cell's path column
  D routed   C plus a routing bot that searches only the pods whose names match the question
Each design is scored alone and mixed into your production pods (the loop workset).
Porter-tokenized pods were tried in a sandbox and rejected: the current search looks words up in the pod vocabulary unstemmed, so stemmed pods break it.
NOTE: the drifted questions and the C aliases are both rule-based inflections, so C is expected to fix them; the informative numbers are dilution, rank and speed.
Writes only under ~/openroot-lab/<UTC>/ ; reads production pods read-only."""
import argparse, datetime, glob, hashlib, json, os, re, sqlite3, sys

HOME = os.path.expanduser("~")
for p in (os.path.join(HOME, "openroot", "bin"), HOME):
    sys.path.insert(0, p)
import gap_loop_v1 as G


def safe_prep(con):
    # same as gap_loop's prep, but only real fts5(...) tables (not fts5vocab), and each table is test-queried first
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

DEFAULT = ["~/openroot/state/showcase/**/*.json", "~/openroot/state/crew/roster.json"]


def utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def words(s):
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(s))
    return re.findall(r"[a-z0-9]+", s.lower())


def leaves(obj, path=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from leaves(v, path + (str(k),))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, path + ("#%d" % i,))
    elif isinstance(obj, (int, float, str)) and not isinstance(obj, bool):
        yield path, obj


def inflect(w):
    for suf, n in (("ing", 5), ("ed", 4)):
        if len(w) > n and w.endswith(suf):
            b = w[: -len(suf)]
            return b[:-1] if len(b) > 2 and b[-1] == b[-2] else b
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w + "s"


def aliases(ws):
    out = set()
    for w in ws:
        if len(w) < 3 or w.isdigit():
            continue
        f = {w + "s", w + "es", w + "ed", w + "ing", w + "ly", w + "d"}
        if w.endswith("s") and not w.endswith("ss"):
            f.add(w[:-1])
        if w.endswith("e"):
            f |= {w[:-1] + "ing", w + "d"}
        if w.endswith("y"):
            f |= {w[:-1] + "ies", w[:-1] + "ied"}
        f |= {w + w[-1] + "ed", w + w[-1] + "ing"}
        if w.endswith("ed"):
            f |= {w[:-2], w[:-3], w[:-2] + "ing"}
        if w.endswith("ing"):
            f |= {w[:-3], w[:-4], w[:-3] + "ed"}
        if w.endswith("ly"):
            f.add(w[:-2])
        out |= f
    return out - set(ws)


def file_words(f):
    return [w for w in words(os.path.splitext(os.path.basename(f))[0]) if not re.search(r"\d", w)]


def discover(args):
    out = []
    for p in args or DEFAULT:
        out += glob.glob(os.path.expanduser(p), recursive=True)
    out = [f for f in dict.fromkeys(out) if os.path.isfile(f) and os.path.getsize(f) < 3000000]
    return sorted(out, key=os.path.getmtime, reverse=True)


def load(files, max_files):
    docs, seen = [], set()
    for f in files:
        if os.path.basename(f) in seen:
            continue
        try:
            raw = open(f, "rb").read()
            obj = json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            continue
        ls = list(leaves(obj))
        if len(ls) >= 6:
            docs.append({"file": f, "raw": raw, "leaves": ls[:20000]})
            seen.add(os.path.basename(f))
        if len(docs) >= max_files:
            break
    return docs


def make_exam(docs, n_dev, n_held):
    cands = []
    for d in docs:
        keyc = {}
        for path, v in d["leaves"]:
            if not any(p.startswith("#") for p in path):
                k2 = tuple(words(" ".join(path[-2:])))
                keyc[k2] = keyc.get(k2, 0) + 1
        for path, v in d["leaves"]:
            if any(p.startswith("#") for p in path):
                continue
            k2 = tuple(words(" ".join(path[-2:])))
            val = str(v)
            if keyc.get(k2) != 1 or not val.strip() or len(val) > 60 or "\n" in val or not G.norm(val):
                continue
            cands.append((sha((d["file"] + "|" + ".".join(path)).encode()), d, path, v))
    cands.sort(key=lambda c: c[0])
    dev = [c for c in cands if int(c[0][:8], 16) % 2 == 0]
    held = [c for c in cands if int(c[0][:8], 16) % 2 == 1]
    items = []
    for split, pool, n in (("dev", dev, n_dev), ("heldout", held, n_held)):
        for i, (h, d, path, v) in enumerate(pool[:n]):
            kw = words(" ".join(path[-2:]))
            drift = int(h[8:10], 16) % 2 == 1
            kq = [inflect(w) for w in kw] if drift else kw
            q = "In %s, what is the %s?" % (" ".join(file_words(d["file"])), " ".join(kq))
            items.append({"id": "%s%02d" % ("d" if split == "dev" else "h", i + 1), "split": split, "q": q, "answer": str(v),
                          "must": [G.norm(" ".join(words(path[-1])) + " " + str(v))], "drift": drift, "file": d["file"], "leaf": ".".join(path)})
    return items


def design_rows(design, d):
    base = os.path.basename(d["file"])
    if design == "A":
        return [("%s#%d" % (base, o), c, str(o)) for o, c in G.split(d["raw"].decode("utf-8", "ignore"))]
    rows = []
    for path, v in d["leaves"]:
        kw = words(" ".join(p for p in path if not p.startswith("#")))
        fp = "%s#%s" % (base, ".".join(path))
        if design in ("C", "D"):
            fp += " " + " ".join(sorted(aliases(kw)))
        rows.append((fp, "%s: %s" % (" ".join(kw), v), ".".join(path)))
    return rows


def build_pod(path, rows):
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    con.execute("create virtual table cells_fts using fts5(filepath, text)")
    con.executemany("insert into cells_fts(filepath, text) values(?, ?)", [(r[0], r[1]) for r in rows])
    con.commit()
    con.close()


class Routed:
    def __init__(self, lab_pods, prod_pods):
        self.names = [(p, {G.stem(w) for w in words(os.path.basename(p).split(".pod")[0].replace("lab_D_", ""))}) for p in lab_pods + prod_pods]
        self.all = G.Pods(lab_pods + prod_pods)
        self.cache = {}

    def search(self, q):
        ks = {G.stem(k) for k in G.kw(q)}
        sc = [(len(ks & ws), p) for p, ws in self.names]
        best = max(s for s, _ in sc) if sc else 0
        if best >= 2:
            key = tuple(sorted(p for s, p in sc if s == best))
            if key not in self.cache:
                self.cache[key] = G.Pods(list(key))
            hits = self.cache[key].search(q)
            if hits:
                return hits
        return self.all.search(q)


def strict_answer(hits, item):
    ks = {G.stem(k) for k in G.kw(item["q"])}
    best, bs = None, -1
    for h in hits:
        t = h["text"]
        if ": " not in t:
            continue
        path, val = t.rsplit(": ", 1)
        sc = len(ks & {G.stem(w) for w in G.tok(path)})
        if sc > bs:
            best, bs = val, sc
    return best


class Reranked:
    # pulls a wide candidate pool, then ranks cell-shaped hits by how many question words appear in the cell's PATH part
    def __init__(self, base):
        self.base = base

    def search(self, q):
        old, G.K = G.K, 80
        try:
            hits = self.base.search(q)
        finally:
            G.K = old
        ks = {G.stem(k) for k in G.kw(q)}

        def score(h):
            t = h["text"]
            if ": " not in t:
                return (0, h["cov"])
            return (len(ks & {G.stem(w) for w in G.tok(t.rsplit(": ", 1)[0])}), h["cov"])
        return sorted(hits, key=score, reverse=True)[:old]


def all_pods():
    out = []
    for r in ("~/openroot/pods", "~/pods", "~/.local/state/openroot-fulltext-v2", "~/.local/state/openroot-fulltext-delta"):
        out += glob.glob(os.path.expanduser(r) + "/**/*.sqlite3", recursive=True)
    return sorted({p for p in out if not p.endswith(("-wal", "-shm", "-journal")) and "/openroot-lab/" not in p and "/staged/" not in p})


def classify(item, alone_ok, plus_ok, fact_text):
    if alone_ok and plus_ok:
        return None
    if alone_ok:
        return "DILUTION (passes alone, fails among production pods)"
    if fact_text is None:
        return "ABSENT (fact not in the pod)"
    ct = set(G.tok(fact_text))
    cs = {G.stem(x) for x in ct}
    miss = [k for k in G.kw(item["q"]) if k not in ct and G.stem(k) not in cs]
    if miss:
        return "LEXICAL (question words not in the cell: %s)" % ",".join(miss[:4])
    return "RANK (all words present, cell not in the top %d)" % G.K


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--dev", type=int, default=24)
    ap.add_argument("--held", type=int, default=12)
    ap.add_argument("--max-files", type=int, default=8)
    ap.add_argument("--prod-all", action="store_true", help="mix into every pod under the retrieval roots (the real dilution test; slower)")
    ap.add_argument("--out", default=os.path.join(HOME, "openroot-lab", utc()))
    a = ap.parse_args()
    docs = load(discover(a.files), a.max_files)
    if not docs:
        sys.exit("no usable JSON reports found (pass --files PATH ...)")
    items = make_exam(docs, a.dev, a.held)
    nd = sum(1 for i in items if i["split"] == "dev")
    nh = len(items) - nd
    os.makedirs(os.path.join(a.out, "pods"), exist_ok=True)
    with open(os.path.join(a.out, "exam.jsonl"), "w") as f:
        for i in items:
            f.write(json.dumps(i) + "\n")
    print("lab dir:", a.out)
    print("sources:", ", ".join("%s (%d leaves, sha %s)" % (os.path.basename(d["file"]), len(d["leaves"]), sha(d["raw"])[:10]) for d in docs))
    print("exam: %d dev + %d heldout questions; %d drifted (plural/tense), %d literal controls" % (nd, nh, sum(i["drift"] for i in items), sum(not i["drift"] for i in items)))
    if nh < 10:
        print("WARNING: only %d heldout questions - treat heldout numbers as anecdotal" % nh)
    prod = all_pods() if a.prod_all else [p for p in G.jload(os.path.join(HOME, "openroot-loop", "workset.json"), {"pods": []})["pods"] if os.path.exists(p)]
    print("production pods mixed in: %d (%s)" % (len(prod), "every pod under the retrieval roots" if a.prod_all else "the loop workset only"))
    ledger, prev = [], "0" * 64

    def log(kind, **kw):
        nonlocal prev
        e = {"n": len(ledger) + 1, "kind": kind, "prev": prev}
        e.update(kw)
        e["hash"] = sha(json.dumps(e, sort_keys=True).encode())
        prev = e["hash"]
        ledger.append(e)

    log("EXAM", sha=sha(open(os.path.join(a.out, "exam.jsonl"), "rb").read())[:16], dev=nd, heldout=nh)
    if prod:
        res, p95 = G.evaluate(G.Pods(prod), items, "recall")
        ag = G.agg(items, res)
        cover = (ag["dev"][0] + ag["heldout"][0]) / float(len(items))
        print("\n%-24s dev %2d/%2d  heldout %2d/%2d  p95 %6.1f ms   <- production pods alone: %s" % ("production only", ag["dev"][0], ag["dev"][1], ag["heldout"][0], ag["heldout"][1], p95,
              "these reports are mostly NOT covered (coverage gap)" if cover < 0.5 else "these facts are already largely retrievable"))
        log("BASELINE", dev=ag["dev"], heldout=ag["heldout"], p95=p95)
    designs = [("A", "raw chunks"), ("B", "leaf cells"), ("C", "cells + aliases"), ("D", "C + routing bot"), ("E", "B + rerank bot")]
    print("\n%-22s %-11s %-11s %-11s %-11s %-9s %s" % ("design", "dev alone", "held alone", "dev +prod", "held +prod", "p95 +prod", "bot-answer exact (dev, held)"))
    best, fails, r1s, results = -1, {}, {}, {}
    for code, label in designs:
        pods, ftext = [], {}
        for di, d in enumerate(docs):
            pth = os.path.join(a.out, "pods", "lab_%s_%02d_%s.pod.sqlite3" % (code, di, "_".join(file_words(d["file"])) or "doc"))
            rows = design_rows(code, d)
            build_pod(pth, rows)
            pods.append(pth)
            for fp, tx, lk in rows:
                ftext[(os.path.basename(d["file"]), lk)] = fp + " " + tx
            if code == "A":
                ftext[("raw", d["file"])] = [(fp, tx) for fp, tx, lk in rows]
        alone = Routed(pods, []) if code == "D" else (Reranked(G.Pods(pods)) if code == "E" else G.Pods(pods))
        plus = Routed(pods, prod) if code == "D" else (Reranked(G.Pods(pods + prod)) if code == "E" else G.Pods(pods + prod))
        r1, _ = G.evaluate(alone, items, "recall")
        r2, p2 = G.evaluate(plus, items, "recall")
        a1, a2 = G.agg(items, r1), G.agg(items, r2)
        ex = {"dev": [0, 0], "heldout": [0, 0]}
        if code != "A":
            for it in items:
                ans = strict_answer(alone.search(it["q"]), it)
                ex[it["split"]][1] += 1
                ex[it["split"]][0] += 1 if ans is not None and G.norm(ans) == G.norm(it["answer"]) else 0
        print("%-22s %-11s %-11s %-11s %-11s %6.1f ms  %s" % ("%s %s" % (code, label), "%d/%d" % tuple(a1["dev"]), "%d/%d" % tuple(a1["heldout"]), "%d/%d" % tuple(a2["dev"]), "%d/%d" % tuple(a2["heldout"]), p2,
              "n/a (raw text)" if code == "A" else "%d/%d, %d/%d" % (ex["dev"][0], ex["dev"][1], ex["heldout"][0], ex["heldout"][1])))
        r1s[code] = r1
        results[code] = {"alone": a1, "plus": a2, "p95_plus": p2, "exact": ex}
        cats = {}
        for it in items:
            if code == "A":
                hit = [tx for fp, tx in ftext[("raw", it["file"])] if it["must"][0] in G.norm(tx)]
                ft = hit[0] if hit else None
            else:
                ft = ftext.get((os.path.basename(it["file"]), it["leaf"]))
            c = classify(it, r1[it["id"]]["pass"], r2[it["id"]]["pass"], ft)
            if c:
                cats.setdefault(c.split(" (")[0], []).append((it["id"], it["drift"], c))
        fails[code] = cats
        total = a2["dev"][0] + a2["heldout"][0]
        decision = "BASELINE" if best < 0 else ("ACCEPT (+%d questions among production pods)" % (total - best) if total > best else ("WORSE than the best design so far (%d fewer)" % (best - total) if total < best else "NO GAIN over the best design so far"))
        print("      round decision: %s" % decision)
        log("DESIGN", code=code, label=label, alone=a1, plus=a2, p95_plus=p2, failures={k: len(v) for k, v in cats.items()}, decision=decision)
        best = max(best, total)
    print("\n=== gap analysis: why questions failed (dev + heldout together) ===")
    for code, label in designs:
        cats = fails[code]
        print("%s %-16s %d failing: %s" % (code, label, sum(len(v) for v in cats.values()), "; ".join("%s=%d" % (k, len(v)) for k, v in sorted(cats.items())) or "none"))
        for k, v in sorted(cats.items()):
            for i, dr, c in v[:2]:
                it = next(x for x in items if x["id"] == i)
                print("     e.g. %s (%s) %s | %s" % (i, "drifted" if dr else "literal", it["q"][:70], c[:110]))
    print("\n=== lexical drift: literal controls vs drifted questions (design alone) ===")
    for code, label in designs:
        r = r1s[code]
        c = [i for i in items if not i["drift"]]
        d_ = [i for i in items if i["drift"]]
        print("%s %-16s literal %d/%d   drifted %d/%d" % (code, label, sum(r[i["id"]]["pass"] for i in c), len(c), sum(r[i["id"]]["pass"] for i in d_), len(d_)))
    log("END", note="hash chain head")
    json.dump({"results": results, "ledger_head": prev}, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    with open(os.path.join(a.out, "lab.ledger.jsonl"), "w") as f:
        for e in ledger:
            f.write(json.dumps(e, sort_keys=True) + "\n")
    print("\nledger head %s (hash = integrity, not truth); everything is in %s" % (prev[:16], a.out))


if __name__ == "__main__":
    main()
