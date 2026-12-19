#!/usr/bin/env python3
"""gh_fleet_v1.py - audit / plan / apply / publish / release across ALL repos of one GitHub account. stdlib + git only, NO model.
READ-ONLY by default. Nothing is written anywhere unless you pass --execute, and no command ever merges, force-pushes, deletes or publishes.
  inventory                         list every repo (needs a token to see private ones) -> inventory.json + summary
  audit [--limit N] [--all]         per active repo: file-tree checks, open PRs, latest release -> audit.json / audit.md
  prs                               triage of open PRs from the last audit (bots, vendored paths, major bumps)
  plan                              proposed NEW files per repo (SECURITY.md, dependabot.yml, README stub) -> plan.json; never edits or deletes
  apply [--repos a,b] [--roots R..] [--execute]
                                    local only: bundle backup, then a chore/fleet-<UTC> branch built in a temporary git worktree (your checkout is untouched)
  publish --repos a,b [--execute]   push that branch (no force) and open a DRAFT pull request; the repo list is mandatory
  release --repos a,b --tag vX.Y.Z [--execute]   create a DRAFT release (you publish it in the GitHub UI)
  verify | status | selftest
Rules baked in: archived repos and forks are skipped; dirty worktrees are skipped; the default branch is never touched; every action is appended
to a hash-chained ledger; the token is read from GITHUB_TOKEN or ~/.config/openroot/github_token (must be mode 600) and is never printed.
State: ~/openroot/state/gh-fleet/ (override FLEET_DIR). Owner: FLEET_OWNER (default jesseray718)."""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request

H = os.path.expanduser("~")
STATE = os.environ.get("FLEET_DIR", os.path.join(H, "openroot", "state", "gh-fleet"))
OWNER = os.environ.get("FLEET_OWNER", "jesseray718")
API = "https://api.github.com"
STAMP = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
VENDOR = re.compile(r"(^|/)(node_modules|vendor|vendor_archive|attic|third_party|salvage|\.venv|venv|site-packages)(/|$)")
ECO = {"package.json": "npm", "requirements.txt": "pip", "pyproject.toml": "pip", "Pipfile": "pip", "Cargo.toml": "cargo", "go.mod": "gomod",
       "Gemfile": "bundler", "pom.xml": "maven", "composer.json": "composer"}
SECRET = re.compile(r"(^|/)(\.env(\.[\w.-]+)?|id_rsa|id_ed25519|id_ecdsa|[^/]*\.pem|[^/]*\.p12|[^/]*\.pfx|[^/]*\.key|keys\.env|credentials[\w.-]*\.json|\.npmrc|\.pypirc|\.netrc|\.git-credentials|[^/]*\.kdbx)$", re.I)
SAFE = re.compile(r"\.(example|sample|template|dist)$", re.I)
HIGH_NAMES = re.compile(r"(^|/)(\.env|id_rsa|id_ed25519|id_ecdsa|[^/]*\.pem|[^/]*\.p12|[^/]*\.pfx|keys\.env|\.git-credentials|\.netrc)$", re.I)


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def jsave(name, obj, run=None):
    os.makedirs(STATE, exist_ok=True)
    for base in [STATE] + ([run] if run else []):
        os.makedirs(base, exist_ok=True)
        t = os.path.join(base, name + ".tmp")
        json.dump(obj, open(t, "w"), indent=1, sort_keys=True)
        os.replace(t, os.path.join(base, name))


def jload(name):
    try:
        return json.load(open(os.path.join(STATE, name)))
    except Exception:
        return None


def ledger_rows():
    p = os.path.join(STATE, "ledger.jsonl")
    return [l.rstrip("\n") for l in open(p) if l.strip()] if os.path.exists(p) else []


def add(kind, **kw):
    rows = ledger_rows()
    e = {"kind": kind, "prev": sha(rows[-1]) if rows else "0" * 64, "utc": STAMP}
    e.update(kw)
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, "ledger.jsonl"), "a") as f:
        f.write(json.dumps(e, sort_keys=True) + "\n")


def chain_ok():
    prev = "0" * 64
    for l in ledger_rows():
        if json.loads(l).get("prev") != prev:
            return False
        prev = sha(l)
    return True


