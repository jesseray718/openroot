#!/usr/bin/env python3
"""ads_pathway_v1.py - pathway-cached, gated autodossier cycle (vN+1: supersedes nothing, overwrites nothing)."""
import os, sys, json, time, hashlib, subprocess, urllib.request, urllib.error, difflib
from pathlib import Path

ROOT = Path(os.environ.get("OPENROOT", str(Path.home() / "openroot")))
URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
GEN = os.environ.get("ADS_GEN", "qwen2.5:3b")
VFY = os.environ.get("ADS_VFY", "granite4:1b")
TOPIC = os.environ.get("ADS_TOPIC", "")
OPTS = {"temperature": 0.4, "num_predict": 1536, "num_ctx": 8192}
LEDGER = ROOT / "ledger" / "ads_pathways.jsonl"

SYS_GEN = "You are the OpenRoot dossier engine. Output concise, factual status dossiers. Metric: eta = useful_joules/human_joules. Never invent facts; only reflect the context given."
USER_GEN = "Write a status dossier for OpenRoot based on this context. Sections: STATE, WHAT MOVED, RISKS/OPEN THREADS, ETA ASSESSMENT.\nContext:\n{ctx}"
SYS_VFY = "You are a strict verifier of engineering dossiers. Find fabrications, unsupported claims, and missing risks. Be terse and concrete."
USER_VFY = "Critique this dossier against the context. List concrete defects only.\nCONTEXT:\n{ctx}\nDRAFT:\n{draft}"
SYS_REV = "You are the OpenRoot dossier engine. Apply the verifier's critique honestly. Where the critique flags something unsupported, remove or qualify it."
USER_REV = "Original draft:\n{draft}\n\nCritique:\n{crit}\n\nContext:\n{ctx}\n\nWrite the corrected final dossier."
BAD = ("please provide the question", "i'm ready to assist", "i am ready to assist", "how can i assist", "what would you like")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


TEMPLATE_HASH = sha("|".join([SYS_GEN, USER_GEN, SYS_VFY, USER_VFY, SYS_REV, USER_REV]))[:16]


