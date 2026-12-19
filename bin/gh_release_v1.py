#!/usr/bin/env python3
"""gh_release_v1.py - release train for your FLAGSHIP repos, built on gh_fleet_v1.py (same folder, same ledger). stdlib + git only, NO model.
Nothing is written unless you pass --execute. Never merges to a default branch, never force-pushes, never deletes, never publishes: it ends in a DRAFT PR and a DRAFT release.
  placeholders [--repos a,b]                 read-only scan of tracked files for TODO / FIXME / PLACEHOLDER / CHANGEME / lorem ipsum / example.com (vendored paths ignored)
  prep --repo R --version v1.2.3 [--merge-prs 243,244] [--run-checks] [--execute]
        builds release/prep-<UTC> in a temporary worktree FROM origin/<default> (never from your local HEAD), merges the listed PR heads with --no-ff
        (a conflicting PR is aborted and reported, not forced), writes the CHANGELOG section from commit subjects, commits locally, bundle backup first
  ship --repo R [--execute]                  push that branch (no force) and open a DRAFT release PR; refuses if the default branch moved since prep
  draft-release --repo R --version v1.2.3 [--execute]    AFTER you merge the release PR: create a DRAFT GitHub release (you press Publish)
  close-vendored-prs --repos a,b [--execute] close bot PRs that target vendored/archive folders (reversible; the alerts behind them are NOT dismissed)
  fold-map                                   read-only: which archived repos are empty, and which flagship each would belong to
  selftest
Flagships come from ~/.config/openroot/flagships.txt (one owner/repo per line); default: openroot, aerocement, openroot-dossier, une."""
import argparse, datetime, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gh_fleet_v1 as fl

DEFAULT_FLAGSHIPS = ["jesseray718/openroot", "jesseray718/aerocement", "jesseray718/openroot-dossier", "jesseray718/une"]
PH = r"(TODO|FIXME|PLACEHOLDER|CHANGEME|CHANGE_ME|[Ll]orem ipsum|example\.com)"
GROUPS = [("feat", "Features"), ("fix", "Fixes"), ("perf", "Performance"), ("docs", "Documentation"), ("ci", "CI"), ("build", "Build"), ("test", "Tests"), ("refactor", "Refactoring"), ("chore", "Maintenance")]
HK = ["-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false"]
SKIPFILE = re.compile(r"(package-lock\.json|\.lock|\.min\.\w+|\.svg|\.map)$")


def flagships():
    p = os.path.join(fl.H, ".config", "openroot", "flagships.txt")
    if os.path.exists(p):
        return [l.strip().lower() for l in open(p) if l.strip() and not l.startswith("#")]
    return DEFAULT_FLAGSHIPS


def clones_map():
    p = os.path.join(fl.H, ".config", "openroot", "clones.txt")
    m = {}
    if os.path.exists(p):
        for l in open(p):
            if "=" in l and not l.lstrip().startswith("#"):
                k, v = l.split("=", 1)
                m[k.strip().lower()] = os.path.expanduser(v.strip())
    return m


def clone_url(full):
    return "https://github.com/%s.git" % full


def ensure_clone(full):
    dest = os.path.join(fl.STATE, "clones", full.replace("/", "__"))
    if not os.path.isdir(os.path.join(dest, ".git")):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        res = subprocess.run(["git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential", "clone", "-q", clone_url(full), dest], capture_output=True, text=True)
        if res.returncode:
            raise ValueError("could not clone %s: %s" % (full, res.stderr.strip()[:160]))
        fl.git(dest, "config", "credential.helper", "!gh auth git-credential")
    return dest


def locate(full, roots=None):
    if full.lower() not in flagships():
        raise ValueError("%s is not in the flagship list %s" % (full, flagships()))
    inv = {r["full"].lower(): r for r in (fl.jload("inventory.json") or {"repos": []})["repos"]}
    r = inv.get(full.lower())
    if not r or r["archived"] or r["fork"]:
        raise ValueError("%s is unknown to the inventory, archived, or a fork" % full)
    m = clones_map().get(full.lower())
    if m:
        if not os.path.isdir(os.path.join(m, ".git")):
            raise ValueError("clones.txt points %s at %s, which is not a git clone" % (full, m))
        return r, m
    return r, ensure_clone(full)


