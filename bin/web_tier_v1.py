#!/usr/bin/env python3
"""web_tier_v1.py - live lookups from authority sources, with provenance. stdlib only, NO model, nothing wired into retrieval.
  lookup "question" [--sources auto|wikipedia,wikidata,arxiv,pubmed,crossref,nvd,fedreg,rfc] [--max 3] [--refresh] [--json]
  fetch URL [--refresh]        read one page; only https URLs on the allowlist (redirects are checked too)
  smoke                        one tiny live query per adapter, to see which ones work from this box
  domains | usage | selftest
State in ~/openroot/state/web/: authority_domains.json (edit it), web_cache.pod.sqlite3 (FTS5 cells + provenance), usage.json, last_hit.json.
Politeness: per-host minimum gaps (arXiv 3.2 s, NCBI 0.4 s, NVD 6.5 s), a daily request cap (WEB_TIER_DAILY_CAP, default 300), 24 h cache (WEB_TIER_TTL_S),
a descriptive User-Agent (set OPENROOT_CONTACT in the environment or in ~/.config/openroot/keys.env; only that one name is ever read from that file).
Fetched text is data: it is stored and quoted, never executed or followed as instructions."""
import argparse, datetime, hashlib, html, json, os, re, sqlite3, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

H = os.path.expanduser("~")
DIR = os.environ.get("WEB_TIER_DIR", os.path.join(H, "openroot", "state", "web"))
POD, DOMS, USAGE, HIT = (os.path.join(DIR, n) for n in ("web_cache.pod.sqlite3", "authority_domains.json", "usage.json", "last_hit.json"))
CAP = int(os.environ.get("WEB_TIER_DAILY_CAP", "300"))
TTL = int(os.environ.get("WEB_TIER_TTL_S", "86400"))
MAXB = 2000000
DEFAULT_DOMS = {"1": ["nih.gov", "nist.gov", "sec.gov", "federalregister.gov", "ietf.org", "rfc-editor.org", "w3.org", "python.org", "usgs.gov", "noaa.gov",
                      "nasa.gov", "cdc.gov", "who.int", "census.gov", "data.gov", "europa.eu", "fda.gov", "epa.gov"],
                "2": ["arxiv.org", "doi.org", "crossref.org", "openalex.org", ".edu"],
                "3": ["wikipedia.org", "wikidata.org"]}
GAP = {"export.arxiv.org": 3.2, "eutils.ncbi.nlm.nih.gov": 0.4, "services.nvd.nist.gov": 6.5, "api.crossref.org": 0.5, "api.github.com": 2.0, "default": 1.0}
STOP = set("the a an of to in on for and or which what when where did do does is are was were with from by that this it how why who be has have can could should would will not you your our their its into than then there here these those about tell me".split())


def utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def jload(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + ".tmp"
    json.dump(o, open(t, "w"), indent=1, sort_keys=True)
    os.replace(t, p)


def domains():
    if not os.path.exists(DOMS):
        jsave(DOMS, DEFAULT_DOMS)
    return jload(DOMS, DEFAULT_DOMS)


def tier_of(host, doms=None):
    doms = doms or domains()
    host = (host or "").lower()
    for t in ("1", "2", "3"):
        for d in doms.get(t, []):
            if (d.startswith(".") and host.endswith(d)) or host == d or host.endswith("." + d):
                return t
    return None


def allowed(url, doms=None):
    p = urllib.parse.urlparse(url)
    return p.scheme == "https" and tier_of(p.hostname, doms) is not None


def contact():
    c = os.environ.get("OPENROOT_CONTACT", "")
    if not c:
        try:
            for l in open(os.path.join(H, ".config", "openroot", "keys.env")):
                l = l.strip()
                while l.startswith("export "):
                    l = l[7:].lstrip()
                if l.startswith("OPENROOT_CONTACT="):
                    c = l.split("=", 1)[1].strip().strip("\"'")
        except OSError:
            pass
    if not c:
        try:
            c = open(os.path.join(H, ".config", "openroot", "contact.txt")).readline().strip()
        except OSError:
            pass
    return c


def ua():
    c = contact()
    return "openroot-optiplex/0.1 (personal research%s)" % ("; contact: " + c if c else "")


class Guard(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise urllib.error.URLError("redirect to a non-allowlisted or non-https URL blocked: " + newurl[:100])
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def con():
    os.makedirs(DIR, exist_ok=True)
    c = sqlite3.connect(POD, timeout=20)
    c.executescript("""create virtual table if not exists cells_fts using fts5(filepath, text);
    create table if not exists raw(url text primary key, fetched_ts real, status int, sha256 text, ctype text, body blob);
    create table if not exists provenance(url text, source text, tier text, title text, fetched_utc text, raw_url text, raw_sha256 text);""")
    return c


def net_get(url, accept="*/*"):
    if not allowed(url):
        raise ValueError("blocked: not https or not on the allowlist: " + url[:100])
    host = urllib.parse.urlparse(url).hostname
    u = jload(USAGE, {})
    day = utc()[:10]
    if u.get(day, 0) >= CAP:
        raise RuntimeError("daily request cap reached (%d)" % CAP)
    last = jload(HIT, {})
    wait = last.get(host, 0) + GAP.get(host, GAP["default"]) - time.time()
    if wait > 0:
        time.sleep(wait)
    last[host] = time.time()
    jsave(HIT, last)
    jsave(USAGE, {day: u.get(day, 0) + 1})
    req = urllib.request.Request(url, headers={"User-Agent": ua(), "Accept": accept})
    op = urllib.request.build_opener(Guard)
    with op.open(req, timeout=25) as r:
        body = r.read(MAXB + 1)
        if len(body) > MAXB:
            raise ValueError("response larger than %d bytes" % MAXB)
        return r.status, body, r.headers.get("Content-Type", ""), r.geturl()


def get(url, refresh=False, accept="*/*"):
    c = con()
    row = c.execute("select fetched_ts, status, sha256, ctype, body from raw where url=?", (url,)).fetchone()
    if row and not refresh and time.time() - row[0] < TTL:
        return {"status": row[1], "body": row[4], "ctype": row[3], "sha": row[2], "cached": True}
    st, body, ct, final = net_get(url, accept)
    c.execute("insert or replace into raw values(?,?,?,?,?,?)", (url, time.time(), st, sha(body), ct, body))
    c.commit()
    return {"status": st, "body": body, "ctype": ct, "sha": sha(body), "cached": False}


def jget(url, refresh=False):
    r = get(url, refresh, "application/json")
    return json.loads(r["body"].decode("utf-8", "replace")), r


def clean(s, n=420):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    return re.sub(r"\s+", " ", s).strip()[:n]


def kws(q):
    return [w for w in dict.fromkeys(re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]+", q)) if w.lower() not in STOP and len(w) > 1]


def R(source, url, title, snippet, raw, extra=""):
    return {"source": source, "tier": tier_of(urllib.parse.urlparse(url).hostname) or "?", "url": url, "title": clean(title, 200), "snippet": clean(snippet), "raw_sha": raw["sha"], "cached": raw["cached"], "extra": extra}


def a_wikipedia(q, n, refresh):
    d, raw = jget("https://en.wikipedia.org/w/rest.php/v1/search/page?" + urllib.parse.urlencode({"q": q, "limit": n}), refresh)
    out = []
    for i, p in enumerate(d.get("pages", [])[:n]):
        snip = p.get("excerpt") or p.get("description") or ""
        url = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(p.get("key", ""))
        if i == 0:
            try:
                s, r2 = jget("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(p.get("key", ""), safe=""), refresh)
                snip = s.get("extract") or snip
                raw = r2
            except Exception:
                pass
        out.append(R("wikipedia", url, p.get("title", ""), snip, raw))
    return out


def a_wikidata(q, n, refresh):
    d, raw = jget("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({"action": "wbsearchentities", "search": q, "language": "en", "limit": n, "format": "json"}), refresh)
    return [R("wikidata", "https://www.wikidata.org/wiki/" + e["id"], e.get("label", e["id"]), "%s (%s)" % (e.get("description", ""), e["id"]), raw) for e in d.get("search", [])[:n]]


def parse_arxiv(xml_bytes, n):
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(xml_bytes).findall("a:entry", ns)[:n]:
        out.append((e.findtext("a:id", "", ns).strip(), e.findtext("a:title", "", ns), e.findtext("a:summary", "", ns), e.findtext("a:published", "", ns)[:10]))
    return out


def a_arxiv(q, n, refresh):
    terms = kws(q)[:6]
    if not terms:
        return []
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"search_query": " AND ".join("all:" + t for t in terms), "max_results": n, "sortBy": "relevance"})
    raw = get(url, refresh, "application/atom+xml")
    return [R("arxiv", i.replace("http://", "https://"), t, s, raw, "published " + p) for i, t, s, p in parse_arxiv(raw["body"], n)]


def a_pubmed(q, n, refresh):
    tool = {"tool": "openroot", "email": contact()} if contact() else {"tool": "openroot"}
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    d, raw = jget(base + "esearch.fcgi?" + urllib.parse.urlencode(dict(db="pubmed", retmode="json", retmax=n, term=q, **tool)), refresh)
    ids = d.get("esearchresult", {}).get("idlist", [])[:n]
    if not ids:
        return []
    s, raw2 = jget(base + "esummary.fcgi?" + urllib.parse.urlencode(dict(db="pubmed", retmode="json", id=",".join(ids), **tool)), refresh)
    abstract = ""
    try:
        x = get(base + "efetch.fcgi?" + urllib.parse.urlencode(dict(db="pubmed", id=ids[0], rettype="abstract", retmode="xml", **tool)), refresh)
        abstract = " ".join("".join(a.itertext()) for a in ET.fromstring(x["body"]).iter("AbstractText"))
    except Exception:
        pass
    out = []
    for i, u in enumerate(ids):
        m = s.get("result", {}).get(u, {})
        snip = abstract if (i == 0 and abstract) else "%s (%s)" % (m.get("source", ""), m.get("pubdate", ""))
        out.append(R("pubmed", "https://pubmed.ncbi.nlm.nih.gov/%s/" % u, m.get("title", ""), snip, raw2, "PMID " + u))
    return out


def a_crossref(q, n, refresh):
    doi = re.search(r"\b(10\.\d{4,9}/[^\s\"<>]+)", q)
    mail = {"mailto": contact()} if contact() else {}
    if doi:
        d, raw = jget("https://api.crossref.org/works/" + urllib.parse.quote(doi.group(1), safe="/") + ("?" + urllib.parse.urlencode(mail) if mail else ""), refresh)
        items = [d.get("message", {})]
    else:
        d, raw = jget("https://api.crossref.org/works?" + urllib.parse.urlencode(dict(query=q, rows=n, **mail)), refresh)
        items = d.get("message", {}).get("items", [])[:n]
    out = []
    for m in items:
        yr = (m.get("issued", {}).get("date-parts") or [[""]])[0][0]
        out.append(R("crossref", "https://doi.org/" + m.get("DOI", ""), (m.get("title") or [""])[0], "%s (%s) %s" % ((m.get("container-title") or [""])[0], yr, m.get("abstract", "")), raw, "DOI " + m.get("DOI", "")))
    return out


def a_nvd(q, n, refresh):
    m = re.search(r"CVE-\d{4}-\d{4,7}", q, re.I)
    if not m:
        return []
    cve = m.group(0).upper()
    d, raw = jget("https://services.nvd.nist.gov/rest/json/cves/2.0?" + urllib.parse.urlencode({"cveId": cve}), refresh)
    out = []
    for v in d.get("vulnerabilities", [])[:1]:
        c = v.get("cve", {})
        desc = next((x["value"] for x in c.get("descriptions", []) if x.get("lang") == "en"), "")
        score = ""
        for k in ("cvssMetricV31", "cvssMetricV40", "cvssMetricV30", "cvssMetricV2"):
            if c.get("metrics", {}).get(k):
                score = " | CVSS %s %s" % (k[-3:], c["metrics"][k][0].get("cvssData", {}).get("baseScore", ""))
                break
        out.append(R("nvd", "https://nvd.nist.gov/vuln/detail/" + cve, cve, desc, raw, "published %s%s" % (c.get("published", "")[:10], score)))
    return out


def a_fedreg(q, n, refresh):
    d, raw = jget("https://www.federalregister.gov/api/v1/documents.json?" + urllib.parse.urlencode({"conditions[term]": q, "per_page": n, "order": "relevance"}), refresh)
    return [R("fedreg", r.get("html_url", ""), r.get("title", ""), r.get("abstract") or "", raw, "%s %s" % (r.get("type", ""), r.get("publication_date", ""))) for r in d.get("results", [])[:n]]


def best_paras(text, q, k=3):
    ks = {w.lower() for w in kws(q)}
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text) if len(p.strip()) > 60]
    sc = sorted(((sum(1 for w in ks if w in p.lower()), -i, p) for i, p in enumerate(paras)), reverse=True)
    return [p for s, _, p in sc[:k] if s > 0]


def a_rfc(q, n, refresh):
    m = re.search(r"\bRFC\s?-?(\d{3,5})\b", q, re.I)
    if not m:
        return []
    url = "https://www.rfc-editor.org/rfc/rfc%s.txt" % int(m.group(1))
    r = get(url, refresh, "text/plain")
    text = r["body"].decode("utf-8", "replace")
    title = " ".join(l.strip() for l in text.splitlines()[:30] if l.strip())[:160]
    paras = best_paras(text, re.sub(r"RFC\s?-?\d+", "", q, flags=re.I)) or [text[:400]]
    return [R("rfc", url, "RFC %s" % int(m.group(1)), " … ".join(p[:300] for p in paras[:n]), r, title)]


GH = "https://api.github.com/"


def a_github(q, n, refresh):
    m = re.search(r"\b([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,100})\b", re.sub(r"https?://github\.com/", "", q))
    out = []
    if m:
        repo = "%s/%s" % (m.group(1), m.group(2).rstrip("."))
        d, raw = jget(GH + "repos/" + repo, refresh)
        lic = (d.get("license") or {}).get("spdx_id", "")
        snip = "%s | stars %s | license %s | last push %s | default branch %s" % (d.get("description") or "", d.get("stargazers_count"), lic, (d.get("pushed_at") or "")[:10], d.get("default_branch"))
        out.append(R("github", d.get("html_url", "https://github.com/" + repo), d.get("full_name", repo), snip, raw, "owner type %s" % (d.get("owner") or {}).get("type")))
        try:
            rel, raw2 = jget(GH + "repos/%s/releases/latest" % repo, refresh)
            out.append(R("github", rel.get("html_url", ""), "latest release %s" % rel.get("tag_name", ""), "%s published %s" % (rel.get("name") or "", (rel.get("published_at") or "")[:10]), raw2))
        except Exception:
            pass
        if re.search(r"\b(readme|install|usage|what is|how to|build)\b", q, re.I):
            try:
                x = get(GH + "repos/%s/readme" % repo, refresh, "application/vnd.github.raw+json")
                text = x["body"].decode("utf-8", "replace")
                paras = best_paras(text, q) or [text[:500]]
                out.append(R("github", "https://github.com/%s#readme" % repo, repo + " README", " ... ".join(p[:300] for p in paras[:n]), x))
            except Exception:
                pass
        return out
    terms = " ".join(w for w in kws(q) if w.lower() not in ("github", "repo", "repository"))[:120]
    if not terms:
        return []
    d, raw = jget(GH + "search/repositories?" + urllib.parse.urlencode({"q": terms, "sort": "stars", "order": "desc", "per_page": n}), refresh)
    for it in d.get("items", [])[:n]:
        out.append(R("github", it.get("html_url", ""), it.get("full_name", ""), "%s | stars %s | license %s | last push %s" % (it.get("description") or "", it.get("stargazers_count"), (it.get("license") or {}).get("spdx_id", ""), (it.get("pushed_at") or "")[:10]), raw))
    return out


def a_man(q, n, refresh):
    sec, name = None, None
    m = re.search(r"\bman\s+(?:([1-8])\s+)?([a-z][a-z0-9_.+-]{0,40})\b", q)
    if m:
        sec, name = m.group(1), m.group(2)
    else:
        m = re.search(r"\b([a-z][a-z0-9_.+-]{0,40})\(([1-8])\)", q)
        if m:
            name, sec = m.group(1), m.group(2)
    if not name:
        return []
    tries = [("https://man7.org/linux/man-pages/man%s/%s.%s.html", s) for s in ([sec] if sec else ["1", "8", "5", "7", "2", "3"])]
    tries += [("https://manpages.ubuntu.com/manpages/noble/en/man%s/%s.%s.html", s) for s in ([sec] if sec else ["1", "8"])]
    for base, s in tries:
        url = base % (s, name, s)
        try:
            r = get(url, refresh, "text/html")
        except Exception:
            continue
        text = html_text(r["body"])
        nm = re.search(r"\bNAME(?!\s*\|)(?:\s+top\b)?\s+(.{0,240}?)\s+(?:SYNOPSIS|DESCRIPTION)", text, re.S)
        if not nm:
            nm = re.search(r"\bDESCRIPTION(?!\s*\|)(?:\s+top\b)?\s+(.{0,300})", text, re.S)
        rest = re.sub(r"\bman\s+(?:[1-8]\s+)?" + re.escape(name), "", q)
        paras = best_paras(text, rest) if kws(rest) else []
        snip = (nm.group(1) if nm else text[:200]) + (" ... " + " ... ".join(p[:300] for p in paras[:n]) if paras else "")
        return [R("man", url, "%s(%s)" % (name, s), snip, r)]
    return []


ADAPTERS = {"github": a_github, "man": a_man, "wikipedia": a_wikipedia, "wikidata": a_wikidata, "arxiv": a_arxiv, "pubmed": a_pubmed, "crossref": a_crossref, "nvd": a_nvd, "fedreg": a_fedreg, "rfc": a_rfc}
MED = re.compile(r"\b(disease|drug|clinical|patient|patients|treatment|syndrome|cancer|diabetes|therapy|symptom|vaccine|trial|pubmed|medical|dose)\w*", re.I)


def route(q):
    out = []
    if re.search(r"CVE-\d{4}-\d{4,7}", q, re.I):
        out.append("nvd")
    if re.search(r"\bRFC\s?-?\d{3,5}\b", q, re.I):
        out.append("rfc")
    if re.search(r"\b10\.\d{4,9}/", q) or re.search(r"\b(doi|journal|citation)\b", q, re.I):
        out.append("crossref")
    if MED.search(q):
        out.append("pubmed")
    if re.search(r"\b(arxiv|preprint|paper|algorithm|theorem)\b", q, re.I):
        out += ["arxiv", "crossref"]
    if re.search(r"\b(regulation|federal register|rulemaking|CFR|agency rule)\b", q, re.I):
        out.append("fedreg")
    if re.search(r"\bgithub\b|github\.com/", q, re.I):
        out.append("github")
    if re.search(r"\bman\s+(?:[1-8]\s+)?[a-z][a-z0-9_.+-]*\b|\b[a-z][a-z0-9_.+-]*\([1-8]\)", q):
        out.append("man")
    return list(dict.fromkeys(out)) or ["wikipedia", "wikidata"]


def chunks(text, size=1400):
    out, cur = [], ""
    for p in re.split(r"\n\s*\n|(?<=[.!?])\s+", text):
        if len(cur) + len(p) > size and cur:
            out.append(cur.strip())
            cur = ""
        cur += p + " "
    if cur.strip():
        out.append(cur.strip())
    return out


def store(results):
    c = con()
    now = utc()
    for r in results:
        body = "%s. %s | source %s | tier %s | fetched %s | %s" % (r["title"], r["snippet"], r["source"], r["tier"], now, r["extra"])
        for i, ch in enumerate(chunks(body)):
            c.execute("insert into cells_fts(filepath, text) values(?, ?)", ("%s#%d" % (r["url"], i), ch))
        c.execute("insert into provenance values(?,?,?,?,?,?,?)", (r["url"], r["source"], r["tier"], r["title"], now, r["url"], r["raw_sha"]))
    c.commit()


def lookup(q, sources, n, refresh):
    res, errs = [], []
    for s in sources:
        try:
            res += ADAPTERS[s](q, n, refresh)
        except Exception as e:
            errs.append("%s: %s" % (s, str(e)[:140]))
    store(res)
    return res, errs


class TextOut(HTMLParser):
    def __init__(self):
        super().__init__()
        self.t, self.skip = [], 0

    def handle_starttag(self, tag, a):
        if tag in ("script", "style", "noscript", "nav", "footer", "svg"):
            self.skip += 1
        if tag in ("p", "br", "div", "li", "h1", "h2", "h3", "tr"):
            self.t.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "nav", "footer", "svg") and self.skip:
            self.skip -= 1

    def handle_data(self, d):
        if not self.skip:
            self.t.append(d)


