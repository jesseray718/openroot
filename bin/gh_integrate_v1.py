#!/usr/bin/env python3
"""gh_integrate_v1.py - folds your LOCAL working copy into a flagship repo on a LOCAL integration branch (no push, ever).
  integrate --repo R --from /path/to/working/clone [--skip-dirs a,b] [--allow path,path] [--include-warned] [--execute]
Builds integrate/local-<UTC> in a temporary worktree FROM origin/<default>, copies the files the suggestion scan found in --from (untracked or changed vs origin),
commits them in one commit per top-level folder, and records the run in the ledger. Then release it with:
  gh_release_v1.py prep --repo R --version vX.Y.Z --merge-prs 243,integrate/local-<UTC> --execute
Always left out (and listed with the reason): bot_chain.jsonl (policy), backup artifacts (*.bak*, *.orig), secret-looking names or content,
files with private network addresses (192.168.x, 10.x, Tailscale 100.64-127.x) unless --include-warned, folders in --skip-dirs (default psbuild,psutil_src),
files your repo's .gitignore excludes, files over 5 MiB, and chain/.jsonl files that changed in a way that is not a pure append to origin's copy.
Your working copy is only read."""
import argparse, collections, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gh_fleet_v1 as fl
import gh_release_v1 as rl
import gh_suggest_v1 as sg

BAK = re.compile(r"(^|/)[^/]*\.bak[^/]*(/|$)|\.(orig|rej)$|\.before-[a-z]+$|\.new\.\d{8}T\d{6}Z$")
BLOCK = [re.compile(x) for x in (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"gh[pousr]_[A-Za-z0-9]{30,}", r"github_pat_[A-Za-z0-9_]{30,}", r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}",
                                  r"xox[baprs]-[A-Za-z0-9-]{10,}", r"AIza[0-9A-Za-z_\-]{35}", r"(?i)(api[_-]?key|secret|token|passw(or)?d)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9/+_\-]{20,}")]
WARN = re.compile(r"\b(192\.168|10\.\d{1,3}|172\.(1[6-9]|2\d|3[01])|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}\b")
TYPE = {"bin": "feat", "context_bridge": "docs", "docs": "docs"}


def scan_content(ap):
    try:
        t = open(ap, "rb").read(sg.BIG).decode("latin-1")
    except OSError:
        return False, False
    return any(p.search(t) for p in BLOCK), bool(WARN.search(t))


def make_plan(full, r, d, src, skip_dirs, allow, include_warned):
    res, errs = sg.suggest_repo(full, r, d, [src], [], 0)
    if not res:
        raise ValueError("; ".join(errs))
    inc, exc = [], []
    for e in res["rows"]:
        p = e["path"]
        top = p.split("/")[0] if "/" in p else "(root)"
        ap = os.path.join(src, p)
        why = None
        if os.path.basename(p) == "bot_chain.jsonl":
            why = "protected by policy (bot_chain.jsonl)"
        elif BAK.search(p):
            why = "backup artifact"
        elif top in skip_dirs:
            why = "skipped folder " + top
        else:
            block, warn = scan_content(ap)
            if block and p not in allow:
                why = "secret-looking content"
            elif warn and not include_warned and p not in allow:
                why = "private network address inside (use --include-warned)"
            elif e["kind"] == "modified" and (p.endswith(".jsonl") or "chain" in p.lower()):
                old = subprocess.run(["git", "-C", d, "show", "origin/%s:%s" % (r["default_branch"], p)], capture_output=True).stdout
                if not open(ap, "rb").read().startswith(old):
                    why = "chain file is not a pure append to origin's copy"
        (exc if why else inc).append((p, why, e))
    for p in res["withheld"]:
        exc.append((p, "secret-looking file name", None))
    for p, s_, c in res["big"]:
        exc.append((p, "over 5 MiB (%.1f MiB)" % (s_ / 1048576.0), None))
    return inc, exc, res