def scan_placeholders(d, ref="HEAD"):
    out = fl.git(d, "grep", "-nIE", "-e", PH, ref, "--") or ""
    hits = []
    for l in out.splitlines():
        m = re.match(r"[^:]+:([^:]+):(\d+):(.*)$", l)
        if m and not fl.VENDOR.search(m.group(1)) and not SKIPFILE.search(m.group(1)):
            hits.append((m.group(1), int(m.group(2)), m.group(3).strip()[:90]))
    return hits


def changelog_section(d, base_ref, version):
    tag = fl.git(d, "describe", "--tags", "--abbrev=0", base_ref)
    subj = (fl.git(d, "log", "--no-merges", "--pretty=%s", (tag + "..HEAD") if tag else "HEAD") or "").splitlines()[:300]
    buckets, other = {k: [] for k, _ in GROUPS}, []
    for s in subj:
        m = re.match(r"(\w+)(\([^)]*\))?!?: (.+)", s)
        if m and m.group(1) in buckets:
            buckets[m.group(1)].append((m.group(2).strip("()") + ": " if m.group(2) else "") + m.group(3))
        else:
            other.append(s)
    out = ["## [%s] - %s" % (version, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")), ""]
    for k, title in GROUPS:
        if buckets[k]:
            out += ["### " + title] + ["- " + x for x in buckets[k]] + [""]
    if other:
        out += ["### Other"] + ["- " + x for x in other] + [""]
    if len(out) == 2:
        out += ["- No user-facing changes recorded.", ""]
    return "\n".join(out), len(subj)


def write_changelog(wt, section):
    p = os.path.join(wt, "CHANGELOG.md")
    if os.path.exists(p):
        lines = open(p).read().split("\n")
        i = next((k for k, l in enumerate(lines) if l.startswith("## ")), len(lines))
        lines[i:i] = section.split("\n")
        open(p, "w").write("\n".join(lines))
    else:
        open(p, "w").write("# Changelog\n\nAll notable changes to this project are documented here.\n\n" + section)


def run_project_checks(wt):
    if not (os.path.isdir(os.path.join(wt, "tests")) or any(f.startswith("test_") and f.endswith(".py") for f in os.listdir(wt))):
        return "no automated checks detected (none were run)"
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x"], cwd=wt, capture_output=True, text=True, timeout=600)
        tail = (r.stdout or r.stderr).strip().splitlines()[-1:]
        return "pytest %s: %s" % ("passed" if r.returncode == 0 else "FAILED (rc %d)" % r.returncode, tail[0] if tail else "")
    except Exception as e:
        return "pytest could not run: " + str(e)[:80]


def prep_one(full, d, r, version, prs, run_checks, execute, run):
    if not re.match(r"^v\d+\.\d+\.\d+$", version or ""):
        return "REFUSE version must look like v1.2.3"
    st = fl.git(d, "status", "--porcelain")
    if st is None:
        return "REFUSE not a git repo"
    if st:
        return "REFUSE dirty worktree (%d changes)" % len(st.splitlines())
    if not (fl.git(d, "config", "user.name") and fl.git(d, "config", "user.email")):
        return "REFUSE no git identity configured"
    if fl.git(d, "tag", "-l", version):
        return "REFUSE tag %s already exists locally" % version
    default, branch = r["default_branch"], "release/prep-" + fl.STAMP
    if not execute:
        return "WOULD fetch origin/%s, build %s in a temporary worktree, merge PRs %s, write CHANGELOG %s, commit locally (bundle backup first)" % (default, branch, prs or "none", version)
    if fl.git(d, "fetch", "-q", "--tags", "origin", default) is None:
        return "FAILED could not fetch origin/" + default
    if fl.git(d, "ls-remote", "--tags", "origin", version):
        return "REFUSE tag %s already exists on origin" % version
    for n in prs:
        if isinstance(n, int):
            if fl.git(d, "fetch", "-q", "origin", "+pull/%d/head:refs/fleet/pr-%d" % (n, n)) is None:
                return "FAILED cannot fetch PR #%d" % n
        elif not fl.git(d, "rev-parse", "--verify", "--quiet", "refs/heads/" + n):
            return "FAILED local branch %s does not exist in %s" % (n, d)
    base = fl.git(d, "rev-parse", "origin/" + default)
    os.makedirs(os.path.join(run, "bundles"), exist_ok=True)
    bundle = os.path.join(run, "bundles", full.replace("/", "__") + "__prep.bundle")
    fl.git(d, "bundle", "create", bundle, "--all", check=True)
    fl.git(d, "bundle", "verify", bundle, check=True)
    tmp = tempfile.mkdtemp(prefix="fleet-rel-")
    wt = os.path.join(tmp, "wt")
    try:
        fl.git(d, "worktree", "add", "-q", "-b", branch, wt, base, check=True)
        merged, conflicts = [], []
        for n in prs:
            ref, label = ("refs/fleet/pr-%d" % n, "PR #%d" % n) if isinstance(n, int) else ("refs/heads/" + n, "branch " + n)
            res = subprocess.run(["git", "-C", wt] + HK + ["merge", "--no-ff", "--no-edit", "-m", "Merge %s into release prep" % label, ref], capture_output=True, text=True)
            if res.returncode:
                fl.git(wt, "merge", "--abort")
                conflicts.append(n)
            else:
                merged.append(n)
        section, nsub = changelog_section(wt, "origin/" + default, version)
        write_changelog(wt, section)
        checks = run_project_checks(wt) if run_checks else "not run (pass --run-checks to run pytest where tests exist)"
        ph = scan_placeholders(wt, "HEAD")
        fl.git(wt, "add", "--", "CHANGELOG.md", check=True)
        fl.git(wt, *HK, "commit", "-q", "--no-verify", "-m", "chore(release): prepare " + version, check=True)
        commit = fl.git(d, "rev-parse", branch)
        notes = os.path.join(run, full.replace("/", "__") + "__" + version + ".md")
        body = section + "\n---\nMerged PRs: %s\nSkipped (conflicts): %s\nChecks: %s\nPlaceholder markers still in tracked files: %d\n" % (
            ", ".join(("#%d" % n) if isinstance(n, int) else n for n in merged) or "none", ", ".join(("#%d" % n) if isinstance(n, int) else n for n in conflicts) or "none", checks, len(ph))
        open(notes, "w").write(body)
    except Exception as e:
        fl.git(d, "worktree", "remove", "--force", wt)
        fl.git(d, "branch", "-D", branch)
        shutil.rmtree(tmp, ignore_errors=True)
        return "FAILED %s (branch removed, nothing else changed)" % str(e)[:120]
    fl.git(d, "worktree", "remove", "--force", wt)
    shutil.rmtree(tmp, ignore_errors=True)
    fl.add("PREP", repo=full, version=version, branch=branch, base=base, commit=commit, merged=merged, conflicts=conflicts, notes=notes, placeholders=len(ph), checks=checks,
           bundle=bundle, bundle_sha256=fl.sha(open(bundle, "rb").read()))
    return "DONE %s %s | merged %s | conflicts %s | placeholders left %d | checks: %s" % (branch, commit[:10], merged or "none", conflicts or "none", len(ph), checks)


def last_prep(full):
    rows = [json.loads(l) for l in fl.ledger_rows()]
    rows = [x for x in rows if x["kind"] == "PREP" and x["repo"] == full]
    return rows[-1] if rows else None


def ship_one(full, d, r, execute):
    row = last_prep(full)
    if not row:
        return "SKIP no prep recorded for this repo"
    br, default = row["branch"], r["default_branch"]
    if not fl.git(d, "rev-parse", "--verify", "--quiet", "refs/heads/" + br):
        return "SKIP branch %s no longer exists locally" % br
    out = fl.git(d, "ls-remote", "origin", "refs/heads/" + default)
    if not out or out.split()[0] != row["base"]:
        return "REFUSE origin/%s moved since prep; run prep again" % default
    if not execute:
        return "WOULD push %s and open a DRAFT PR 'release: %s'" % (br, row["version"])
    if not fl.token():
        return "REFUSE no token (Contents + Pull requests: read/write)"
    if fl.git(d, "push", "-q", "origin", br) is None:
        return "FAILED push (nothing changed on GitHub)"
    try:
        st, d2, _, _ = fl.api("POST", "/repos/%s/pulls" % r["full"], {"title": "release: " + row["version"], "head": br, "base": default, "body": open(row["notes"]).read(), "draft": True})
    except Exception as e:
        return "pushed %s but the PR call failed: %s" % (br, str(e)[:120])
    fl.add("SHIP", repo=full, version=row["version"], branch=br, status=st, pr=(d2 or {}).get("html_url"))
    return "pushed %s; draft PR %s" % (br, (d2 or {}).get("html_url", "FAILED http %s" % st))


def draft_release_one(full, d, r, version, execute):
    default = r["default_branch"]
    if fl.git(d, "fetch", "-q", "--tags", "origin", default) is None:
        return "FAILED could not fetch origin/" + default
    cl = fl.git(d, "show", "origin/%s:CHANGELOG.md" % default) or ""
    if "## [%s]" % version not in cl:
        return "REFUSE CHANGELOG.md on origin/%s has no %s section; merge the release PR first" % (default, version)
    row = last_prep(full)
    body = open(row["notes"]).read() if row and row["version"] == version and os.path.exists(row["notes"]) else "See CHANGELOG.md."
    if not execute:
        return "WOULD create DRAFT release %s targeting %s" % (version, default)
    try:
        st, d2, _, _ = fl.api("POST", "/repos/%s/releases" % r["full"], {"tag_name": version, "target_commitish": default, "name": version, "body": body, "draft": True})
    except Exception as e:
        return "FAILED " + str(e)[:120]
    fl.add("RELEASE_DRAFT", repo=full, tag=version, status=st)
    return "draft release: %s" % (d2 or {}).get("html_url", "FAILED http %s" % st)


def cmd_placeholders(a):
    names = [x.strip().lower() for x in a.repos.split(",") if x.strip()] or flagships()
    lines = ["# Placeholder scan %s" % fl.STAMP, ""]
    for full in names:
        try:
            r, d = locate(full, a.roots)
        except ValueError as e:
            print("  %-34s SKIP %s" % (full, e))
            continue
        managed = d.startswith(fl.STATE)
        if managed:
            fl.git(d, "fetch", "-q", "origin")
        ref = "origin/" + r["default_branch"]
        hits = scan_placeholders(d, ref if fl.git(d, "rev-parse", "--verify", "--quiet", ref) else "HEAD")
        print("  %-34s %d marker(s)" % (full, len(hits)))
        lines += ["## " + full] + ["- `%s:%d` %s" % h for h in hits[:200]] + [""]
    open(os.path.join(fl.STATE, "placeholders.md"), "w").write("\n".join(lines))
    print("report:", os.path.join(fl.STATE, "placeholders.md"))


def cmd_prep(a):
    try:
        r, d = locate(a.repo, a.roots)
    except ValueError as e:
        sys.exit(str(e))
    prs = [int(x) if x.strip().isdigit() else x.strip() for x in a.merge_prs.split(",") if x.strip()]
    print("  %-34s %s" % (a.repo, prep_one(r["full"], d, r, a.version, prs, a.run_checks, a.execute, os.path.join(fl.STATE, "runs", fl.STAMP))))


def cmd_ship(a):
    try:
        r, d = locate(a.repo, a.roots)
    except ValueError as e:
        sys.exit(str(e))
    print("  %-34s %s" % (a.repo, ship_one(r["full"], d, r, a.execute)))


def cmd_draft(a):
    try:
        r, d = locate(a.repo, a.roots)
    except ValueError as e:
        sys.exit(str(e))
    print("  %-34s %s" % (a.repo, draft_release_one(r["full"], d, r, a.version, a.execute)))


def cmd_close(a):
    if not a.repos:
        sys.exit("close-vendored-prs needs --repos a,b")
    au = fl.jload("audit.json")
    if not au:
        sys.exit("run gh_fleet_v1.py audit first")
    for full in [x.strip() for x in a.repos.split(",") if x.strip()]:
        v = au["repos"].get(full)
        if not v or v["inv"]["archived"] or v["inv"]["fork"]:
            print("  %-34s SKIP unknown, archived or fork" % full)
            continue
        for p in [p for p in v["prs"] if p["bot"] and p["vendored"]]:
            if not a.execute:
                print("  %-34s WOULD close #%s %s" % (full, p["number"], p["title"][:60]))
                continue
            try:
                fl.api("POST", "/repos/%s/issues/%d/comments" % (full, p["number"]), {"body": "Closed by the fleet tool: this bump targets a vendored/archive folder (%s). Reopen if you want it. The security alert behind it is not dismissed." % p["path"]})
                st, _, _, _ = fl.api("PATCH", "/repos/%s/pulls/%d" % (full, p["number"]), {"state": "closed"})
                fl.add("CLOSE_PR", repo=full, number=p["number"], status=st)
                print("  %-34s closed #%s" % (full, p["number"]))
            except Exception as e:
                print("  %-34s FAILED #%s %s" % (full, p["number"], str(e)[:100]))


def cmd_fold(a):
    inv = (fl.jload("inventory.json") or {"repos": []})["repos"]
    arch = [r for r in inv if r["archived"] and not r["fork"]]
    empty = [r for r in arch if not r["size_kb"]]
    full = [r for r in arch if r["size_kb"]]
    home = lambda n: next((f.split("/")[1] for f in flagships() if n.lower().startswith(f.split("/")[1].lower())), "no obvious flagship")
    lines = ["# Fold map %s" % fl.STAMP, "", "%d archived repos are empty (size 0): nothing to fold into anything; delete them in the GitHub UI if you want them gone." % len(empty), ""]
    lines += ["## Archived but NOT empty (review by hand)"] + ["- %s (%d KB) -> %s" % (r["full"], r["size_kb"], home(r["name"])) for r in full]
    open(os.path.join(fl.STATE, "fold-map.md"), "w").write("\n".join(lines) + "\n")
    print("%d archived, %d empty, %d with content; report: %s" % (len(arch), len(empty), len(full), os.path.join(fl.STATE, "fold-map.md")))
    for r in full:
        print("  %-40s %6d KB -> %s" % (r["full"], r["size_kb"], home(r["name"])))


def selftest():
    fl.STATE = tempfile.mkdtemp()
    root = tempfile.mkdtemp()
    g = lambda d, *x: fl.git(d, *x, check=True)
    bare = os.path.join(root, "origin.git")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
    work = os.path.join(root, "work")
    subprocess.run(["git", "clone", "-q", bare, work], capture_output=True)
    for c in (["config", "user.name", "t"], ["config", "user.email", "t@t"], ["checkout", "-q", "-b", "main"]):
        g(work, *c)
    open(os.path.join(work, "a.txt"), "w").write("x\n")
    open(os.path.join(work, "vendor_archive.txt"), "w").write("keep\n")
    os.makedirs(os.path.join(work, "vendor_archive"))
    open(os.path.join(work, "vendor_archive", "n.js"), "w").write("// TODO vendored\n")
    open(os.path.join(work, "app.py"), "w").write("# TODO tidy\nprint(1)\n")
    g(work, "add", "."), g(work, *HK, "commit", "-q", "-m", "feat(core): first release feature")
    g(work, "push", "-q", "origin", "main")
    g(work, "tag", "v0.1.0"), g(work, "push", "-q", "origin", "v0.1.0")
    g(work, "checkout", "-q", "-b", "pr1")
    open(os.path.join(work, "pr.txt"), "w").write("pr\n")
    g(work, "add", "."), g(work, *HK, "commit", "-q", "-m", "fix(pr): harvest formula")
    g(work, "push", "-q", "origin", "pr1:refs/pull/243/head")
    g(work, "checkout", "-q", "main"), g(work, "checkout", "-q", "-b", "pr2")
    open(os.path.join(work, "a.txt"), "w").write("y\n")
    g(work, *HK, "commit", "-q", "-am", "docs: conflicting change")
    g(work, "push", "-q", "origin", "pr2:refs/pull/244/head")
    g(work, "checkout", "-q", "main")
    open(os.path.join(work, "a.txt"), "w").write("z\n")
    g(work, *HK, "commit", "-q", "-am", "chore: main moved on")
    g(work, "push", "-q", "origin", "main")
    g(work, "reset", "-q", "--hard", "HEAD~1")
    fl.jsave("inventory.json", {"repos": [{"full": "jesseray718/demo", "name": "demo", "archived": False, "fork": False, "default_branch": "main", "size_kb": 5, "license": "MIT"},
                                          {"full": "jesseray718/old-empty", "name": "openroot-old", "archived": True, "fork": False, "default_branch": "main", "size_kb": 0},
                                          {"full": "jesseray718/une-old", "name": "une-old", "archived": True, "fork": False, "default_branch": "main", "size_kb": 40}]})
    globals()["flagships"] = lambda: ["jesseray718/demo", "jesseray718/demo2"]
    globals()["clones_map"] = lambda: {"jesseray718/demo": work}
    globals()["clone_url"] = lambda full: bare
    iv = fl.jload("inventory.json")
    iv["repos"].append({"full": "jesseray718/demo2", "name": "demo2", "archived": False, "fork": False, "default_branch": "main", "size_kb": 5, "license": "MIT"})
    fl.jsave("inventory.json", iv)
    ok = []
    hits = scan_placeholders(work)
    ok.append(("placeholders skip vendored", [h[0] for h in hits] == ["app.py"]))
    ok.append(("flagship guard", _raises(lambda: locate("jesseray718/other", ["~"]))))
    r, d = locate("jesseray718/demo", ["~"])
    r2, d2 = locate("jesseray718/demo2", ["~"])
    ok.append(("managed clone used when none is mapped", d2.startswith(fl.STATE) and fl.git(d2, "rev-parse", "origin/main") is not None and d != d2))
    run = os.path.join(fl.STATE, "runs", "t")
    ok.append(("bad version refused", prep_one("jesseray718/demo", d, r, "1.2", [], False, False, run).startswith("REFUSE")))
    ok.append(("existing tag refused", prep_one("jesseray718/demo", d, r, "v0.1.0", [], False, False, run).startswith("REFUSE")))
    ok.append(("dry run", prep_one("jesseray718/demo", d, r, "v0.2.0", [243], False, False, run).startswith("WOULD fetch")))
    head_before = fl.git(work, "rev-parse", "HEAD")
    msg = prep_one("jesseray718/demo", d, r, "v0.2.0", [243, 244], False, True, run)
    row = last_prep("jesseray718/demo")
    ok += [("prep done", msg.startswith("DONE") and "merged [243]" in msg and "conflicts [244]" in msg), ("local checkout untouched", fl.git(work, "rev-parse", "HEAD") == head_before and fl.git(work, "status", "--porcelain") == ""),
           ("built from origin not local HEAD", fl.git(work, "show", row["branch"] + ":a.txt") == "z"), ("PR #243 content merged", fl.git(work, "show", row["branch"] + ":pr.txt") == "pr"),
           ("conflicting PR not forced in", fl.git(work, "show", row["branch"] + ":a.txt") != "y"), ("changelog written", "## [v0.2.0]" in (fl.git(work, "show", row["branch"] + ":CHANGELOG.md") or "")),
           ("changelog sections", "### Fixes" in open(row["notes"]).read() and "harvest formula" in open(row["notes"]).read()), ("placeholder counted", row["placeholders"] == 1),
           ("bundle verifies", fl.git(work, "bundle", "verify", row["bundle"]) is not None), ("worktree cleaned", "fleet-rel" not in (fl.git(work, "worktree", "list") or "")), ("ledger chain", fl.chain_ok())]
    ok.append(("ship dry run", ship_one("jesseray718/demo", d, r, False).startswith("WOULD push")))
    calls = []
    fl.token = lambda: "x"
    fl.api = lambda m, p, b=None, ok=(): (calls.append((m, p, b)) or (201, {"html_url": "https://example.test/pr/1"}, "", "100"))
    ok.append(("ship pushes and drafts", ship_one("jesseray718/demo", d, r, True).startswith("pushed") and calls[-1][2]["draft"] is True and calls[-1][2]["base"] == "main" and "Merged PRs: #243" in calls[-1][2]["body"]))
    ok.append(("branch on origin", bool(fl.git(work, "ls-remote", "origin", "refs/heads/" + row["branch"]))))
    ok.append(("draft release refused before merge", draft_release_one("jesseray718/demo", d, r, "v0.2.0", True).startswith("REFUSE")))
    other = os.path.join(root, "other")
    subprocess.run(["git", "clone", "-q", bare, other], capture_output=True)
    g(other, "config", "user.name", "t"), g(other, "config", "user.email", "t@t")
    g(other, "fetch", "-q", "origin", row["branch"]), g(other, *HK, "merge", "-q", "--no-edit", "FETCH_HEAD"), g(other, "push", "-q", "origin", "HEAD:main")
    ok.append(("draft release after merge", draft_release_one("jesseray718/demo", d, r, "v0.2.0", True).startswith("draft release") and calls[-1][2]["draft"] is True and calls[-1][2]["tag_name"] == "v0.2.0"))
    fl.jsave("audit.json", {"repos": {"jesseray718/demo": {"inv": {"archived": False, "fork": False}, "prs": [
        {"number": 5, "title": "t", "bot": True, "vendored": True, "path": "/vendor_archive/x"}, {"number": 6, "title": "t", "bot": True, "vendored": False, "path": "/"}, {"number": 7, "title": "t", "bot": False, "vendored": False, "path": ""}]}}})
    calls.clear()
    class A: repos = "jesseray718/demo"; execute = True
    cmd_close(A)
    ok.append(("closes only vendored bot PRs", [c[1] for c in calls] == ["/repos/jesseray718/demo/issues/5/comments", "/repos/jesseray718/demo/pulls/5"] and calls[1][2] == {"state": "closed"}))
    bad = 0
    for n, v in ok:
        print("%-44s %s" % (n, "ok" if v else "WRONG"))
        bad += 0 if v else 1
    shutil.rmtree(root, ignore_errors=True)
    shutil.rmtree(fl.STATE, ignore_errors=True)
    print("SELFTEST", "PASS" if not bad else "FAIL (%d)" % bad)
    return 1 if bad else 0


def _raises(f):
    try:
        f()
    except ValueError:
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for n in ("selftest", "fold-map"):
        sp.add_parser(n)
    for n in ("placeholders", "prep", "ship", "draft-release", "close-vendored-prs"):
        x = sp.add_parser(n)
        x.add_argument("--repo", default=""); x.add_argument("--repos", default=""); x.add_argument("--version", default="")
        x.add_argument("--merge-prs", default=""); x.add_argument("--run-checks", action="store_true"); x.add_argument("--execute", action="store_true")
        x.add_argument("--roots", nargs="*", default=["~"])
    a = ap.parse_args()
    if a.cmd == "selftest":
        sys.exit(selftest())
    {"placeholders": cmd_placeholders, "prep": cmd_prep, "ship": cmd_ship, "draft-release": cmd_draft, "close-vendored-prs": cmd_close, "fold-map": cmd_fold}[a.cmd](a)


if __name__ == "__main__":
    main()
