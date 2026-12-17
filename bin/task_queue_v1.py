#!/usr/bin/env python3
"""task_queue_v1.py - accumulated-task queue for specialist models.
Each task: class (coder|verifier|synthesizer|analyst), payload, origin receipt,
acceptance check description, blake2b id, status lifecycle
QUEUED -> CLAIMED -> DONE|BOUNCED. Never deletes: bounce is the terminal no-good path.

Usage:
  enqueue  --class coder --origin "<where it came from>" --accept "<done definition>" --text "<task>"
  list     [--class C] [--status S]         (status defaults to QUEUED)
  claim    --class C [--limit N]            (marks CLAIMED, prints ids)
  show     --id <id>
  done     --id <id> --note "<result>"      (terminal, receipt-worthy)
  bounce   --id <id> --note "<why unverifiable/failed>"   (terminal -> NEEDS-HUMAN path)
  stats                                       (counts per class/status)
"""
import argparse, hashlib, json, os, re, sqlite3, sys, time


# ENQUEUE-GUARD v2: reject log-spam / receipt-noise tasks
def _guard_rejects(text):
    if not text or not text.strip():
        return "empty task text"
    if len(re.findall(r"FIX FAILED: supervisor attempt", text)) >= 3:
        return "autohealer fix-failed log spam (route to mistake engine, not coder queue)"
    if not re.search(r"[?.]", text) and re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", text) and len(text) < 300:
        return "bare timestamp receipt line, not a task"
    return None

DB = os.path.expanduser("~/openroot/state/crew/task_queue.sqlite")

def canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def conn():
    c = sqlite3.connect(DB)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA foreign_keys=ON")
    return c

def ensure(c):
    c.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id TEXT PRIMARY KEY,
        cls TEXT NOT NULL,
        text TEXT NOT NULL,
        origin TEXT NOT NULL,
        accept TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'QUEUED',
        created_ts TEXT NOT NULL,
        claimed_ts TEXT,
        ended_ts TEXT,
        note TEXT
    )""")
    c.execute("CREATE INDEX IF NOT EXISTS ix_tasks_cls_status ON tasks(cls, status)")

def uid(cls, text, created):
    h = hashlib.blake2b(canon({"cls": cls, "text": text, "created": created}).encode(),
                        digest_size=16).hexdigest()
    return f"t:{cls[:3]}:{h}"

def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enqueue")
    e.add_argument("--class", dest="cls", required=True)
    e.add_argument("--origin", required=True)
    e.add_argument("--accept", required=True)
    e.add_argument("--text", required=True)
    l = sub.add_parser("list"); l.add_argument("--class", dest="cls"); l.add_argument("--status")
    cl = sub.add_parser("claim"); cl.add_argument("--class", dest="cls", required=True)
    cl.add_argument("--limit", type=int, default=3)
    s = sub.add_parser("show"); s.add_argument("--id", required=True)
    d = sub.add_parser("done"); d.add_argument("--id", required=True); d.add_argument("--note", required=True)
    b = sub.add_parser("bounce"); b.add_argument("--id", required=True); b.add_argument("--note", required=True)
    sub.add_parser("stats")
    a = p.parse_args()

    c = conn(); ensure(c)
    if a.cmd == "enqueue":
        if a.cls not in ("coder", "verifier", "synthesizer", "analyst"):
            sys.exit("REFUSED: unknown class")
        t = now(); i = uid(a.cls, a.text, t)
        try:
            _r = _guard_rejects(a.text)
            if _r:
                print("REJECTED enqueue (%s): %s" % (_r, task_id))
                return
            c.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (i, a.cls, a.text, a.origin, a.accept, "QUEUED", t, None, None, None))
        except sqlite3.IntegrityError:
            c.close(); print(f"SKIP already queued: {i}"); return
        c.commit()
        print(json.dumps({"id": i, "cls": a.cls, "status": "QUEUED", "ts": t}))
    elif a.cmd == "list":
        st = getattr(a, "status", None) or "QUEUED"
        q = "SELECT id, cls, status, substr(text,1,100) FROM tasks WHERE status=?"
        args = [st]
        if a.cls: q += " AND cls=?"; args.append(a.cls)
        for r in c.execute(q + " ORDER BY created_ts", args):
            print("\t".join(r))
    elif a.cmd == "claim":
        rows = c.execute("SELECT id FROM tasks WHERE cls=? AND status='QUEUED' ORDER BY created_ts LIMIT ?",
                         (a.cls, a.limit)).fetchall()
        t = now()
        for (i,) in rows:
            c.execute("UPDATE tasks SET status='CLAIMED', claimed_ts=? WHERE id=?", (t, i))
            print(i)
        c.commit()
    elif a.cmd == "show":
        r = c.execute("SELECT * FROM tasks WHERE id=?", (a.id,)).fetchone()
        print(json.dumps(dict(zip(("id","cls","text","origin","accept","status","created_ts","claimed_ts","ended_ts","note"), r)), indent=1)) if r else sys.exit("NOT FOUND")
    elif a.cmd in ("done", "bounce"):
        st = "DONE" if a.cmd == "done" else "BOUNCED"
        cur = c.execute("UPDATE tasks SET status=?, ended_ts=?, note=? WHERE id=? AND status='CLAIMED'",
                        (st, now(), a.note, a.id))
        c.commit()
        print(f"{st}: {a.id}" if cur.rowcount else f"REFUSED: {a.id} not in CLAIMED state")
    elif a.cmd == "stats":
        for r in c.execute("SELECT cls, status, COUNT(*) FROM tasks GROUP BY cls, status ORDER BY cls"):
            print("\t".join(map(str, r)))
    c.close()

if __name__ == "__main__":
    main()