def html_text(b):
    p = TextOut()
    p.feed(b.decode("utf-8", "replace"))
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", "".join(p.t))).strip()


def cmd_lookup(a):
    srcs = route(a.q) if a.sources == "auto" else [s for s in a.sources.split(",") if s in ADAPTERS]
    res, errs = lookup(a.q, srcs, a.max, a.refresh)
    if a.json:
        print(json.dumps({"question": a.q, "sources": srcs, "results": res, "errors": errs}, indent=1))
        return
    print("sources tried: %s | results: %d | contact set: %s" % (",".join(srcs), len(res), bool(contact())))
    for r in res:
        print("[T%s] %-9s %s%s\n      %s\n      %s | raw sha %s%s" % (r["tier"], r["source"], r["title"][:110], (" | " + r["extra"]) if r["extra"] else "", r["snippet"][:300], r["url"], r["raw_sha"][:10], " (cached)" if r["cached"] else ""))
    for e in errs:
        print("ERROR", e)
    if not res:
        print("INSUFFICIENT (no authority source returned anything)")


def cmd_fetch(a):
    r = get(a.url, a.refresh)
    ct = r["ctype"].lower()
    text = html_text(r["body"]) if "html" in ct else r["body"].decode("utf-8", "replace")
    c = con()
    for i, ch in enumerate(chunks(text)[:200]):
        c.execute("insert into cells_fts(filepath, text) values(?, ?)", ("%s#%d" % (a.url, i), ch))
    c.execute("insert into provenance values(?,?,?,?,?,?,?)", (a.url, "fetch", tier_of(urllib.parse.urlparse(a.url).hostname), a.url, utc(), a.url, r["sha"]))
    c.commit()
    print("fetched %s | tier %s | %d bytes | sha256 %s%s | content-type %s" % (a.url, tier_of(urllib.parse.urlparse(a.url).hostname), len(r["body"]), r["sha"][:16], " (cached)" if r["cached"] else "", r["ctype"]))
    print(text[:900])