def integrate(full, r, d, src, skip_dirs, allow, include_warned, execute, run):
    if not os.path.isdir(os.path.join(src, ".git")):
        return ["REFUSE %s is not a git clone" % src], None
    inc, exc, res = make_plan(full, r, d, src, skip_dirs, allow, include_warned)
    groups = collections.OrderedDict()
    for p, _, e in sorted(inc, key=lambda x: x[0]):
        groups.setdefault(p.split("/")[0] if "/" in p else "(root)", []).append(p)
    why = collections.Counter(w for _, w, _ in exc)
    lines = ["%s: %d file(s) to integrate in %d commit(s); %d left out" % (full, len(inc), len(groups), len(exc))]
    lines += ["   commit group %-18s %d file(s)" % kv for kv in [(k, len(v)) for k, v in groups.items()]]
    lines += ["   left out: %d x %s" % (n, w) for w, n in why.most_common()]
    for p, w, _ in exc[:40]:
        lines.append("      - %s  [%s]" % (p, w))
    if not execute:
        return lines + ["WOULD create integrate/local-%s from origin/%s; nothing was written" % (fl.STAMP, r["default_branch"])], None
    if not inc:
        return lines + ["nothing to integrate"], None
    if not fl.git(d, "config", "user.name") or not fl.git(d, "config", "user.email"):
        return lines + ["REFUSE no git identity (git config --global user.name / user.email)"], None
    branch = "integrate/local-" + fl.STAMP
    if fl.git(d, "rev-parse", "--verify", "--quiet", "refs/heads/" + branch):
        return lines + ["REFUSE branch exists"], None
    os.makedirs(os.path.join(run, "bundles"), exist_ok=True)
    bundle = os.path.join(run, "bundles", full.replace("/", "__") + "__integrate.bundle")
    fl.git(d, "bundle", "create", bundle, "--all", check=True)
    fl.git(d, "bundle", "verify", bundle, check=True)
    tmp = tempfile.mkdtemp(prefix="fleet-int-")
    wt = os.path.join(tmp, "wt")
    shas, ignored = [], []
    try:
        fl.git(d, "worktree", "add", "-q", "-b", branch, wt, "origin/" + r["default_branch"], check=True)
        for top, paths in groups.items():
            for p in paths:
                dst = os.path.join(wt, p)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(os.path.join(src, p), dst)
            ig = subprocess.run(["git", "-C", wt, "check-ignore", "-z", "--stdin"], input=("\0".join(paths) + "\0").encode(), capture_output=True).stdout.decode().split("\0")
            for p in [x for x in ig if x]:
                os.remove(os.path.join(wt, p))
                ignored.append(p)
            keep = [p for p in paths if p not in ignored]
            for i in range(0, len(keep), 200):
                fl.git(wt, *rl.HK, "add", "--", *keep[i:i + 200], check=True)
            if subprocess.run(["git", "-C", wt, "diff", "--cached", "--quiet"]).returncode == 1:
                scope = top if top != "(root)" else "repo"
                msg = "%s(%s): integrate %d local file%s\n\n%s" % (TYPE.get(top, "chore"), scope, len(keep), "" if len(keep) == 1 else "s",
                                                                  "\n".join("- " + p for p in keep[:40]) + ("\n- ... and %d more" % (len(keep) - 40) if len(keep) > 40 else ""))
                fl.git(wt, *rl.HK, "commit", "-q", "--no-verify", "-m", msg, check=True)
                shas.append(fl.git(wt, "rev-parse", "HEAD")[:10])
    except Exception as ex:
        fl.git(d, "worktree", "remove", "--force", wt)
        fl.git(d, "branch", "-D", branch)
        shutil.rmtree(tmp, ignore_errors=True)
        return lines + ["FAILED %s (branch removed, nothing else changed)" % str(ex)[:140]], None
    fl.git(d, "worktree", "remove", "--force", wt)
    shutil.rmtree(tmp, ignore_errors=True)
    fl.add("INTEGRATE", repo=full, branch=branch, source=src, files=len(inc) - len(ignored), commits=shas, left_out=len(exc), ignored_by_gitignore=ignored,
           bundle=bundle, bundle_sha256=fl.sha(open(bundle, "rb").read()))
    return lines + ["DONE %s | %d commit(s) %s | .gitignore removed %d | NOT pushed" % (branch, len(shas), shas, len(ignored)),
                    "next: python3 %s prep --repo %s --version vX.Y.Z --merge-prs <PRs>,%s --execute" % (os.path.abspath(rl.__file__), full, branch)], branch


def cmd(a):
    try:
        r, d = rl.locate(a.repo)
    except ValueError as e:
        sys.exit(str(e))
    skip = {x.strip() for x in a.skip_dirs.split(",") if x.strip()}
    allow = {x.strip() for x in a.allow.split(",") if x.strip()}
    lines, _ = integrate(r["full"], r, d, os.path.expanduser(a.src), skip, allow, a.include_warned, a.execute, os.path.join(fl.STATE, "runs", fl.STAMP))
    print("\n".join(lines))


