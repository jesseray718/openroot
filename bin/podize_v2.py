#!/usr/bin/env python3
"""podize_v2.py -- schema-exact podizer: any tree -> incumbent cells.pod format.

Byte-matches bin/cell_schema.py (sha cf245600...):
  cell(tid PK, level, parent_tid REFERENCES cell, blake3, sha256, bytes,
       mtime, prev, kind, payload_ref)
  taxon(rank, name, tid REFERENCES cell, fts_table)
  cell_fts = fts5(tid UNINDEXED, body, tokenize='unicode61 remove_diacritics 2')
  b3(s)  = blake2b(s.encode(), digest_size=32).hexdigest()
  tid    = b3(str(level)+kind+str(parent)+b3(body))
Writes ONLY the pod db given as argument (never the primary cells.pod.sqlite3
when it lives inside the scanned tree).

Usage:
  python3 podize_v2.py TREE [OUT.pod.sqlite3] [--kind file_cell] [--kingdom NAME] [--max-bytes N]
"""
import hashlib, os, sqlite3, sys, time

DDL = """
CREATE TABLE IF NOT EXISTS cell (
    tid          TEXT PRIMARY KEY,
    level        INTEGER NOT NULL,
    parent_tid   TEXT REFERENCES cell(tid),
    blake3       TEXT NOT NULL,
    sha256       TEXT NOT NULL,
    bytes        INTEGER NOT NULL,
    mtime        INTEGER NOT NULL,
    prev         TEXT,
    kind         TEXT NOT NULL,
    payload_ref  TEXT
);
CREATE TABLE IF NOT EXISTS taxon (
    rank        TEXT NOT NULL,
    name        TEXT NOT NULL,
    tid         TEXT PRIMARY KEY REFERENCES cell(tid),
    fts_table   TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS cell_fts USING fts5(
    tid UNINDEXED, body, tokenize='unicode61 remove_diacritics 2'
);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""

def b3(s):
    return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

def sha256(s):
    return hashlib.sha256(s.encode()).hexdigest()

def insert_fts(con, tid, body):
    """Same SAVEPOINT guard semantics as cell_schema.insert_fts."""
    con.execute("SAVEPOINT openroot_fts_guard")
    try:
        inserted = con.execute(
            "INSERT INTO cell_fts (tid, body) SELECT ?, ? WHERE NOT EXISTS "
            "(SELECT 1 FROM cell_fts WHERE tid=?)", (tid, body, tid)).rowcount
        rows = con.execute(
            "SELECT DISTINCT body COLLATE BINARY FROM cell_fts WHERE tid=? LIMIT 2",
            (tid,)).fetchall()
        if len(rows) != 1 or rows[0][0] != body:
            raise ValueError("conflicting FTS body for existing TID: %s" % tid[:16])
    except BaseException:
        con.execute("ROLLBACK TO openroot_fts_guard")
        con.execute("RELEASE openroot_fts_guard")
        raise
    con.execute("RELEASE openroot_fts_guard")
    return inserted == 1

def insert_cell(con, level, kind, parent_tid, body, payload_ref=None, prev=None):
    lb = b3(body)
    tid = b3(str(level) + kind + str(parent_tid) + lb)
    con.execute("INSERT OR IGNORE INTO cell VALUES (?,?,?,?,?,?,?,?,?,?)",
        (tid, level, parent_tid, lb, sha256(body), len(body.encode()),
         int(time.time()), prev, kind, payload_ref))
    insert_fts(con, tid, body)
    return tid

TEXTISH = {".md", ".txt", ".py", ".sh", ".json", ".jsonl", ".csv", ".log",
           ".tsv", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sql", ".js",
           ".html", ".css", ".xml", ".rst"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv",
             ".cache", ".stfolder", ".stversions", ".npm", ".cargo",
             ".rustup", ".pytest_cache", ".mypy_cache", "lost+found"}

def podize(root, out, kind="file_cell", kingdom="Cornellia", max_bytes=1 << 20):
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        sys.exit("FAIL: not a directory: %s" % root)
    if os.path.basename(out) == "cells.pod.sqlite3" and \
       os.path.abspath(out).startswith(root):
        sys.exit("REFUSE: would write the primary pod inside its own source tree")
    con = sqlite3.connect(out)
    con.executescript(DDL)
    for k, v in (("root", root), ("scheme", "blake2b-256-legacy-b3"),
                 ("schema", "cell_schema.cf245600-compatible"),
                 ("generated", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))):
        con.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, v))

    desc = "%s: podized tree %s (%s)." % (kingdom, root, kind)
    kb = b3(desc)
    ktid = b3("4taxonNone" + kb)
    con.execute("INSERT OR IGNORE INTO cell VALUES (?,?,?,?,?,?,?,?,?,?)",
        (ktid, 4, None, kb, sha256(desc), len(desc.encode()),
         int(time.time()), None, "taxon", None))
    insert_fts(con, ktid, desc)
    con.execute("INSERT OR IGNORE INTO taxon VALUES ('kingdom', ?, ?, 'cell_fts')",
                (kingdom, ktid))

    prev = None
    n = skipped = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            p = os.path.join(dirpath, name)
            try:
                if os.path.islink(p) or not os.path.isfile(p):
                    skipped += 1; continue
                st = os.lstat(p)
                if os.path.splitext(name)[1].lower() not in TEXTISH \
                   or st.st_size > max_bytes:
                    skipped += 1; continue
                body = open(p, "r", errors="replace").read()
                rel = os.path.relpath(p, root)
                prev = insert_cell(con, 0, kind, ktid, body, payload_ref=rel, prev=prev)
                n += 1
                if n % 500 == 0:
                    con.commit()
            except OSError:
                skipped += 1
    con.commit()
    total = con.execute("SELECT COUNT(*) FROM cell").fetchone()[0]
    fts = con.execute("SELECT COUNT(*) FROM cell_fts").fetchone()[0]
    head = con.execute("SELECT tid FROM cell WHERE kind=? ORDER BY rowid DESC LIMIT 1",
                       (kind,)).fetchone()
    print("pod:            %s" % out)
    print("root:           %s" % root)
    print("cells added:    %d  (skipped binary/oversize/links: %d)" % (n, skipped))
    print("cell total:     %d | fts rows: %d" % (total, fts))
    print("kingdom tid:    %s" % ktid[:16])
    print("last file tid:  %s" % (head[0][:16] if head else "(none)"))
    con.close()
    print("[ok] verify with: CELL_DB=<this pod> python3 bin/cell_schema.py verify")

def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    kw = {"kind": "file_cell", "kingdom": "Cornellia", "max_bytes": 1 << 20}
    while args and args[0].startswith("--"):
        a = args.pop(0)
        if a == "--kind": kw["kind"] = args.pop(0)
        elif a == "--kingdom": kw["kingdom"] = args.pop(0)
        elif a == "--max-bytes": kw["max_bytes"] = int(args.pop(0))
        else: sys.exit("unknown flag " + a)
    out = args[1] if len(args) > 1 else \
        "podized_" + os.path.basename(os.path.normpath(args[0])) + ".sqlite3"
    podize(args[0], out, **kw)

if __name__ == "__main__":
    main()