def http(path, body=None, timeout=900):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(URL + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit("HTTP %s from %s: %s" % (e.code, path, e.read()[:300].decode("utf-8", "replace")))


def chat(model, system, prompt):
    t0 = time.time()
    r = http("/api/chat", {"model": model, "stream": False, "think": False, "keep_alive": "30m",
                           "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                           "options": OPTS})
    meta = {"model": model, "sec": round(time.time() - t0, 1), "eval_count": r.get("eval_count"),
            "prompt_eval_count": r.get("prompt_eval_count"), "done_reason": r.get("done_reason")}
    return r["message"]["content"].strip(), meta


def digest(tags, name):
    for m in tags.get("models", []):
        if name in (m.get("name"), m.get("model")):
            return (m.get("digest") or "")[:12]
    sys.exit("model not installed: " + name)


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=str(ROOT)).stdout


def gather():
    if TOPIC:
        bp = ROOT / "corpus" / "briefings" / (TOPIC + ".md")
        if not bp.exists():
            sys.exit("no briefing: %s" % bp)
        return bp.read_text()[:12000]
    parts = ["RECENT COMMITS:\n" + sh("git log --oneline -5")]
    wl = ROOT / "WORK_LOG.md"
    if wl.exists():
        parts.append("WORK LOG TAIL:\n" + "\n".join(wl.read_text().splitlines()[-10:]))
    mf = ROOT / "corpus" / "manifest.jsonl"
    if mf.exists():
        parts.append("CORPUS: %d sealed files" % len(mf.read_text().strip().splitlines()))
    return "\n\n".join(parts)[:12000]


def rows():
    out = []
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def append(row):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    prev = (rows() or [{}])[-1].get("self_hash", "")
    row = dict(row, prev_hash=prev, ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    row["self_hash"] = sha(json.dumps(row, sort_keys=True, separators=(",", ":")))
    with open(LEDGER, "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def gate(text, done_reason="stop"):
    why, low = [], text.lower()
    if done_reason != "stop":
        why.append("truncated:done_reason=%s" % done_reason)
    if text.rstrip()[-1:] in tuple(",;:(-/"):
        why.append("ends_open")
    heads, fence = [], False
    for l in text.splitlines():
        if l.strip().startswith("```"):
            fence = not fence
        elif not fence and l.startswith("#") and l.lstrip("#").startswith(" "):
            h = " ".join("".join(c if c.isalnum() else " " for c in l.lower()).split())
            if h and any(difflib.SequenceMatcher(None, h, o).ratio() >= 0.85 for o in heads):
                why.append("duplicate_heading:" + h[:40])
            heads.append(h)
    if len(text) < 400:
        why.append("too_short:%d" % len(text))
    why += ["refusal_phrase:" + b for b in BAD if b in low]
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(lines) >= 6 and max(lines.count(l) for l in set(lines)) > 3:
        why.append("repeated_line")
    if len(lines) >= 8 and len(set(lines)) / len(lines) < 0.6:
        why.append("low_unique_ratio")
    if not TOPIC and sum(1 for h in ("state", "what moved", "risk", "eta") if h in low) < 3:
        why.append("missing_sections")
    return why


def main():
    if GEN == VFY:
        sys.exit("gate: generator and verifier must differ")
    ctx = gather()
    tags = http("/api/tags")
    resolver = {"v": "pathway_v2", "gen": GEN + "@" + digest(tags, GEN), "vfy": VFY + "@" + digest(tags, VFY),
                "opts": OPTS, "think": False, "template": TEMPLATE_HASH}
    key = {"topic": TOPIC, "context_sha256": sha(ctx), "resolver": resolver}
    pathway = sha(json.dumps(key, sort_keys=True, separators=(",", ":")))
    for r in reversed(rows()):
        if r.get("kind") == "pathway" and r.get("pathway") == pathway:
            p = Path(r["dossier"])
            if p.exists() and sha_file(p) == r["dossier_sha256"]:
                print("RESULT hit=1 pathway=%s dossier=%s" % (pathway[:16], p))
                return 0
            print("HELD: cached dossier failed re-verification (%s); recomputing, old row kept" % p, file=sys.stderr)
            break
    draft, m1 = chat(GEN, SYS_GEN, USER_GEN.format(ctx=ctx))
    crit, m2 = chat(VFY, SYS_VFY, USER_VFY.format(ctx=ctx, draft=draft))
    final, m3 = chat(GEN, SYS_REV, USER_REV.format(ctx=ctx, draft=draft, crit=crit))
    why = gate(final, m3.get("done_reason"))
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    if why:
        rej = ROOT / "workareas" / ("ads-rejected-" + ts + ".md")
        rej.parent.mkdir(parents=True, exist_ok=True)
        rej.write_text(final)
        append({"kind": "rejected", "pathway": pathway, "reasons": why, "output": str(rej)})
        print("RESULT hit=0 REJECTED reasons=%s output=%s" % (",".join(why), rej))
        return 3
    out = ROOT / "corpus" / "dossiers" / ("dossier-pathway-" + ts + ".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        sys.exit("REFUSING: %s exists (never overwrite)" % out)
    head = "# Autodossier %s\npathway: %s\ncontext_sha256: %s\ngenerator: %s\nverifier: %s\ntemplate: %s\nbasis: llm_output_unverified; timings measured\n\n" % (
        ts, pathway, key["context_sha256"], resolver["gen"], resolver["vfy"], TEMPLATE_HASH)
    out.write_text(head + final + "\n")
    os.chmod(out, 0o444)
    append({"kind": "pathway", "pathway": pathway, "context_sha256": key["context_sha256"], "resolver": resolver,
            "dossier": str(out), "dossier_sha256": sha_file(out), "calls": [m1, m2, m3]})
    print("RESULT hit=0 pathway=%s dossier=%s" % (pathway[:16], out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
