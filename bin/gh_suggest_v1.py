#!/usr/bin/env python3
"""gh_suggest_v1.py - READ-ONLY. Suggests local, uncommitted files that belong in your flagship repos. Writes only reports under ~/openroot/state/gh-fleet/.
  suggest [--repos a,b] [--loose DIR ...] [--top N]
     1) every other local clone of a flagship: untracked and modified files that origin/<default> does not already contain (same content anywhere = skipped, same file in many clones = listed once)
     2) --loose DIR: plain folders (not git clones): a file is placed when exactly one file with the same name exists in the repo
  Each hit is scored: strong / likely / weak (does its folder already exist in the repo, does its extension match, is it an edit of a tracked file).
  Secret-looking names are WITHHELD (name only), vendored / cache / log / backup files are ignored, files over 5 MiB are flagged and not hashed.
  Nothing is copied, staged or committed."""
import argparse, collections, hashlib, os, re, subprocess, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gh_fleet_v1 as fl
import gh_release_v1 as rl

SKIP_DIR = re.compile(r"(^|/)(__pycache__|node_modules|\.venv|venv|\.cache|dist|build|\.pytest_cache|\.git)(/|$)")
SKIP_FILE = re.compile(r"(\.pyc|\.pyo|\.log|\.tmp|\.swp|\.bak[^/]*|~|\.bundle|\.sqlite-wal|\.sqlite-shm|\.DS_Store)$")
SECRET = re.compile(r"(^|/)(\.env[^/]*|keys\.env|[^/]*(secret|token|credential|passw|private)[^/]*|[^/]*\.(pem|key|p12|pfx)|id_rsa[^/]*)$", re.I)
BIG = 5 * 1024 * 1024
MAXENTRIES = 20000


def blob_hash(p, size):
    h = hashlib.sha1(b"blob %d\0" % size)
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def origin_tree(d, default):
    r = subprocess.run(["git", "-C", d, "ls-tree", "-r", "-z", "origin/" + default], capture_output=True)
    paths, hashes, dirs, exts, bases = {}, set(), set(), collections.Counter(), collections.defaultdict(list)
    for e in r.stdout.decode("utf-8", "replace").split("\0"):
        if "\t" not in e:
            continue
        meta, path = e.split("\t", 1)
        h = meta.split()[2]
        paths[path] = h
        hashes.add(h)
        exts[os.path.splitext(path)[1].lower()] += 1
        bases[os.path.basename(path)].append(path)
        p = os.path.dirname(path)
        while p:
            dirs.add(p)
            p = os.path.dirname(p)
    return paths, hashes, dirs, [e for e, _ in exts.most_common(8)], bases


def status_entries(c):
    try:
        r = subprocess.run(["git", "-C", c, "status", "--porcelain=v1", "-z", "-uall"], capture_output=True, timeout=120)
    except Exception:
        return None
    parts, out, i = r.stdout.decode("utf-8", "replace").split("\0"), [], 0
    while i < len(parts):
        e = parts[i]
        i += 1
        if len(e) < 4:
            continue
        xy, path = e[:2], e[3:]
        if "R" in xy or "C" in xy:
            i += 1
        if "D" not in xy:
            out.append((xy, path))
    return out


def score(path, kind, dirs, common):
    s, parent = 0, os.path.dirname(path)
    if parent and parent in dirs:
        s += 2
    if os.path.splitext(path)[1].lower() in common:
        s += 1
    if kind in ("modified", "update"):
        s += 2
    return s


def bucket(s):
    return "strong" if s >= 3 else "likely" if s == 2 else "weak"


