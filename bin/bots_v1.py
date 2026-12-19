#!/usr/bin/env python3
"""bots_v1.py - deterministic bots for the crew dispatcher (implements the BOT CHAIN calls the dispatcher makes).
  verify                         stdin = the dispatcher's grading prompt; prints 'SCORE: n | reasons' (replaces the verifier model)
  key --accept TEXT              stdin = the task text; prints the cache key (hash of normalized question + acceptance)
  cache-get KEY                  prints the stored answer for KEY (nothing on a miss)
  cache-put KEY --accept TEXT    stdin = an answer; stores it only if it grades as a clean 9
  cache-stats                    rows in the cache
  grade --accept TEXT --answer-file F | grade-prompt (same as verify) | selftest
Cache file: ~/openroot/state/crew/bot_cache.sqlite (override with BOT_CACHE_DB). Pods are never touched.
Score: 9 clean; -2 per soft overclaim word (max -4); -2 under 120 chars (the writeback gate skips those); any hard failure caps at 3; pass = 6 or more.
Hard failures: contract words (guarantee*, eliminat*, foolproof, completely, entirely), INSUFFICIENT, boilerplate, wrong sentence count, a missing acceptance clause."""
import argparse, datetime, hashlib, os, re, sqlite3, sys, tempfile

DB = os.environ.get("BOT_CACHE_DB", os.path.expanduser("~/openroot/state/crew/bot_cache.sqlite"))
# same patterns as writeback_hook_v1.sh, so an answer that passes here is not quarantined there
BOILER = [r"i'?m ready to assist", r"as an ai", r"how can i help", r"sure[,!]"]
# the words synthesis_contract.txt forbids
CONTRACT = [r"guarantee\w*", r"eliminat\w*", r"foolproof\w*", r"\bcompletely\b", r"\bentirely\b"]
SOFT = [r"\balways\b", r"\bnever\b", r"\b100\s?%", r"\bimpossible\b", r"\bperfect\w*", r"\btotally\b", r"\bany risk\b"]
STRUCT = re.compile(r"\b(coherent|single[- ]sentence|one[- ]sentence|answer|mentioning|mentions|mention|contains|includes|states)\b")
FILLER = re.compile(r"\b(and|the|a|an|of|that|which|with)\b")


def stem(w):
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiouls":
        w = w[:-1]
    return w


def toks(t):
    return [stem(x) for x in re.findall(r"[a-z0-9%]+", t.lower())]


def parse_accept(acc):
    a = acc.lower().strip()
    single = bool(re.search(r"single[- ]sentence|one[- ]sentence", a))
    a = STRUCT.sub(" ", a)
    clauses = []
    for part in re.split(r"[;\n]", a):
        alts = []
        for piece in re.split(r",|/|\bor\b", part):
            p = " ".join(FILLER.sub(" ", piece).split())
            if p:
                alts.append(p)
        if alts:
            clauses.append(alts)
    return single, clauses


def phrase_hit(phrase, words):
    pt = toks(phrase)
    if not pt:
        return False
    pos = {}
    for i, w in enumerate(words):
        pos.setdefault(w, []).append(i)
    if any(t not in pos for t in pt):
        return False
    if len(pt) == 1:
        return True
    return any(all(any(abs(p - s) <= 6 for p in pos[t]) for t in pt[1:]) for s in pos[pt[0]])