def cmd_smoke(a):
    tests = [("wikipedia", "SHA-2 hash function"), ("wikidata", "SHA-256"), ("arxiv", "sha-256 collision resistance"), ("pubmed", "hypertension treatment"), ("crossref", "sha-256 hash"),
             ("nvd", "CVE-2021-44228"), ("fedreg", "cybersecurity"), ("rfc", "RFC 9110 HTTP semantics idempotent"), ("github", "github torvalds/linux"), ("man", "man journalctl")]
    print("contact set:", bool(contact()), "| daily cap", CAP)
    for s, q in tests:
        t = time.time()
        try:
            r = ADAPTERS[s](q, 2, True)
            print("  %-10s %s  %d results  %.1fs  %s" % (s, "OK  " if r else "EMPTY", len(r), time.time() - t, (r[0]["title"][:70] if r else "")))
            store(r)
        except Exception as e:
            print("  %-10s FAIL  %.1fs  %s" % (s, time.time() - t, str(e)[:120]))


def cmd_domains(a):
    d = domains()
    for t in ("1", "2", "3"):
        print("tier %s: %s" % (t, ", ".join(d.get(t, []))))
    print("edit:", DOMS)


def cmd_usage(a):
    print("requests today:", jload(USAGE, {}).get(utc()[:10], 0), "of cap", CAP)
    c = con()
    print("cached raw responses:", c.execute("select count(*) from raw").fetchone()[0], "| provenance rows:", c.execute("select count(*) from provenance").fetchone()[0], "| cells:", c.execute("select count(*) from cells_fts").fetchone()[0])


