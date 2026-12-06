#!/usr/bin/env python3
"""synergy_seed_v1.py -- PROPOSE synergy edges from a tidbit_harvest report.

Reads one harvest JSONL report. Opens no database. Subcommands: dry (default) | apply.
apply writes one NEW proposals JSONL; nothing is integrated into any DB or pod.
Rules: (1) identical sha256 among UNCHANGED files -> one shared synergy_id;
       (2) UNCHANGED files sharing a recovered tag -> same_tag edges.
Groups larger than --max-group are listed as skipped, never silently truncated.
"""
import argparse, hashlib, itertools, json, os, sys, time
from collections import defaultdict
from pathlib import Path

BIN_DIR = Path(__file__).resolve().parent
REPO = BIN_DIR.parent
TOOL = "synergy_seed_v1"
DEFAULT_OUT = REPO.parent / "openroot-private" / "reports"


def say(m):
    print("[seed] " + m)


def die(m, code=1):
    print("[seed][FATAL] " + m, file=sys.stderr)
    sys.exit(code)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_report(path):
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not lines:
        die("empty report: " + path.name)
    meta = json.loads(lines[0])
    if meta.get("type") != "meta" or meta.get("tool") != "tidbit_harvest_v1":
        die("first line is not a tidbit_harvest_v1 meta record: " + path.name)
    return meta, [json.loads(l) for l in lines[1:]]


def edge(kind, sid, src, a, b, info, extra=None):
    e = {"type": "edge", "edge_kind": kind, "synergy_id": sid, "synergy_id_source": src,
         "path_a": a, "path_b": b, "tag_a": info[a].get("tag"), "tag_b": info[b].get("tag"),
         "sha256_a": info[a]["sha256"], "sha256_b": info[b]["sha256"], "proposed": True}
    if extra:
        e.update(extra)
    return e


def propose(rows, max_group):
    cells = [r for r in rows if r.get("type") == "cell" and r.get("status") == "UNCHANGED"]
    info = {r["rel"]: r for r in cells}
    edges, skipped = [], []
    by_sha, by_tag = defaultdict(list), defaultdict(list)
    for r in cells:
        by_sha[r["sha256"]].append(r["rel"])
        tag = (r.get("tag") or "").strip()
        if tag:
            by_tag[tag].append(r["rel"])
    for sha, rels in sorted(by_sha.items()):
        rels = sorted(set(rels))
        if len(rels) < 2:
            continue
        if len(rels) > max_group:
            skipped.append({"kind": "identical_sha256", "key": sha[:16], "size": len(rels)})
            continue
        olds = sorted({(info[x].get("synergy_id") or "") for x in rels} - {""})
        if len(olds) == 1:
            sid, src, extra = olds[0], "db", None
        elif not olds:
            sid, src, extra = "syn-" + sha[:16], "derived_NEW", None
        else:
            sid, src, extra = "syn-" + sha[:16], "derived_NEW_conflict", {"conflict_old_ids": olds}
        for a, b in itertools.combinations(rels, 2):
            edges.append(edge("identical_sha256", sid, src, a, b, info, extra))
    for tag, rels in sorted(by_tag.items()):
        rels = sorted(set(rels))
        if len(rels) < 2:
            continue
        if len(rels) > max_group:
            skipped.append({"kind": "same_tag", "key": tag, "size": len(rels)})
            continue
        for a, b in itertools.combinations(rels, 2):
            edges.append(edge("same_tag", "tag:" + tag, "derived_NEW", a, b, info))
    untagged = sum(1 for r in cells if not (r.get("tag") or "").strip())
    tag_sizes = sorted(((len(set(v)), k) for k, v in by_tag.items()), reverse=True)
    return cells, edges, skipped, untagged, tag_sizes


def main():
    os.umask(0o077)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--report", type=Path, default=None)
    common.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    common.add_argument("--max-group", type=int, default=50)
    ap = argparse.ArgumentParser(description=__doc__, parents=[common])
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("dry", parents=[common], help="print proposed edge counts; write nothing (default)")
    sub.add_parser("apply", parents=[common], help="write one new proposals JSONL")
    a = ap.parse_args()
    cmd = a.cmd or "dry"
    rep = a.report
    if rep is None:
        found = sorted(a.out_dir.glob("tidbit_harvest_*.jsonl"))
        if not found:
            die("no tidbit_harvest_*.jsonl report in " + a.out_dir.name + "; run tidbit_harvest_v1.py apply first")
        rep = found[-1]
    if not rep.is_file():
        die("report not found: " + str(rep))
    rep_sha = sha256_file(rep)
    meta, rows = load_report(rep)
    cells, edges, skipped, untagged, tag_sizes = propose(rows, a.max_group)
    n_sha = sum(1 for e in edges if e["edge_kind"] == "identical_sha256")
    n_tag = sum(1 for e in edges if e["edge_kind"] == "same_tag")
    n_conf = sum(1 for e in edges if e["synergy_id_source"] == "derived_NEW_conflict")
    say("report %s sha256 %s" % (rep.name, rep_sha[:16]))
    say("UNCHANGED cells used: %d | untagged: %d" % (len(cells), untagged))
    say("PROPOSED edges: %d total = %d identical_sha256 + %d same_tag" % (len(edges), n_sha, n_tag))
    say("synergy_id conflicts (old ids disagree inside one sha256 group, not resolved): %d edge(s)" % n_conf)
    for s in skipped:
        say("SKIPPED large group (> %d): %s %s size=%d" % (a.max_group, s["kind"], s["key"], s["size"]))
    for size, tag in tag_sizes[:5]:
        say("tag group: %s size=%d" % (tag, size))
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    target = a.out_dir / ("synergy_edges_proposed_%s.jsonl" % ts)
    if cmd == "dry":
        say("DRY RUN: nothing written. apply would create: " + target.name)
        return 0
    a.out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    head = {"type": "meta", "tool": TOOL, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "source_report": rep.name, "source_report_sha256": rep_sha, "proposed_only": True,
            "db_written": False, "edges": len(edges), "identical_sha256_edges": n_sha,
            "same_tag_edges": n_tag, "skipped_groups": skipped, "max_group": a.max_group}
    try:
        with open(target, "x", encoding="utf-8") as f:
            f.write(json.dumps(head, sort_keys=True) + "\n")
            for e in edges:
                f.write(json.dumps(e, sort_keys=True) + "\n")
    except FileExistsError:
        die("proposals file exists, refusing to overwrite: " + target.name)
    say("wrote " + target.name)
    say("WORK_LOG receipt line (append after review):")
    print("- %s SYNERGY-SEED synergy_seed_v1 apply: proposals=%s sha256=%s from_report=%s edges=%d (sha256=%d tag=%d) skipped_groups=%d | proposals only, no DB/pod/ledger written"
          % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), target.name, sha256_file(target),
             rep_sha, len(edges), n_sha, n_tag, len(skipped)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
