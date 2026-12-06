#!/usr/bin/env python3
"""tidbit_harvest_v1.py -- read-only October-vs-today classifier for bin/.

Compares the current bin/ tree with data/tidbit/optiplex_bin.db (opened read-only).
Subcommands: dry (default, writes nothing) | apply (writes one NEW JSONL report).
Never writes to any database, ledger or pod. Never overwrites a report.
"""
import argparse, hashlib, json, os, re, sqlite3, sys, time
from pathlib import Path
from urllib.parse import quote

BIN_DIR = Path(__file__).resolve().parent
REPO = BIN_DIR.parent
TOOL = "tidbit_harvest_v1"
DEFAULT_DB = REPO / "data" / "tidbit" / "optiplex_bin.db"
DEFAULT_OUT = REPO.parent / "openroot-private" / "reports"
SKIP_DIRS = {"__pycache__", ".git"}
SKIP_SUFFIX = {".pyc"}
REQUIRED = ["rel_path", "sha256"]
OPTIONAL = ["abs_path", "size_bytes", "mtime", "blake3", "tag", "synergy_id", "seen_at"]


def say(m):
    print("[harvest] " + m)


def unverified(m):
    print("[harvest] UNVERIFIED: " + m)


def die(m, code=1):
    print("[harvest][FATAL] " + m, file=sys.stderr)
    sys.exit(code)


def file_hashes(p):
    s = hashlib.sha256()
    b = hashlib.blake2b(digest_size=32)
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            s.update(chunk)
            b.update(chunk)
    return s.hexdigest(), b.hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def open_ro(db):
    con = sqlite3.connect("file:" + quote(str(db)) + "?mode=ro", uri=True)
    con.execute("PRAGMA query_only=ON")
    con.row_factory = sqlite3.Row
    return con


def preflight_cell_schema():
    p = BIN_DIR / "cell_schema.py"
    if not p.is_file():
        return ["cell_schema.py not found next to this script: algorithm UNVERIFIED"]
    text = p.read_text(errors="replace")
    notes = []
    for i, line in enumerate(text.splitlines(), 1):
        if re.search(r"blake2b|blake3|digest_size|sha256", line):
            notes.append("cell_schema.py:%d: %s" % (i, line.strip()[:110]))
        if len(notes) >= 12:
            break
    squeezed = text.replace(" ", "")
    if "blake2b" in text and "digest_size=32" in squeezed:
        notes.append("READ: blake2b with digest_size=32 present (consistent with BLAKE2b-256); "
                     "hashing unit (whole file vs chunk) UNVERIFIED")
    else:
        notes.append("UNVERIFIED: no blake2b/digest_size=32 pair found in cell_schema.py")
    return notes


def norm(rel):
    r = str(rel).replace("\\", "/")
    while r.startswith("./"):
        r = r[2:]
    if r.startswith("bin/"):
        r = r[4:]
    return r


def key_for_row(r):
    rel = (r.get("rel_path") or "").strip()
    if rel:
        return norm(rel)
    ap = (r.get("abs_path") or "").replace("\\", "/")
    i = ap.rfind("/bin/")
    return ap[i + 5:] if i >= 0 else None


def load_rows(db_path):
    if not db_path.is_file():
        die("database not found: " + str(db_path))
    con = open_ro(db_path)
    try:
        cols = [r["name"] for r in con.execute("PRAGMA table_info(cells)")]
        if not cols:
            die("no cells table in database")
        miss = [c for c in REQUIRED if c not in cols]
        if miss:
            die("cells table lacks required columns: " + ",".join(miss))
        sel = ", ".join([c for c in REQUIRED + OPTIONAL if c in cols])
        rows = [dict(r) for r in con.execute("SELECT " + sel + " FROM cells")]
    finally:
        con.close()
    return cols, rows


def walk_tree():
    out = {}
    for root, dirs, files in os.walk(BIN_DIR):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(files):
            p = Path(root) / fn
            if p.suffix in SKIP_SUFFIX or not p.is_file():
                continue
            out[p.relative_to(BIN_DIR).as_posix()] = p
    return out


