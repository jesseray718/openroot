#!/usr/bin/env python3
"""verify_all.py -- positional-identity + prev-continuity check for ALL cells.

Same derivation as cell_schema.verify uses for ledger_block, generalized:
  tid == b3(str(level)+kind+str(parent_tid)+blake3)      for every row
  blake3 == blake2b(body_bytes, digest_size=32)          via FTS body join
  every prev (where set) equals the tid of the prior sibling cell
Usage: CELL_DB=/path/pod.sqlite3 python3 verify_all.py
"""
import hashlib, os, sqlite3, sys

db = os.environ.get("CELL_DB")
if not db:
    sys.exit("set CELL_DB")
con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)

def b3(s):
    return hashlib.blake2b(s.encode(), digest_size=32).hexdigest()

rows = list(con.execute(
    "SELECT cell.tid, cell.level, cell.kind, cell.parent_tid, cell.blake3, "
    "cell.prev, cell_fts.body FROM cell LEFT JOIN cell_fts ON cell.tid=cell_fts.tid "
    "ORDER BY cell.rowid"))
identity_bad = body_bad = prev_bad = 0
last_by_parent = {}
for tid, level, kind, parent, blk, prev, body in rows:
    expect = b3(str(level) + kind + str(parent) + blk)
    if expect != tid:
        identity_bad += 1
        if identity_bad <= 3:
            print("TID-MISMATCH:", tid[:16], "expect", expect[:16], kind)
    if body is not None:
        if b3(body) != blk:
            body_bad += 1
            if body_bad <= 3:
                print("BODY-HASH-MISMATCH:", tid[:16])
    if prev:
        if last_by_parent.get(parent) != prev:
            prev_bad += 1
            if prev_bad <= 3:
                print("PREV-BREAK at:", tid[:16], "parent", (parent or "None")[:8])
    last_by_parent[parent] = tid
print("cells: %d | identity-broken: %d | body-hash-broken: %d | prev-broken: %d"
      % (len(rows), identity_bad, body_bad, prev_bad))
sys.exit(0 if (identity_bad or body_bad or prev_bad) == 0 else 4)