def selftest():
    fl.STATE = tempfile.mkdtemp()
    root = tempfile.mkdtemp()
    g = lambda d, *x: fl.git(d, *x, check=True)
    bare = os.path.join(root, "origin.git")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
    S = os.path.join(root, "src")
    subprocess.run(["git", "clone", "-q", bare, S], capture_output=True)
    for c in (["config", "user.name", "t"], ["config", "user.email", "t@t"], ["checkout", "-q", "-b", "main"]):
        g(S, *c)
    w = lambda base, p, t: (os.makedirs(os.path.dirname(os.path.join(base, p)) or base, exist_ok=True), open(os.path.join(base, p), "w").write(t))
    for p, t in (("bin/old.sh", "echo old\n"), ("ledger/chain.jsonl", "a\n"), ("ledger/diverged.jsonl", "x\n"), ("docs/readme.md", "hi\n")):
        w(S, p, t)
    g(S, "add", "."), g(S, *rl.HK, "commit", "-q", "-m", "init"), g(S, "push", "-q", "origin", "main")
    g(S, "tag", "v0.1.0"), g(S, "push", "-q", "origin", "v0.1.0")
    w(S, "bin/new.sh", "echo new\n")
    w(S, "ledger/chain.jsonl", "a\nb\n")
    w(S, "ledger/diverged.jsonl", "y\n")
    w(S, ".bak_x/old.txt", "o\n")
    w(S, "psbuild/x.c", "int x;\n")
    w(S, "bin/leaky.py", 'K = "' + "ghp_" + "a" * 36 + '"\n')
    w(S, "bin/ip.py", "HOST = '192.168.1.5'\n")
    w(S, "bot_chain.jsonl", "{}\n")
    w(S, "notes/n.md", "n\n")
    fl.jsave("inventory.json", {"repos": [{"full": "jesseray718/demo", "name": "demo", "archived": False, "fork": False, "default_branch": "main", "size_kb": 5}]})
    rl.flagships = lambda: ["jesseray718/demo"]
    rl.clones_map = lambda: {}
    rl.clone_url = lambda full: bare
    r, d = rl.locate("jesseray718/demo")
    g(d, "config", "user.name", "t"), g(d, "config", "user.email", "t@t")
    before_origin = fl.git(d, "rev-parse", "origin/main")
    run = os.path.join(fl.STATE, "runs", "t")
    skip = {"psbuild", "psutil_src"}
    dry, _ = integrate("jesseray718/demo", r, d, S, skip, set(), False, False, run)
    ok = [("dry run writes nothing", dry[-1].startswith("WOULD") and not fl.git(d, "branch", "--list", "integrate/*"))]
    lines, br = integrate("jesseray718/demo", r, d, S, skip, set(), False, True, run)
    files = set((fl.git(d, "ls-tree", "-r", "--name-only", br) or "").splitlines())
    ok += [("new + append-only chain + new folder included", {"bin/new.sh", "notes/n.md"} <= files and fl.git(d, "show", br + ":ledger/chain.jsonl") == "a\nb"),
           ("diverged chain left out", fl.git(d, "show", br + ":ledger/diverged.jsonl") == "x"),
           ("policy/backup/folder/secret/private-ip left out", not files & {"bot_chain.jsonl", ".bak_x/old.txt", "psbuild/x.c", "bin/leaky.py", "bin/ip.py"}),
           ("reasons reported", all(any(k in l for l in lines) for k in ("protected by policy", "backup artifact", "skipped folder", "secret-looking content", "private network", "not a pure append"))),
           ("one commit per folder", len((fl.git(d, "log", "--pretty=%s", "origin/main.." + br) or "").splitlines()) == 3),
           ("origin untouched, nothing pushed", fl.git(d, "rev-parse", "origin/main") == before_origin and fl.git(d, "ls-remote", "origin", "refs/heads/" + br) == ""),
           ("source clone untouched", open(os.path.join(S, "ledger/diverged.jsonl")).read() == "y\n" and os.path.exists(os.path.join(S, "bot_chain.jsonl"))),
           ("worktree cleaned", "fleet-int" not in (fl.git(d, "worktree", "list") or "")), ("ledger chain", fl.chain_ok())]
    msg = rl.prep_one("jesseray718/demo", d, r, "v0.2.0", [br], False, True, run)
    row = rl.last_prep("jesseray718/demo")
    ok += [("release prep merges the integration branch", msg.startswith("DONE") and br in row["merged"] and not row["conflicts"]),
           ("changelog lists integrated work", "### Features" in open(row["notes"]).read() and br in open(row["notes"]).read())]
    bad = 0
    for n, v in ok:
        print("%-48s %s" % (n, "ok" if v else "WRONG"))
        bad += 0 if v else 1
    shutil.rmtree(root, ignore_errors=True)
    shutil.rmtree(fl.STATE, ignore_errors=True)
    print("SELFTEST", "PASS" if not bad else "FAIL (%d)" % bad)
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("selftest")
    x = sp.add_parser("integrate")
    x.add_argument("--repo", required=True)
    x.add_argument("--from", dest="src", required=True)
    x.add_argument("--skip-dirs", default="psbuild,psutil_src")
    x.add_argument("--allow", default="")
    x.add_argument("--include-warned", action="store_true")
    x.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    if a.cmd == "selftest":
        sys.exit(selftest())
    cmd(a)


if __name__ == "__main__":
    main()