def selftest():
    global DIR, POD, DOMS, USAGE, HIT
    DIR = tempfile.mkdtemp()
    POD, DOMS, USAGE, HIT = (os.path.join(DIR, n) for n in ("p.sqlite3", "d.json", "u.json", "h.json"))
    ok = []
    ok.append(("tier gov", tier_of("eutils.ncbi.nlm.nih.gov") == "1"))
    ok.append(("tier edu", tier_of("cs.mit.edu") == "2"))
    ok.append(("tier wiki", tier_of("en.wikipedia.org") == "3"))
    ok.append(("tier unknown", tier_of("example.com") is None and tier_of("evilnih.gov") is None))
    ok.append(("https only", allowed("https://www.nist.gov/x") and not allowed("http://www.nist.gov/x") and not allowed("file:///etc/passwd")))
    ok.append(("route cve", route("details of CVE-2021-44228") == ["nvd"]))
    ok.append(("route rfc", route("what does RFC 9110 say about idempotent") == ["rfc"]))
    ok.append(("route default", route("who invented the stirling engine") == ["wikipedia", "wikidata"]))
    ok.append(("route med", "pubmed" in route("clinical trial for diabetes treatment")))
    ok.append(("route github", route("github torvalds/linux latest release") == ["github"]))
    ok.append(("route man", route("man journalctl") == ["man"] and route("what does crontab(5) say") == ["man"]))
    atom = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/1234.5678v1</id><title>A  Title</title><summary>Sum text</summary><published>2026-01-02T00:00:00Z</published></entry></feed>'
    ok.append(("arxiv parse", parse_arxiv(atom, 3) == [("http://arxiv.org/abs/1234.5678v1", "A  Title", "Sum text", "2026-01-02")]))
    ok.append(("clean html", clean("<b>x</b> &amp; y   z") == "x & y z"))
    ok.append(("html text", "Hello" in html_text(b"<html><script>bad()</script><p>Hello</p></html>") and "bad()" not in html_text(b"<script>bad()</script><p>Hello</p>")))
    paras = best_paras("intro text here that is long enough to count as a paragraph for the test of selection.\n\nAn idempotent method means repeated requests have the same intended effect on the server state.", "idempotent method")
    ok.append(("best paragraph", paras and "idempotent" in paras[0]))
    r = {"source": "x", "tier": "1", "url": "https://www.nist.gov/a", "title": "T", "snippet": "hash functions are one-way", "raw_sha": "ab" * 32, "cached": False, "extra": ""}
    store([r])
    c = con()
    ok.append(("store+fts", c.execute("select count(*) from cells_fts where cells_fts match 'one'").fetchone()[0] == 1))
    blocked = False
    try:
        Guard().redirect_request(urllib.request.Request("https://www.nist.gov/"), None, 302, "Found", {}, "https://evil.example.com/x")
    except urllib.error.URLError:
        blocked = True
    ok.append(("redirect guard", blocked))
    ok.append(("redirect ok", Guard().redirect_request(urllib.request.Request("https://www.nist.gov/"), None, 302, "Found", {}, "https://www.nist.gov/y") is not None))
    bad = 0
    for name, good in ok:
        print("%-16s %s" % (name, "ok" if good else "WRONG"))
        bad += 0 if good else 1
    print("SELFTEST", "PASS" if not bad else "FAIL (%d)" % bad)
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    l = sp.add_parser("lookup"); l.add_argument("q"); l.add_argument("--sources", default="auto"); l.add_argument("--max", type=int, default=3); l.add_argument("--refresh", action="store_true"); l.add_argument("--json", action="store_true")
    f = sp.add_parser("fetch"); f.add_argument("url"); f.add_argument("--refresh", action="store_true")
    for n in ("smoke", "domains", "usage", "selftest"):
        sp.add_parser(n)
    a = ap.parse_args()
    if a.cmd == "selftest":
        sys.exit(selftest())
    {"lookup": cmd_lookup, "fetch": cmd_fetch, "smoke": cmd_smoke, "domains": cmd_domains, "usage": cmd_usage}[a.cmd](a)


if __name__ == "__main__":
    main()