def n_sentences(t):
    t = re.sub(r"\[S\d+\]", "", t)
    t = re.sub(r"\b(e\.g|i\.e|etc|vs)\.", r"\1", t)
    t = re.sub(r"(\d)\.(\d)", r"\1\2", t)
    return len([p for p in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", t.strip()) if p.strip()])


def found(patterns, text):
    low = text.lower()
    return [m.group(0) for p in patterns for m in [re.search(p, low)] if m]


def grade(accept, answer):
    ans = " ".join(answer.split())
    words = toks(ans)
    single, clauses = parse_accept(accept)
    hard, notes = [], []
    low = ans.lower()
    if re.fullmatch(r"insufficient\.?", low.strip()):
        hard.append("model abstained (INSUFFICIENT)")
    elif len(words) < 8:
        hard.append("fewer than 8 words")
    for p in BOILER:
        if re.search(p, low):
            hard.append("boilerplate")
            break
    contract = found(CONTRACT, ans)
    if contract:
        hard.append("contract words: " + ", ".join(contract))
    if single:
        n = n_sentences(ans)
        if n != 1:
            hard.append("not a single sentence (%d found)" % n)
    for alts in clauses:
        hits = [a for a in alts if phrase_hit(a, words)]
        if hits:
            notes.append("hit '%s'" % hits[0])
        else:
            hard.append("none of [%s]" % " | ".join(alts))
    soft = found(SOFT, ans)
    score = 9 - 2 * min(len(soft), 2)
    if len(ans) < 120:
        score -= 2
        notes.append("under 120 chars: the writeback gate will skip it")
    if soft:
        notes.append("soft overclaim words: " + ", ".join(soft))
    if not clauses:
        notes.append("no checkable acceptance clauses")
        score = min(score, 6)
    if hard:
        score = min(score, 3)
    detail = "FAIL: " + "; ".join(hard) if hard else "rules passed"
    return score, detail + (" | " + "; ".join(notes) if notes else "") + " | basis=bot_rules_v1"


def grade_prompt(prompt):
    m = re.search(r"ACCEPTANCE:\s*(.*?)\nWORK PRODUCT[^\n]*\n(.*?)\n\s*Grade strictly", prompt, re.S)
    if not m:
        return 0, "FAIL: could not parse the grading prompt | basis=bot_rules_v1"
    return grade(m.group(1), m.group(2))


def norm(q):
    return " ".join((q or "").lower().split())


def make_key(question, accept):
    return hashlib.sha256((norm(question) + "\n" + norm(accept)).encode()).hexdigest()[:24]


def db():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    con = sqlite3.connect(DB, timeout=10)
    con.execute("create table if not exists cache(key text primary key, answer text, accept text, score int, created text)")
    return con


def cache_get(key):
    if not key or not os.path.exists(DB):
        return ""
    try:
        row = db().execute("select answer from cache where key = ?", (key,)).fetchone()
    except sqlite3.Error:
        return ""
    return (row[0] or "").strip() if row else ""


def cache_put(key, accept, answer):
    if not key:
        return "not cached: empty key"
    s, d = grade(accept, answer)
    if s < 9:
        return "not cached: score %d (%s)" % (s, d[:80])
    con = db()
    con.execute("insert or replace into cache values(?,?,?,?,?)", (key, answer.strip(), accept, s, datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")))
    con.commit()
    return "cached %s" % key


def selftest():
    ACC1 = "coherent single-sentence answer mentioning unverified/wrong models or hash pins"
    ACC2 = "answer mentions tampering, unauthorized modification, or hash verification"
    ACC3 = "mentions cells or graded answers; mentions deterministic bot or score"
    A1 = "A hash-pinned model roster prevents the use of unverified or tampered models by cryptographically ensuring that every deployed model matches its exact, pre-attested state, thereby eliminating the risk of hallucinations, backdoors, or performance degradation caused by model drift or substitution."
    A2 = "A hash-pinned model roster prevents the use of unverified or tampered models by cryptographically ensuring that every model's exact state matches its recorded fingerprint, thereby guaranteeing integrity and reproducibility across the system."
    GOOD = "A hash-pinned model roster prevents unverified or substituted models from running, because each model file must match a recorded SHA-256 before it is allowed to load."
    SOFTY = "A hash-pinned model roster prevents unverified or substituted models from running, because each model file must always match a recorded SHA-256 before it loads."
    tests = [
        ("old answer 1 (contract word)", ACC1, A1, lambda s: s <= 3),
        ("old answer 2 (contract word)", ACC2, A2, lambda s: s <= 3),
        ("clean answer", ACC1, GOOD, lambda s: s == 9),
        ("soft overclaim word", ACC1, SOFTY, lambda s: s == 7),
        ("INSUFFICIENT abstain", ACC1, "INSUFFICIENT", lambda s: s <= 3),
        ("boilerplate", ACC1, "Sure, I can help with that, just tell me which hash pins you want me to explain today.", lambda s: s <= 3),
        ("two sentences", ACC1, "A roster pins models. It prevents unverified models from loading and tampering with files in the pipeline today.", lambda s: s <= 3),
        ("off topic", ACC1, "The roster lists the names of every engineer in the team along with their desks and phone numbers for emergencies.", lambda s: s <= 3),
        ("AND clauses", ACC3, "The graded_answers pod stores cells of task answers that the deterministic bot graded with a keyword score, not a model.", lambda s: s >= 6),
        ("AND clause missing", ACC3, "The graded_answers pod stores cells of task answers that were written back after a long and careful review process.", lambda s: s <= 3),
    ]
    bad = 0
    for name, acc, ans, ok in tests:
        s, d = grade(acc, ans)
        good = ok(s)
        bad += 0 if good else 1
        print("%-30s score=%d  %s  %s" % (name, s, "ok" if good else "WRONG", d[:80]))
    global DB
    old, DB = DB, os.path.join(tempfile.mkdtemp(), "c.sqlite")
    k1, k2 = make_key("What  does X do?", ACC1), make_key("what does x do?", ACC1)
    checks = [("key ignores case and spacing", k1 == k2), ("key depends on acceptance", k1 != make_key("what does x do?", ACC2)),
              ("miss before put", cache_get(k1) == ""), ("flagged answer not cached", cache_put(k1, ACC1, A1).startswith("not cached") and cache_get(k1) == ""),
              ("clean answer cached", cache_put(k1, ACC1, GOOD).startswith("cached") and cache_get(k2) == GOOD)]
    DB = old
    for name, ok in checks:
        bad += 0 if ok else 1
        print("%-30s %s" % (name, "ok" if ok else "WRONG"))
    print("SELFTEST", "PASS" if not bad else "FAIL (%d)" % bad)
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("grade"); g.add_argument("--accept", required=True); g.add_argument("--answer-file", required=True)
    sp.add_parser("verify"); sp.add_parser("grade-prompt"); sp.add_parser("cache-stats"); sp.add_parser("selftest")
    k = sp.add_parser("key"); k.add_argument("--accept", default="")
    cg = sp.add_parser("cache-get"); cg.add_argument("key")
    cp = sp.add_parser("cache-put"); cp.add_argument("key"); cp.add_argument("--accept", default="")
    a = ap.parse_args()
    if a.cmd == "grade":
        s, d = grade(a.accept, open(a.answer_file, encoding="utf-8", errors="replace").read())
        print("SCORE: %d | %s" % (s, d)); sys.exit(0 if s >= 6 else 1)
    if a.cmd in ("verify", "grade-prompt"):
        s, d = grade_prompt(sys.stdin.read()); print("SCORE: %d | %s" % (s, d))
    elif a.cmd == "key":
        print(make_key(sys.stdin.read(), a.accept))
    elif a.cmd == "cache-get":
        print(cache_get(a.key))
    elif a.cmd == "cache-put":
        print(cache_put(a.key, a.accept, sys.stdin.read()))
    elif a.cmd == "cache-stats":
        print("cache rows:", db().execute("select count(*) from cache").fetchone()[0] if os.path.exists(DB) else 0)
    else:
        sys.exit(selftest())


if __name__ == "__main__":
    main()