def build(db_path):
    cols, rows = load_rows(db_path)
    disk = walk_tree()
    by_key, unkeyed, dup_keys = {}, [], []
    for r in rows:
        k = key_for_row(r)
        if k is None:
            unkeyed.append(r)
        elif k in by_key:
            dup_keys.append(k)
        else:
            by_key[k] = r
    recs = []
    counts = {"UNCHANGED": 0, "CHANGED": 0, "GONE": 0, "UNREADABLE": 0, "NEW": 0}
    blake = {"agree": 0, "disagree": 0, "not_stored": 0}
    for k in sorted(by_key):
        r = by_key[k]
        old_sha = (r.get("sha256") or "").strip().lower()
        old_b = (r.get("blake3") or "").strip().lower()
        old = {"sha256": old_sha, "blake2b256_column": old_b or None,
               "size_bytes": r.get("size_bytes"), "mtime": r.get("mtime")}
        base = {"type": "cell", "rel": k, "tag": r.get("tag"), "synergy_id": r.get("synergy_id")}
        p = disk.get(k)
        if p is None:
            counts["GONE"] += 1
            recs.append(dict(base, status="GONE", old=old))
            continue
        try:
            new_sha, new_b = file_hashes(p)
            st = p.stat()
        except OSError as e:
            counts["UNREADABLE"] += 1
            recs.append(dict(base, status="UNREADABLE", old=old, error=type(e).__name__))
            continue
        new = {"sha256": new_sha, "blake2b256": new_b, "size_bytes": st.st_size, "mtime": st.st_mtime}
        if new_sha == old_sha:
            counts["UNCHANGED"] += 1
            agree = None if not old_b else (new_b == old_b)
            blake["not_stored" if agree is None else ("agree" if agree else "disagree")] += 1
            recs.append(dict(base, status="UNCHANGED", sha256=new_sha, old=old, new=new,
                             blake_column_agrees=agree))
        else:
            counts["CHANGED"] += 1
            recs.append(dict(base, status="CHANGED", old=old, new=new))
    for k in sorted(set(disk) - set(by_key)):
        try:
            new_sha, new_b = file_hashes(disk[k])
            st = disk[k].stat()
            new = {"sha256": new_sha, "blake2b256": new_b, "size_bytes": st.st_size, "mtime": st.st_mtime}
        except OSError:
            new = None
        counts["NEW"] += 1
        recs.append({"type": "cell", "rel": k, "status": "NEW", "new": new})
    accounted = (counts["UNCHANGED"] + counts["CHANGED"] + counts["GONE"] + counts["UNREADABLE"]
                 + len(dup_keys) + len(unkeyed))
    meta = {"type": "meta", "tool": TOOL, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "db_rel": db_path.relative_to(REPO).as_posix() if str(db_path).startswith(str(REPO)) else db_path.name,
            "db_sha256": sha256_file(db_path), "db_rows": len(rows), "db_columns": cols,
            "files_on_disk": len(disk), "counts": counts, "duplicate_db_keys": sorted(set(dup_keys)),
            "unkeyed_db_rows": len(unkeyed), "blake_column_vs_blake2b256": blake,
            "all_db_rows_accounted": accounted == len(rows)}
    return meta, recs


def report(meta, recs, preflight):
    say("--- preflight: cell_schema.py (read-only text scan)")
    for n in preflight:
        say("  " + n)
    c = meta["counts"]
    say("--- input: %s | sha256 %s | rows %d | files on disk %d"
        % (meta["db_rel"], meta["db_sha256"][:16], meta["db_rows"], meta["files_on_disk"]))
    say("--- classification: UNCHANGED %d | CHANGED %d | GONE %d | UNREADABLE %d | NEW %d"
        % (c["UNCHANGED"], c["CHANGED"], c["GONE"], c["UNREADABLE"], c["NEW"]))
    say("--- accounting: every DB row classified = %s (duplicates %d, unkeyed %d)"
        % (meta["all_db_rows_accounted"], len(meta["duplicate_db_keys"]), meta["unkeyed_db_rows"]))
    b = meta["blake_column_vs_blake2b256"]
    say("--- stored 'blake3' column vs fresh BLAKE2b-256 on unchanged files: agree %d | disagree %d | not stored %d"
        % (b["agree"], b["disagree"], b["not_stored"]))
    if b["disagree"]:
        unverified("stored hash column does not match BLAKE2b-256 for %d unchanged file(s); algorithm of that column not confirmed" % b["disagree"])
    for st in ("CHANGED", "GONE", "NEW"):
        names = [r["rel"] for r in recs if r["status"] == st][:10]
        if names:
            say("--- %s (first %d): %s" % (st, len(names), ", ".join(names)))


def main():
    os.umask(0o077)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--db", type=Path, default=DEFAULT_DB)
    common.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap = argparse.ArgumentParser(description=__doc__, parents=[common])
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("dry", parents=[common], help="classify and print; write nothing (default)")
    sub.add_parser("apply", parents=[common], help="classify and write one new JSONL report")
    a = ap.parse_args()
    cmd = a.cmd or "dry"
    meta, recs = build(a.db)
    meta["preflight"] = preflight_cell_schema()
    report(meta, recs, meta["preflight"])
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    target = a.out_dir / ("tidbit_harvest_%s.jsonl" % ts)
    if cmd == "dry":
        say("DRY RUN: nothing written. apply would create: " + target.name)
        return 0 if meta["all_db_rows_accounted"] else 2
    a.out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        with open(target, "x", encoding="utf-8") as f:
            f.write(json.dumps(meta, sort_keys=True) + "\n")
            for r in recs:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    except FileExistsError:
        die("report already exists, refusing to overwrite: " + target.name)
    c = meta["counts"]
    say("wrote " + target.name)
    say("WORK_LOG receipt line (append after review):")
    print("- %s HARVEST tidbit_harvest_v1 apply: report=%s sha256=%s db_sha256=%s unchanged=%d changed=%d gone=%d new=%d unreadable=%d | read-only, no ledger/pod/DB written"
          % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), target.name, sha256_file(target),
             meta["db_sha256"], c["UNCHANGED"], c["CHANGED"], c["GONE"], c["NEW"], c["UNREADABLE"]))
    return 0 if meta["all_db_rows_accounted"] else 2


if __name__ == "__main__":
    sys.exit(main())