def suggest_repo(full, r, d, clones, loose, top):
    if fl.git(d, "fetch", "-q", "origin") is None:
        return None, ["could not fetch origin"]
    paths, hashes, dirs, common, bases = origin_tree(d, r["default_branch"])
    notes, cand, withheld, same, big = [], {}, set(), 0, []
    for c in clones:
        ents = status_entries(c)
        if ents is None or len(ents) > MAXENTRIES:
            notes.append("skipped clone %s (%s)" % (c, "timeout" if ents is None else "%d entries - looks like a parent folder, not a project" % len(ents)))
            continue
        for xy, path in ents:
            ap = os.path.join(c, path)
            if SKIP_DIR.search(path) or SKIP_FILE.search(path) or fl.VENDOR.search(path) or not os.path.isfile(ap) or os.path.islink(ap):
                continue
            if SECRET.search(path):
                withheld.add(path)
                continue
            size = os.path.getsize(ap)
            if size > BIG:
                big.append((path, size, c))
                continue
            h = blob_hash(ap, size)
            if h in hashes:
                same += 1
                continue
            kind = "modified" if path in paths else "new"
            k = (path, h)
            e = cand.setdefault(k, {"path": path, "hash": h, "size": size, "kind": kind, "clones": [], "mtime": 0})
            e["clones"].append(c)
            e["mtime"] = max(e["mtime"], os.path.getmtime(ap))
    for L in loose:
        for dp, dn, fn in os.walk(L):
            dn[:] = [x for x in dn if x != ".git" and not SKIP_DIR.search(x + "/")]
            for f in fn:
                ap = os.path.join(dp, f)
                rel = os.path.relpath(ap, L)
                if SKIP_FILE.search(f) or not os.path.isfile(ap) or os.path.islink(ap) or SECRET.search(f):
                    continue
                size = os.path.getsize(ap)
                if size > BIG or f not in bases or len(bases[f]) != 1:
                    continue
                h = blob_hash(ap, size)
                tgt = bases[f][0]
                if h == paths[tgt] or fl.VENDOR.search(tgt):
                    continue
                e = cand.setdefault((tgt, h), {"path": tgt, "hash": h, "size": size, "kind": "update", "clones": [], "mtime": 0})
                e["clones"].append(ap)
                e["mtime"] = max(e["mtime"], os.path.getmtime(ap))
    rows = []
    for e in cand.values():
        e["score"] = score(e["path"], e["kind"], dirs, common)
        e["bucket"] = bucket(e["score"])
        rows.append(e)
    rows.sort(key=lambda e: (-e["score"], e["path"]))
    out = os.path.join(fl.STATE, "suggestions")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, full.replace("/", "__") + ".tsv"), "w") as f:
        f.write("bucket\tkind\tpath\tbytes\tsources\tfirst_source\n")
        for e in rows:
            f.write("%s\t%s\t%s\t%d\t%d\t%s\n" % (e["bucket"], e["kind"], e["path"], e["size"], len(e["clones"]), e["clones"][0]))
    return {"rows": rows, "withheld": sorted(withheld), "same": same, "big": big, "notes": notes}, []