def token():
    t = os.environ.get("GITHUB_TOKEN", "")
    if not t:
        p = os.path.join(H, ".config", "openroot", "github_token")
        if os.path.exists(p):
            if os.stat(p).st_mode & 0o077:
                sys.exit("refusing to read %s: run chmod 600 on it" % p)
            t = open(p).readline().strip()
    return t


def api(method, path, body=None, ok=(200, 201, 404, 409)):
    url = path if path.startswith("http") else API + path
    assert url.startswith("https://api.github.com/"), url
    hdr = {"Accept": "application/vnd.github+json", "User-Agent": "openroot-fleet/1", "X-GitHub-Api-Version": "2022-11-28"}
    if token():
        hdr["Authorization"] = "Bearer " + token()
    data = json.dumps(body).encode() if body is not None else None
    if data:
        hdr["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr, method=method), timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None), r.headers.get("Link", ""), r.headers.get("X-RateLimit-Remaining")
    except urllib.error.HTTPError as e:
        raw = e.read()
        if e.code in ok:
            return e.code, (json.loads(raw) if raw else None), "", e.headers.get("X-RateLimit-Remaining")
        raise RuntimeError("%s %s -> HTTP %d %s" % (method, path.split("?")[0], e.code, raw[:160].decode("utf-8", "replace")))


def pages(path):
    url = API + path if not path.startswith("http") else path
    while url:
        st, d, link, rem = api("GET", url)
        if rem is not None and int(rem) < 15:
            sys.exit("GitHub rate limit nearly exhausted (%s left); wait and re-run" % rem)
        yield d if isinstance(d, list) else []
        m = re.search(r'<([^>]+)>;\s*rel="next"', link or "")
        url = m.group(1) if m else None


def git(d, *args, check=False):
    r = subprocess.run(["git", "-C", d] + list(args), capture_output=True, text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), timeout=300)
    if check and r.returncode:
        raise RuntimeError("git %s: %s" % (" ".join(args[:2]), r.stderr.strip()[:200]))
    return r.stdout.strip() if r.returncode == 0 else None


def analyze_tree(tree, truncated=False):
    blobs = [t for t in tree if t.get("type") == "blob"]
    paths = [t["path"] for t in blobs]
    root = {p.lower() for p in paths if "/" not in p}
    low = {p.lower() for p in paths}
    r = {"files": len(paths), "truncated": bool(truncated),
         "readme": any(re.match(r"readme(\.\w+)?$", p) for p in root), "license": any(re.match(r"(license|licence|copying)(\.\w+)?$", p) for p in root),
         "gitignore": ".gitignore" in root, "security": "security.md" in root or ".github/security.md" in low,
         "ci": any(p.startswith(".github/workflows/") and p.endswith((".yml", ".yaml")) for p in low),
         "dependabot": ".github/dependabot.yml" in low or ".github/dependabot.yaml" in low,
         "changelog": any(re.match(r"changelog(\.\w+)?$", p) for p in root)}
    man = [p for p in paths if p.rsplit("/", 1)[-1] in ECO and not VENDOR.search(p)]
    vman = [p for p in paths if p.rsplit("/", 1)[-1] in ECO and VENDOR.search(p)]
    r["manifests"], r["vendored_manifests"] = man[:20], vman[:20]
    r["secret_names"] = [p for p in paths if SECRET.search(p) and not SAFE.search(p)][:20]
    r["big_files"] = [[t["path"], t.get("size", 0)] for t in blobs if t.get("size", 0) > 50 * 2**20][:10]
    return r


def classify_pr(p):
    u = p.get("user") or {}
    bot = str(u.get("login", "")).endswith("[bot]") or u.get("type") == "Bot"
    title = p.get("title", "")
    m = re.search(r"from ([\w.\-]+) to ([\w.\-]+)", title)
    a, b = (re.match(r"v?(\d+)", m.group(1)), re.match(r"v?(\d+)", m.group(2))) if m else (None, None)
    major = bool(a and b and a.group(1) != b.group(1))
    d = re.search(r" in (/\S+)$", title)
    path = d.group(1) if d else ""
    vend = bool(path and VENDOR.search(path.strip("/")))
    if bot and vend:
        rec = "close, or tell Dependabot to ignore this path (bump inside a vendored/archived folder)"
    elif bot and major:
        rec = "review: MAJOR version bump, test before merging"
    elif bot:
        rec = "merge after CI passes (minor/patch bump)"
    else:
        rec = "your own PR: review and merge it yourself"
    return {"number": p.get("number"), "title": title[:110], "author": u.get("login", ""), "bot": bot, "major": major, "path": path, "vendored": vend, "rec": rec, "url": p.get("html_url", "")}


