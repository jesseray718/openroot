#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""flood_harvest_v2.py - read-only multi-pod FTS5 flood. Dry run unless --live.
Differences from flood_harvest_v1.sh (each one a bug seen in the v1 run):
 - body column prefers body/content/text (v1 picked the first column, e.g. 'word')
 - word-index tables (word, content) are matched on the word column only
 - tid is resolved through a sibling cell/cells table when the FTS table has no tid
 - correct dedupe: per cell, all matched terms and the MAX score are kept
 - scores are normalized inside each pod/table/term group; bm25 is corpus-relative
 - per pod/table/term LIMIT (default 300), truncation counted in stats
 - errors are recorded with their real text, never swallowed
Ranking = (distinct query terms matched, sum of normalized scores). Basis: design_claim."""
import argparse, hashlib, json, os, re, sqlite3, sys, time
from pathlib import Path

STOP = set("a an and are as at be by does do for from how in is it of on or the to what which with where why".split())
META = ("mtime", "bytes", "size", "blake3", "sha256", "payload_ref", "path", "filepath", "kind", "basis", "sealed_at", "created_at")
BODY_PREF = ("body", "content", "text")
NOT_BODY = {"rowid", "tid", "doc_id", "word"} | set(META)
SNIP = 900


def b2(s):
    return hashlib.blake2b(s.encode("utf-8"), digest_size=32).hexdigest()


def qi(name):
    return '"' + name.replace('"', '""') + '"'


def terms_of(q, cap):
    out = []
    for t in re.findall(r"[a-z0-9]+", q.lower()):
        if t not in STOP and len(t) > 2 and t not in out:
            out.append(t)
    return out[:cap]


def discover(roots, errors):
    seen, pods = set(), []
    for root in roots:
        if not root.exists():
            continue
        for pat in ("*.sqlite3", "*.db"):
            for p in sorted(root.rglob(pat)):
                rp = str(p.resolve())
                if rp in seen or rp.endswith(("-wal", "-shm")):
                    continue
                seen.add(rp)
                try:
                    con = sqlite3.connect(f"file:{rp}?mode=ro", uri=True, timeout=2)
                    tabs = [r[0] for r in con.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%USING fts5%'")]
                    con.close()
                except sqlite3.Error as e:
                    errors.append({"pod": rp, "stage": "discover", "error": str(e)})
                    continue
                if tabs:
                    pods.append((rp, tabs))
    return pods


def sibling(con):
    names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for n in ("cell", "cells"):
        if n in names:
            return n, [r[1] for r in con.execute(f"PRAGMA table_info({qi(n)})")]
    return None, []


def scan_table(con, pod, tname, terms, limit, errors, acc, stats):
    cols = [r[1] for r in con.execute(f"PRAGMA table_info({qi(tname)})")]
    body = next((c for c in BODY_PREF if c in cols), None) or next((c for c in cols if c not in NOT_BODY), None)
    if not body:
        errors.append({"pod": pod, "table": tname, "stage": "body_col", "error": "no body column in " + ",".join(cols)})
        return
    match_col = "word" if ("word" in cols and body != "word") else None
    sib, sib_cols = sibling(con)
    has_tid = "tid" in cols
    sib_text = next((c for c in ("content", "body", "text") if c in sib_cols), None)
    meta_cols = [c for c in ("mtime", "bytes", "size", "blake3", "sha256", "payload_ref") if c in sib_cols]
    tid_sel = qi("tid") if has_tid else "rowid"
    for term in terms:
        q = (f'{match_col}:"{term}"' if match_col else f'"{term}"')
        sql = (f"SELECT {tid_sel}, substr({qi(body)},1,{SNIP}), bm25({qi(tname)}) FROM {qi(tname)} "
               f"WHERE {qi(tname)} MATCH ? ORDER BY bm25({qi(tname)})" + (" LIMIT ?" if limit else ""))
        try:
            rows = con.execute(sql, (q, limit) if limit else (q,)).fetchall()
        except sqlite3.Error as e:
            errors.append({"pod": pod, "table": tname, "term": term, "stage": "match", "error": str(e)})
            continue
        stats["raw_hits"] += len(rows)
        if limit and len(rows) >= limit:
            stats["truncated_groups"] += 1
        mx = max((abs(r[2] or 0.0) for r in rows), default=0.0) or 1.0
        for rid, snip, bm in rows:
            tid = str(rid)
            if not has_tid:
                tid = "rowid:" + tid
                if sib and sib_text and "tid" in sib_cols:
                    try:
                        m = con.execute(f"SELECT tid FROM {qi(sib)} WHERE substr({qi(sib_text)},1,{SNIP})=? LIMIT 1", (snip,)).fetchone()
                        if m:
                            tid = m[0]
                    except sqlite3.Error as e:
                        errors.append({"pod": pod, "table": tname, "stage": "tid_map", "error": str(e)})
            key = f"{pod}::{tname}::{tid}"
            e = acc.get(key)
            if e is None:
                meta = {c: None for c in ("mtime", "bytes", "size", "blake3", "sha256", "payload_ref")}
                if sib and meta_cols and "tid" in sib_cols and not tid.startswith("rowid:"):
                    try:
                        m = con.execute(f"SELECT {','.join(qi(c) for c in meta_cols)} FROM {qi(sib)} WHERE tid=?", (tid,)).fetchone()
                        if m:
                            meta.update(dict(zip(meta_cols, m)))
                    except sqlite3.Error as ex:
                        errors.append({"pod": pod, "table": tname, "stage": "meta", "error": str(ex)})
                e = {"pod": pod, "table": tname, "tid": tid, "snippet": snip or "", "terms": set(),
                     "sum_norm": 0.0, "max_abs_bm25": 0.0, "meta": meta}
                acc[key] = e
            e["terms"].add(term)
            e["sum_norm"] += abs(bm or 0.0) / mx
            e["max_abs_bm25"] = max(e["max_abs_bm25"], abs(bm or 0.0))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query", nargs="*")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--roots", nargs="*")
    ap.add_argument("--limit", type=int, default=300, help="rows per pod/table/term; 0 = unlimited")
    ap.add_argument("--max-terms", type=int, default=12)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    root = Path(os.environ.get("OPENROOT", str(Path.home() / "openroot")))
    q = " ".join(a.query).strip() or os.environ.get("QUERY", "").strip()
    roots = [Path(r).expanduser() for r in (a.roots or [
        root / "pods", Path.home() / "pods", Path.home() / ".local/state/openroot-fulltext-v2",
        root / "bench/state", root / "analysis", root / "workspace/pods", root / "data"])]
    terms = terms_of(q, a.max_terms)
    if not q or not terms:
        print("QUERY_EMPTY_OR_ALL_STOPWORDS"); return 2
    out = Path(a.out) if a.out else root / "workareas" / ("flood-v2-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    if not a.live:
        print("MODE=dry"); print("TERMS:", " ".join(terms)); print("ROOTS:", *map(str, roots)); print("OUT:", out)
        print("DRY-RUN OK - add --live"); return 0
    if out.exists():
        print("OUT_EXISTS - refusing"); return 1
    out.mkdir(parents=True)
    errors, acc = [], {}
    stats = {"raw_hits": 0, "truncated_groups": 0}
    t0 = time.time()
    pods = discover(roots, errors)
    print("TERMS:", " ".join(terms)); print("PODS=%d" % len(pods))
    for pod, tabs in pods:
        try:
            con = sqlite3.connect(f"file:{pod}?mode=ro", uri=True, timeout=3)
        except sqlite3.Error as e:
            errors.append({"pod": pod, "stage": "open", "error": str(e)}); continue
        try:
            for t in tabs:
                scan_table(con, pod, t, terms, a.limit, errors, acc, stats)
        finally:
            con.close()
    rows = []
    for e in acc.values():
        r = dict(e); r["terms"] = sorted(e["terms"]); r["n_terms"] = len(r["terms"])
        r["sum_norm"] = round(e["sum_norm"], 6)
        r["snippet_hash_blake2b256"] = b2(e["snippet"])
        rows.append(r)
    rows.sort(key=lambda r: (-r["n_terms"], -r["sum_norm"], r["pod"], r["tid"]))
    with (out / "flood.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n")
    cov = {k: sum(1 for r in rows if r["meta"].get(k) not in (None, "")) for k in ("mtime", "bytes", "size", "blake3", "sha256", "payload_ref")}
    st = {"question": q, "terms": terms, "pods": len(pods), "raw_hits": stats["raw_hits"], "unique_cells": len(rows),
          "truncated_groups": stats["truncated_groups"], "limit": a.limit, "elapsed_ms": round((time.time() - t0) * 1000, 1),
          "metadata_coverage": cov, "metadata_coverage_pct": {k: round(100.0 * v / max(1, len(rows)), 2) for k, v in cov.items()},
          "error_count": len(errors), "first_errors": errors[:5], "basis": {"counts": "measured", "ranking": "design_claim"}}
    (out / "stats.json").write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")
    dossier = {"question": q, "evidence": rows[:8], "hash_recipe": "blake2b256_compactjson_v1"}
    dossier["dossier_hash_b2"] = b2(json.dumps({k: v for k, v in dossier.items() if k != "dossier_hash_b2"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    (out / "dossier.json").write_text(json.dumps(dossier, indent=2, ensure_ascii=False), encoding="utf-8")
    fh = hashlib.sha256((out / "flood.jsonl").read_bytes()).hexdigest()
    print("PODS=%d RAW=%d UNIQUE_CELLS=%d ERRORS=%d ELAPSED_MS=%s" % (len(pods), stats["raw_hits"], len(rows), len(errors), st["elapsed_ms"]))
    print("META_COVERAGE_PCT:", json.dumps(st["metadata_coverage_pct"]))
    print("FLOOD=%s/flood.jsonl sha256=%s" % (out, fh[:16])); print("DOSSIER=%s/dossier.json" % out)
    print("FLOOD_V2_COMPLETE"); return 0


if __name__ == "__main__":
    sys.exit(main())