def cmd_suggest(a):
    names = [x.strip().lower() for x in a.repos.split(",") if x.strip()] or rl.flagships()
    local = fl.local_clones(["~"])
    lines = ["# Local files that may belong in your repos %s" % fl.STAMP, ""]
    for full in names:
        try:
            r, d = rl.locate(full)
        except ValueError as e:
            print("  %-34s SKIP %s" % (full, e))
            continue
        clones = [c for c in local.get(full.lower(), []) if not c.startswith(fl.STATE) and os.path.realpath(c) != os.path.realpath(d)]
        res, errs = suggest_repo(full, r, d, clones, a.loose, a.top)
        if not res:
            print("  %-34s FAILED %s" % (full, errs))
            continue
        rows = res["rows"]
        cnt = collections.Counter(e["bucket"] for e in rows)
        print("== %s: %d candidate(s) strong=%d likely=%d weak=%d | already in origin: %d | withheld secret-looking: %d | over 5 MiB: %d | clones scanned: %d" % (
            full, len(rows), cnt["strong"], cnt["likely"], cnt["weak"], res["same"], len(res["withheld"]), len(res["big"]), len(clones)))
        lines += ["## " + full, ""]
        for e in rows:
            line = "%-7s %-8s %s  (%d KB, %d source%s)" % (e["bucket"], e["kind"], e["path"], max(1, e["size"] // 1024), len(e["clones"]), "" if len(e["clones"]) == 1 else "s")
            lines.append("- " + line)
        for n in res["notes"]:
            lines.append("- NOTE " + n)
        for p in res["withheld"]:
            lines.append("- WITHHELD (secret-looking name, never suggested): " + p)
        for p, s_, c in res["big"]:
            lines.append("- LARGE %s %.1f MiB in %s (consider Git LFS or leave local)" % (p, s_ / 1048576.0, c))
        lines.append("")
        for e in [x for x in rows if x["bucket"] != "weak"][:a.top]:
            print("   %-7s %-8s %s" % (e["bucket"], e["kind"], e["path"]))
        for n in res["notes"]:
            print("   NOTE", n)
    open(os.path.join(fl.STATE, "suggestions.md"), "w").write("\n".join(lines) + "\n")
    print("reports: %s and %s/suggestions/*.tsv  (nothing was copied or changed)" % (os.path.join(fl.STATE, "suggestions.md"), fl.STATE))


def selftest():
    fl.STATE = tempfile.mkdtemp()
    root = tempfile.mkdtemp()
    g = lambda d, *x: fl.git(d, *x, check=True)
    bare = os.path.join(root, "origin.git")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
    A = os.path.join(root, "A")
    subprocess.run(["git", "clone", "-q", bare, A], capture_output=True)
    for c in (["config", "user.name", "t"], ["config", "user.email", "t@t"], ["checkout", "-q", "-b", "main"]):
        g(A, *c)
    for p, t in (("src/a.py", "a=1\n"), ("src/b.py", "b=1\n"), ("docs/x.md", "doc\n")):
        os.makedirs(os.path.dirname(os.path.join(A, p)), exist_ok=True)
        open(os.path.join(A, p), "w").write(t)
    g(A, "add", "."), g(A, *rl.HK, "commit", "-q", "-m", "init"), g(A, "push", "-q", "origin", "main")
    B = os.path.join(root, "B")
    shutil.copytree(A, B)
    w = lambda base, p, t: (os.makedirs(os.path.dirname(os.path.join(base, p)), exist_ok=True), open(os.path.join(base, p), "w").write(t))
    for base in (A, B):
        w(base, "src/new.py", "new=1\n")
    w(A, "src/a.py", "a=2\n")
    w(A, "notes/dup.md", "doc\n")
    w(A, ".env", "KEY=supersecret\n")
    w(A, "src/__pycache__/x.pyc", "x")
    w(A, "vendor_archive/v.py", "v=1\n")
    w(A, "run.log", "x")
    w(A, "root_new.txt", "r\n")
    open(os.path.join(A, "big.bin"), "wb").write(b"0" * (BIG + 10))
    loose = os.path.join(root, "loose")
    w(loose, "scratch/b.py", "b=2\n")
    w(loose, "scratch/unknown.txt", "u\n")
    inv = {"repos": [{"full": "jesseray718/demo", "name": "demo", "archived": False, "fork": False, "default_branch": "main", "size_kb": 5}]}
    fl.jsave("inventory.json", inv)
    rl.flagships = lambda: ["jesseray718/demo"]
    rl.clones_map = lambda: {}
    rl.clone_url = lambda full: bare
    r, d = rl.locate("jesseray718/demo")
    res, errs = suggest_repo("jesseray718/demo", r, d, [A, B], [loose], 20)
    by = {e["path"]: e for e in res["rows"]}
    ok = [("new file found, grouped across 2 clones", "src/new.py" in by and len(by["src/new.py"]["clones"]) == 2 and by["src/new.py"]["bucket"] == "strong"),
          ("modified tracked file strong", by.get("src/a.py", {}).get("kind") == "modified" and by["src/a.py"]["bucket"] == "strong"),
          ("content already in origin skipped", "notes/dup.md" not in by and res["same"] >= 1),
          ("secret withheld", res["withheld"] == [".env"] and ".env" not in by),
          ("cache, vendored, log ignored", not any(k.endswith((".pyc", ".log")) or "vendor_archive" in k for k in by)),
          ("large flagged not hashed", [b[0] for b in res["big"]] == ["big.bin"] and "big.bin" not in by),
          ("loose file placed by unique name", by.get("src/b.py", {}).get("kind") == "update"),
          ("loose unknown not placed", not any("unknown" in k for k in by)),
          ("root file weak", by.get("root_new.txt", {}).get("bucket") == "weak"),
          ("report written", os.path.exists(os.path.join(fl.STATE, "suggestions", "jesseray718__demo.tsv"))),
          ("clones untouched", fl.git(A, "status", "--porcelain").count("\n") >= 5 and open(os.path.join(A, "src/a.py")).read() == "a=2\n")]
    bad = 0
    for n, v in ok:
        print("%-44s %s" % (n, "ok" if v else "WRONG"))
        bad += 0 if v else 1
    shutil.rmtree(root, ignore_errors=True)
    shutil.rmtree(fl.STATE, ignore_errors=True)
    print("SELFTEST", "PASS" if not bad else "FAIL (%d)" % bad)
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("selftest")
    x = sp.add_parser("suggest")
    x.add_argument("--repos", default="")
    x.add_argument("--loose", nargs="*", default=[])
    x.add_argument("--top", type=int, default=25)
    a = ap.parse_args()
    if a.cmd == "selftest":
        sys.exit(selftest())
    a.loose = [os.path.expanduser(p) for p in a.loose]
    cmd_suggest(a)


if __name__ == "__main__":
    main()