def findings(inv, a, prs):
    f = []
    if a.get("empty"):
        return [("LOW", "repository is empty")]
    if a["secret_names"]:
        hi = [p for p in a["secret_names"] if HIGH_NAMES.search(p) and not SAFE.search(p)]
        f.append(("HIGH" if hi else "MED", "secret-looking file names tracked: " + ", ".join(a["secret_names"][:5])))
    if a["big_files"]:
        f.append(("MED", "files over 50 MiB: " + ", ".join("%s (%d MiB)" % (p, s // 2**20) for p, s in a["big_files"][:3])))
    if a["truncated"]:
        f.append(("MED", "file tree was truncated by GitHub; the checks below are incomplete"))
    lic = inv.get("license")
    if not a["license"] and not lic:
        f.append(("MED", "no license (owner decision; the script never adds one)"))
    elif lic == "NOASSERTION":
        f.append(("MED", "license file present but GitHub cannot identify it (NOASSERTION)"))
    if not a["readme"]:
        f.append(("MED", "no README"))
    if str(inv.get("description") or "").startswith("[ARCHIVED]") and not inv.get("archived"):
        f.append(("MED", "description says ARCHIVED but the repository is not archived"))
    if a["vendored_manifests"]:
        f.append(("LOW", "dependency manifests inside vendored/archived folders (source of noisy bot PRs): " + ", ".join(a["vendored_manifests"][:2])))
    if a["manifests"] and not a["dependabot"]:
        f.append(("LOW", "dependency manifests but no dependabot.yml"))
    for k, msg in (("security", "no SECURITY.md"), ("ci", "no CI workflow"), ("gitignore", "no .gitignore")):
        if not a[k]:
            f.append(("LOW", msg))
    if not inv.get("description"):
        f.append(("LOW", "no description"))
    nb = [p for p in prs if p["bot"] and p["vendored"]]
    if nb:
        f.append(("LOW", "%d open bot PR(s) in vendored paths" % len(nb)))
    return f


def dependabot_yml(manifests, ci):
    seen = []
    for p in manifests:
        k = (ECO[p.rsplit("/", 1)[-1]], "/" + p.rsplit("/", 1)[0] if "/" in p else "/")
        if k not in seen:
            seen.append(k)
    out = ["version: 2", "updates:"]
    for eco, d in seen[:10]:
        out += ['  - package-ecosystem: "%s"' % eco, '    directory: "%s"' % d, "    schedule:", '      interval: "weekly"', "    open-pull-requests-limit: 3"]
    if ci:
        out += ['  - package-ecosystem: "github-actions"', '    directory: "/"', "    schedule:", '      interval: "weekly"']
    return "\n".join(out) + "\n"


SECURITY_MD = ("# Security Policy\n\n## Reporting a vulnerability\nPlease report suspected vulnerabilities privately using the \"Report a vulnerability\" button on this repository's Security tab. "
               "If that is not available, open a minimal issue asking for a private contact channel and do not include exploit details.\n\n## Supported versions\nOnly the default branch is supported unless a release says otherwise.\n")


def plan_for(inv, a):
    acts = []
    if a.get("empty"):
        return acts
    if not a["security"]:
        acts.append({"path": "SECURITY.md", "content": SECURITY_MD, "reason": "no security policy"})
    if a["manifests"] and not a["dependabot"]:
        acts.append({"path": ".github/dependabot.yml", "content": dependabot_yml(a["manifests"], a["ci"]), "reason": "dependency manifests outside vendored folders, no dependabot config"})
    if not a["readme"]:
        acts.append({"path": "README.md", "content": "# %s\n\n%s\n\n## Status\nTODO\n" % (inv["name"], inv.get("description") or "TODO: describe this project."), "reason": "no README"})
    return acts


def remote_name(url):
    m = re.search(r"github\.com[:/]+([^/]+)/([^/]+?)(?:\.git)?/?$", url or "")
    return (m.group(1) + "/" + m.group(2)).lower() if m else None


def local_clones(roots, maxdepth=4):
    skip = {"node_modules", ".cache", ".local", "venvs", "models", "pods", "workareas", "quarantine", "__pycache__", "openroot-lab", "backups", "zim", "models-crew", "snap", ".npm", ".cargo", ".rustup", "go"}
    out = {}
    for root in roots:
        root = os.path.expanduser(root)
        for dp, dns, fns in os.walk(root):
            if ".git" in dns or ".git" in fns:
                dns[:] = []
                n = remote_name(git(dp, "remote", "get-url", "origin"))
                if n and dp not in out.setdefault(n, []):
                    out[n].append(dp)
                continue
            if dp[len(root):].count(os.sep) >= maxdepth:
                dns[:] = []
            dns[:] = [d for d in dns if d not in skip]
    return out


def apply_one(full, d, acts, execute, run):
    st = git(d, "status", "--porcelain")
    if st is None:
        return "SKIP not a usable git repo"
    if st:
        return "SKIP dirty worktree (%d changes)" % len(st.splitlines())
    head = git(d, "rev-parse", "HEAD")
    if not head:
        return "SKIP no commits"
    if not (git(d, "config", "user.name") and git(d, "config", "user.email")):
        return "SKIP no git identity configured"
    branch = "chore/fleet-" + STAMP
    if git(d, "rev-parse", "--verify", "--quiet", "refs/heads/" + branch):
        return "SKIP branch exists"
    new = [x for x in acts if subprocess.run(["git", "-C", d, "cat-file", "-e", "HEAD:" + x["path"]], capture_output=True).returncode != 0]
    if not new:
        return "SKIP nothing to add (files already exist)"
    if not execute:
        return "WOULD add %s on %s" % (", ".join(x["path"] for x in new), branch)
    os.makedirs(os.path.join(run, "bundles"), exist_ok=True)
    bundle = os.path.join(run, "bundles", full.replace("/", "__") + ".bundle")
    git(d, "bundle", "create", bundle, "--all", check=True)
    git(d, "bundle", "verify", bundle, check=True)
    tmp = tempfile.mkdtemp(prefix="fleet-wt-")
    wt = os.path.join(tmp, "wt")
    try:
        git(d, "worktree", "add", "-q", "-b", branch, wt, head, check=True)
        for x in new:
            p = os.path.join(wt, x["path"])
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w").write(x["content"])
        git(wt, "add", "--", *[x["path"] for x in new], check=True)
        git(wt, "-c", "commit.gpgsign=false", "commit", "-q", "--no-verify", "-m", "chore(fleet): add " + ", ".join(x["path"] for x in new), check=True)
        sha_new = git(d, "rev-parse", branch)
    except Exception as e:
        git(d, "worktree", "remove", "--force", wt)
        git(d, "branch", "-D", branch)
        shutil.rmtree(tmp, ignore_errors=True)
        return "FAILED %s (branch removed, nothing else changed)" % str(e)[:120]
    git(d, "worktree", "remove", "--force", wt)
    shutil.rmtree(tmp, ignore_errors=True)
    add("APPLY", repo=full, branch=branch, base=head, commit=sha_new, files=[x["path"] for x in new], bundle=bundle, bundle_sha256=sha(open(bundle, "rb").read()))
    return "DONE %s %s (backup bundle %s)" % (branch, sha_new[:10], os.path.basename(bundle))


def pick(a):
    return [r.strip().lower() for r in (a.repos or "").split(",") if r.strip()]


def cmd_inventory(a):
    path = "/user/repos?per_page=100&affiliation=owner&sort=pushed" if token() else "/users/%s/repos?per_page=100&type=owner&sort=pushed" % OWNER
    repos = []
    for pg in pages(path):
        repos += pg
    keep = []
    for r in repos:
        if (r.get("owner") or {}).get("login", "").lower() != OWNER.lower():
            continue
        keep.append({"name": r["name"], "full": r["full_name"], "private": r["private"], "archived": r["archived"], "fork": r["fork"], "default_branch": r.get("default_branch"),
                     "pushed_at": r.get("pushed_at"), "size_kb": r.get("size"), "open_issues": r.get("open_issues_count"), "license": (r.get("license") or {}).get("spdx_id"),
                     "description": r.get("description"), "pages": r.get("has_pages"), "can_push": (r.get("permissions") or {}).get("push")})
    jsave("inventory.json", {"owner": OWNER, "utc": STAMP, "token": bool(token()), "repos": keep}, os.path.join(STATE, "runs", STAMP))
    act = [r for r in keep if not r["archived"]]
    print("owner %s | token %s | %d repos | %d active (%d public, %d private) | %d archived | %d forks" % (OWNER, "yes" if token() else "NO (public repos only)", len(keep), len(act),
          sum(1 for r in act if not r["private"]), sum(1 for r in act if r["private"]), len(keep) - len(act), sum(1 for r in keep if r["fork"])))
    print("no license:", sum(1 for r in act if not r["license"]), "| NOASSERTION:", sum(1 for r in act if r["license"] == "NOASSERTION"), "| no description:", sum(1 for r in act if not r["description"]))
    for r in sorted(act, key=lambda x: -(x["size_kb"] or 0))[:5]:
        print("  largest: %-34s %7.1f MiB  issues %s" % (r["full"], (r["size_kb"] or 0) / 1024, r["open_issues"]))
    add("INVENTORY", repos=len(keep), active=len(act))


def cmd_audit(a):
    inv = jload("inventory.json")
    if not inv:
        sys.exit("run inventory first")
    todo = [r for r in inv["repos"] if (a.all or not r["archived"]) and not r["fork"]][: a.limit or None]
    res = {}
    for r in todo:
        full = r["full"]
        try:
            st, d, _, rem = api("GET", "/repos/%s/git/trees/%s?recursive=1" % (full, r["default_branch"]))
            ana = analyze_tree(d.get("tree", []), d.get("truncated")) if st == 200 else {"empty": True, **analyze_tree([])}
            prs = [classify_pr(p) for pg in pages("/repos/%s/pulls?state=open&per_page=100" % full) for p in pg]
            st2, rel, _, _ = api("GET", "/repos/%s/releases/latest" % full)
            res[full] = {"inv": r, "tree": ana, "prs": prs, "latest_release": (rel or {}).get("tag_name") if st2 == 200 else None, "findings": findings(r, ana, prs)}
        except Exception as e:
            res[full] = {"inv": r, "error": str(e)[:200], "findings": [("MED", "audit failed: " + str(e)[:100])], "prs": [], "tree": {}}
        print("  %-36s %s" % (full, "; ".join("%s:%d" % (s, sum(1 for x, _ in res[full]["findings"] if x == s)) for s in ("HIGH", "MED", "LOW"))))
    jsave("audit.json", {"utc": STAMP, "repos": res}, os.path.join(STATE, "runs", STAMP))
    tot = {s: sum(1 for v in res.values() for x, _ in v["findings"] if x == s) for s in ("HIGH", "MED", "LOW")}
    lines = ["# Fleet audit %s" % STAMP, "", "%d repos audited. Findings: %s" % (len(res), tot), ""]
    for full, v in sorted(res.items(), key=lambda kv: -sum(1 for x, _ in kv[1]["findings"] if x == "HIGH")):
        lines.append("## %s" % full)
        lines += ["- **%s** %s" % (s, t) for s, t in v["findings"]] or ["- clean"]
        lines.append("")
    open(os.path.join(STATE, "audit.md"), "w").write("\n".join(lines))
    print("totals", tot, "| report:", os.path.join(STATE, "audit.md"))
    add("AUDIT", repos=len(res), totals=tot)


def cmd_prs(a):
    au = jload("audit.json")
    if not au:
        sys.exit("run audit first")
    n = 0
    for full, v in au["repos"].items():
        for p in v["prs"]:
            n += 1
            print("%-30s #%-4s %-9s %s\n      -> %s\n      %s" % (full, p["number"], "bot" if p["bot"] else "owner", p["title"][:80], p["rec"], p["url"]))
    print("%d open PRs. The script never merges or closes them." % n)


def cmd_plan(a):
    au, inv = jload("audit.json"), jload("inventory.json")
    if not au:
        sys.exit("run audit first")
    if not (inv or {}).get("token"):
        print("note: the inventory was made without a token, so push permission is unknown and the plan will be empty")
    plan, decisions = {}, {}
    for full, v in au["repos"].items():
        if v.get("error") or v["inv"]["archived"] or v["inv"]["fork"] or not v["inv"].get("can_push"):
            continue
        acts = plan_for(v["inv"], v["tree"])
        if acts:
            plan[full] = acts
        dec = [t for s, t in v["findings"] if "license" in t or "ARCHIVED" in t or s == "HIGH"]
        if dec:
            decisions[full] = dec
    jsave("plan.json", {"utc": STAMP, "plan": plan, "owner_decisions": decisions}, os.path.join(STATE, "runs", STAMP))
    print("%d repos get new files; %d repos need YOUR decision (license, archive state, secret-looking names)" % (len(plan), len(decisions)))
    for full, acts in sorted(plan.items()):
        print("  %-36s + %s" % (full, ", ".join(x["path"] for x in acts)))
    for full, dec in sorted(decisions.items()):
        print("  DECIDE %-30s %s" % (full, " | ".join(dec)[:140]))
    add("PLAN", repos=len(plan), decisions=len(decisions))


def cmd_apply(a):
    pl = jload("plan.json")
    if not pl:
        sys.exit("run plan first")
    want = pick(a)
    clones = local_clones(a.roots)
    run = os.path.join(STATE, "runs", STAMP)
    for full, acts in sorted(pl["plan"].items()):
        if want and full.lower() not in want:
            continue
        c = clones.get(full.lower(), [])
        if not c:
            print("  %-36s SKIP no local clone found under %s" % (full, ", ".join(a.roots)))
        elif len(c) > 1:
            print("  %-36s SKIP %d local clones (ambiguous): %s" % (full, len(c), ", ".join(c)))
        else:
            print("  %-36s %s" % (full, apply_one(full, c[0], acts, a.execute, run)))
    print("(dry run: nothing changed; add --execute to build the branches)" if not a.execute else "done; backups and ledger rows are in " + STATE)


def cmd_publish(a):
    if not a.repos:
        sys.exit("publish needs --repos a,b (never 'all')")
    if not token():
        sys.exit("no token (GITHUB_TOKEN or ~/.config/openroot/github_token, Contents + Pull requests: read/write)")
    inv = {r["full"].lower(): r for r in (jload("inventory.json") or {"repos": []})["repos"]}
    clones = local_clones(a.roots)
    for full in pick(a):
        r, c = inv.get(full), clones.get(full, [])
        if not r or r["archived"] or r["fork"] or len(c) != 1:
            print("  %-36s SKIP (unknown, archived, fork, or not exactly one local clone)" % full)
            continue
        d = c[0]
        brs = (git(d, "for-each-ref", "--sort=-creatordate", "--format=%(refname:short)", "refs/heads/chore/fleet-*") or "").splitlines()
        if not brs:
            print("  %-36s SKIP no chore/fleet-* branch" % full)
            continue
        br = brs[0]
        if a.execute and git(d, "fetch", "-q", "origin", r["default_branch"]) is None:
            print("  %-36s SKIP could not fetch origin/%s" % (full, r["default_branch"]))
            continue
        base = "origin/" + r["default_branch"]
        ahead = git(d, "rev-list", "--count", "%s..%s" % (base, br))
        if ahead is None:
            print("  %-36s SKIP %s is not fetched locally yet (--execute fetches it first)" % (full, base))
            continue
        if ahead != "1":
            print("  %-36s SKIP branch is %s commits ahead of %s (expected exactly 1); recreate it from a clean base" % (full, ahead, base))
            continue
        files = (git(d, "diff", "--name-only", "%s..%s" % (base, br)) or "").splitlines()
        if not a.execute:
            print("  %-36s WOULD push %s and open a DRAFT PR adding %s" % (full, br, ", ".join(files)))
            continue
        if git(d, "push", "-q", "origin", br) is None:
            print("  %-36s FAILED push (nothing was changed on GitHub)" % full)
            continue
        body = "Opened by gh_fleet_v1 as a DRAFT. Adds: %s.\n\nReview before marking ready; nothing is merged automatically." % ", ".join(files)
        try:
            st, d2, _, _ = api("POST", "/repos/%s/pulls" % r["full"], {"title": "chore(fleet): " + ", ".join(files), "head": br, "base": r["default_branch"], "body": body, "draft": True})
        except Exception as e:
            print("  %-36s pushed %s but the PR call failed: %s" % (full, br, str(e)[:120]))
            continue
        print("  %-36s pushed %s; draft PR %s" % (full, br, (d2 or {}).get("html_url", "FAILED http %s" % st)))
        add("PUBLISH", repo=r["full"], branch=br, status=st, pr=(d2 or {}).get("html_url"))


def cmd_release(a):
    if not (a.repos and a.tag):
        sys.exit("release needs --repos a,b and --tag vX.Y.Z")
    inv = {r["full"].lower(): r for r in (jload("inventory.json") or {"repos": []})["repos"]}
    for full in pick(a):
        r = inv.get(full)
        if not r or r["archived"]:
            print("  %-36s SKIP unknown or archived" % full)
        elif not a.execute:
            print("  %-36s WOULD create DRAFT release %s from %s with generated notes" % (full, a.tag, r["default_branch"]))
        else:
            try:
                st, d, _, _ = api("POST", "/repos/%s/releases" % r["full"], {"tag_name": a.tag, "target_commitish": r["default_branch"], "name": a.tag, "draft": True, "generate_release_notes": True})
            except Exception as e:
                print("  %-36s FAILED %s" % (full, str(e)[:120]))
                continue
            print("  %-36s draft release: %s" % (full, (d or {}).get("html_url", "FAILED http %s" % st)))
            add("RELEASE_DRAFT", repo=r["full"], tag=a.tag, status=st)


def cmd_verify(a):
    ok = chain_ok()
    print("ledger chain intact:", ok, "| rows:", len(ledger_rows()))
    bad = 0
    for l in ledger_rows():
        e = json.loads(l)
        if e["kind"] == "APPLY":
            good = os.path.exists(e["bundle"]) and sha(open(e["bundle"], "rb").read()) == e["bundle_sha256"]
            bad += 0 if good else 1
            print("  %-34s backup %s" % (e["repo"], "ok" if good else "MISSING OR CHANGED"))
    sys.exit(0 if ok and not bad else 1)


def selftest():
    global STATE
    STATE = tempfile.mkdtemp()
    ok = []
    tree = [{"path": p, "type": "blob", "size": 10} for p in ["README.md", "LICENSE", ".gitignore", "package.json", "app/requirements.txt", "vendor_archive/ui/package.json", ".env", ".env.example", "deploy/id_rsa"]]
    tree.append({"path": "big.bin", "type": "blob", "size": 60 * 2**20})
    an = analyze_tree(tree)
    ok += [("tree readme/license", an["readme"] and an["license"] and an["gitignore"]), ("tree manifests", an["manifests"] == ["package.json", "app/requirements.txt"] and an["vendored_manifests"] == ["vendor_archive/ui/package.json"]),
           ("secret names", an["secret_names"] == [".env", "deploy/id_rsa"]), ("big file", an["big_files"] == [["big.bin", 60 * 2**20]])]
    inv = {"name": "x", "license": None, "description": "[ARCHIVED] merged", "archived": False}
    fs = findings(inv, an, [])
    ok += [("findings high", ("HIGH", "secret-looking file names tracked: .env, deploy/id_rsa") in fs), ("findings archived text", any("ARCHIVED" in t for _, t in fs))]
    t1 = classify_pr({"number": 17, "title": "chore(deps-dev): bump vite from 7.3.5 to 7.3.8 in /vendor_archive/sync-from-kai/tools/ui", "user": {"login": "dependabot[bot]", "type": "Bot"}})
    t2 = classify_pr({"number": 16, "title": "chore(deps-dev): bump @sveltejs/kit from 2.60.1 to 3.5.0 in /app/ui", "user": {"login": "dependabot[bot]", "type": "Bot"}})
    t3 = classify_pr({"number": 243, "title": "FTS5 harvest formula + undeniable baseline receipt", "user": {"login": "jesseray718", "type": "User"}})
    t4 = classify_pr({"number": 19, "title": "chore(deps-dev): bump vite from 7.3.5 to 7.3.8 in /data/attic/friction-salvage-1/salvage/repo-root/tools/ui", "user": {"login": "dependabot[bot]", "type": "Bot"}})
    ok += [("pr vendored", t1["vendored"] and "close" in t1["rec"]), ("pr major", t2["major"] and not t2["vendored"] and "MAJOR" in t2["rec"]), ("pr owner", not t3["bot"] and "your own" in t3["rec"]), ("pr attic path", t4["vendored"])]
    y = dependabot_yml(["package.json", "app/requirements.txt"], True)
    ok += [("dependabot yml", 'package-ecosystem: "npm"' in y and 'directory: "/app"' in y and "github-actions" in y)]
    ok += [("remote parse", remote_name("git@github.com:JesseRay718/Foo.git") == "jesseray718/foo" and remote_name("https://github.com/a/b") == "a/b" and remote_name("https://example.com/a/b") is None)]
    parent = tempfile.mkdtemp()
    repo = os.path.join(parent, "demo")
    os.makedirs(repo)
    for cmd in (["init", "-q", "-b", "main"], ["config", "user.name", "t"], ["config", "user.email", "t@t"]):
        git(repo, *cmd, check=True)
    open(os.path.join(repo, "a.txt"), "w").write("x")
    git(repo, "add", "."), git(repo, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init", check=True)
    git(repo, "remote", "add", "origin", "https://github.com/jesseray718/demo.git")
    acts = [{"path": "SECURITY.md", "content": SECURITY_MD, "reason": "t"}, {"path": ".github/dependabot.yml", "content": y, "reason": "t"}]
    run = os.path.join(STATE, "runs", "t")
    ok.append(("clone discovery", local_clones([parent]).get("jesseray718/demo") == [repo]))
    ok.append(("dry run", apply_one("jesseray718/demo", repo, acts, False, run).startswith("WOULD add SECURITY.md")))
    before = git(repo, "rev-parse", "HEAD")
    msg = apply_one("jesseray718/demo", repo, acts, True, run)
    brs = (git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/chore/fleet-*") or "").splitlines()
    ok += [("apply done", msg.startswith("DONE")), ("branch created", len(brs) == 1), ("main untouched", git(repo, "rev-parse", "main") == before and git(repo, "status", "--porcelain") == ""),
           ("files only on branch", git(repo, "show", brs[0] + ":SECURITY.md") is not None and git(repo, "cat-file", "-e", "main:SECURITY.md") is None),
           ("worktree cleaned", "wt" not in (git(repo, "worktree", "list") or "")), ("ledger chain", chain_ok())]
    open(os.path.join(repo, "dirty.txt"), "w").write("y")
    ok.append(("dirty skipped", apply_one("jesseray718/demo", repo, acts, True, run).startswith("SKIP dirty")))
    os.remove(os.path.join(repo, "dirty.txt"))
    ok.append(("second apply on same branch name skips", apply_one("jesseray718/demo", repo, acts, True, run).startswith("SKIP branch exists")))
    e = [json.loads(l) for l in ledger_rows() if json.loads(l)["kind"] == "APPLY"][0]
    ok.append(("bundle backup verifies", git(repo, "bundle", "verify", e["bundle"]) is not None and sha(open(e["bundle"], "rb").read()) == e["bundle_sha256"]))
    bad = 0
    for n, g in ok:
        print("%-44s %s" % (n, "ok" if g else "WRONG"))
        bad += 0 if g else 1
    shutil.rmtree(parent, ignore_errors=True)
    shutil.rmtree(STATE, ignore_errors=True)
    print("SELFTEST", "PASS" if not bad else "FAIL (%d)" % bad)
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for n in ("inventory", "prs", "plan", "verify", "selftest", "status"):
        sp.add_parser(n)
    x = sp.add_parser("audit"); x.add_argument("--limit", type=int, default=0); x.add_argument("--all", action="store_true")
    for n in ("apply", "publish", "release"):
        x = sp.add_parser(n); x.add_argument("--repos", default=""); x.add_argument("--execute", action="store_true")
        x.add_argument("--roots", nargs="*", default=["~"])
        if n == "release":
            x.add_argument("--tag", default="")
    a = ap.parse_args()
    if a.cmd == "selftest":
        sys.exit(selftest())
    if a.cmd == "status":
        inv, au = jload("inventory.json"), jload("audit.json")
        print("inventory:", inv["utc"] if inv else "none", "| audit:", au["utc"] if au else "none", "| ledger rows:", len(ledger_rows()), "| chain intact:", chain_ok(), "| token:", bool(token()))
        return
    {"inventory": cmd_inventory, "audit": cmd_audit, "prs": cmd_prs, "plan": cmd_plan, "apply": cmd_apply, "publish": cmd_publish, "release": cmd_release, "verify": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    main()
