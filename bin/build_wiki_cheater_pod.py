#!/usr/bin/env python3
import argparse, datetime, glob, hashlib, html, json, os, re, sqlite3, sys

HOME = os.path.expanduser("~")
ZIM_VENV_PY = os.path.join(HOME, "venvs", "zim", "bin", "python")

def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="replace")).hexdigest()

def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def strip_html(raw: str) -> str:
    txt = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()

def init_pod(db_path: str) -> sqlite3.Connection:
    con = sqlite3.connect(db_path, timeout=30)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript("""
    CREATE TABLE IF NOT EXISTS articles (
        doc_sha TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        zim_path TEXT NOT NULL,
        entry_path TEXT NOT NULL,
        query_seed TEXT NOT NULL,
        body TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5(
        title, body, query_seed, content='articles', content_rowid='rowid'
    );
    CREATE TRIGGER IF NOT EXISTS articles_ai AFTER INSERT ON articles BEGIN
        INSERT INTO articles_fts(rowid, title, body, query_seed)
        VALUES (new.rowid, new.title, new.body, new.query_seed);
    END;
    CREATE TABLE IF NOT EXISTS mistakes_seen (
        sig_sha TEXT PRIMARY KEY,
        kind TEXT NOT NULL,
        detail TEXT NOT NULL,
        hits INTEGER NOT NULL DEFAULT 1,
        first_seen TEXT NOT NULL,
        last_seen TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS gap_runs (
        run_id TEXT PRIMARY KEY,
        zim_used TEXT,
        seed_count INTEGER NOT NULL,
        articles_added INTEGER NOT NULL,
        new_mistakes INTEGER NOT NULL,
        created_at TEXT NOT NULL
    );
    """)
    con.commit()
    return con

def collect_seeds(exam_path: str, queue_db: str, chain_path: str) -> list[str]:
    seeds = [
        "Kozeny Carman equation permeability",
        "SHA-256 cryptographic hash function",
        "SQLite FTS5 full text search",
        "proof of work consensus ledger",
        "permaculture soil hydrology",
        "Stirling engine thermal efficiency",
    ]
    if os.path.isfile(exam_path):
        try:
            data = json.load(open(exam_path, encoding="utf-8"))
            items = data.get("items", data) if isinstance(data, dict) else data
            for it in items:
                q = (it.get("q") or it.get("question") or "").strip()
                if q:
                    seeds.append(q)
        except Exception:
            pass
    if os.path.isfile(queue_db):
        try:
            qc = sqlite3.connect(f"file:{queue_db}?mode=ro", uri=True, timeout=5)
            for status, text, note in qc.execute(
                "SELECT status, COALESCE(text,''), COALESCE(note,'') FROM tasks WHERE status != 'DONE'"
            ).fetchall():
                toks = re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", f"{text} {note}")
                if toks:
                    seeds.append(" ".join(toks[:6]))
            qc.close()
        except Exception:
            pass
    if os.path.isfile(chain_path):
        try:
            for line in open(chain_path, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("match") is False or "FAIL" in json.dumps(rec):
                    seeds.append(f"{rec.get('kind','')} {rec.get('id','')}".strip())
        except Exception:
            pass
    dedup, seen = [], set()
    for s in seeds:
        k = re.sub(r"\s+", " ", s.lower()).strip()
        if k and k not in seen:
            seen.add(k)
            dedup.append(s)
    return dedup[:64]

def record_mistakes(con: sqlite3.Connection, queue_db: str, chain_path: str) -> int:
    now = utc_now()
    added = 0
    sigs = []
    if os.path.isfile(queue_db):
        try:
            qc = sqlite3.connect(f"file:{queue_db}?mode=ro", uri=True, timeout=5)
            for tid, status, note in qc.execute(
                "SELECT id, status, COALESCE(note,'') FROM tasks WHERE status='BOUNCED' OR note LIKE '%FAIL%' OR note LIKE '%empty%'"
            ).fetchall():
                sigs.append(("queue_bounce", f"{tid}:{status}:{note[:160]}"))
            qc.close()
        except Exception:
            pass
    if os.path.isfile(chain_path):
        for line in open(chain_path, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if rec.get("match") is False or rec.get("tier") == "abstain":
                sigs.append(("chain_miss", f"{rec.get('id','')}:{rec.get('tier','')}:{rec.get('answer','')}"))
    for kind, detail in sigs:
        sig = sha256_text(f"{kind}|{re.sub(r'[0-9a-f]{12,}', '<sha>', detail.lower())}")
        cur = con.execute("SELECT hits FROM mistakes_seen WHERE sig_sha=?", (sig,)).fetchone()
        if cur:
            con.execute("UPDATE mistakes_seen SET hits=hits+1, last_seen=? WHERE sig_sha=?", (now, sig))
        else:
            con.execute(
                "INSERT INTO mistakes_seen(sig_sha, kind, detail, hits, first_seen, last_seen) VALUES(?,?,?,1,?,?)",
                (sig, kind, detail[:300], now, now),
            )
            added += 1
    con.commit()
    return added

def ingest_from_zim(con: sqlite3.Connection, zim_path: str, seeds: list[str], max_per_seed: int = 2) -> int:
    try:
        from libzim.reader import Archive
        from libzim.search import Query, Searcher
    except Exception as e:
        print(f"libzim unavailable ({e}); skipping ZIM ingest", file=sys.stderr)
        return 0
    try:
        archive = Archive(zim_path)
    except Exception as e:
        print(f'ZIM open failed ({e}); skipping ingest', file=sys.stderr)
        return 0
    searcher = Searcher(archive)
    now = utc_now()
    added = 0
    for seed in seeds:
        terms = " ".join(re.findall(r"[A-Za-z0-9_-]{3,}", seed)[:6]) or seed
        try:
            res = searcher.search(Query().set_query(terms))
            est = res.getEstimatedMatches() if hasattr(res, "getEstimatedMatches") else res.get_estimated_matches()
            get_fn = res.getResults if hasattr(res, "getResults") else res.get_results
            count = min(max_per_seed, int(est))
            for item in get_fn(0, count):
                path = item.path if hasattr(item, "path") else str(item)
                entry = archive.get_entry_by_path(path)
                item_obj = entry.get_item()
                raw = bytes(item_obj.content).decode("utf-8", errors="replace")
                body = strip_html(raw)[:8000]
                if len(body) < 120:
                    continue
                doc_sha = sha256_text(f"{zim_path}|{path}|{body[:1000]}")
                cur = con.execute(
                    "INSERT OR IGNORE INTO articles(doc_sha, title, zim_path, entry_path, query_seed, body, created_at) VALUES(?,?,?,?,?,?,?)",
                    (doc_sha, entry.title or path, zim_path, path, seed, body, now),
                )
                if cur.rowcount:
                    added += 1
        except Exception:
            continue
    con.commit()
    return added

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pod", required=True)
    ap.add_argument("--zim", default="")
    ap.add_argument("--exam", default=os.path.join(HOME, "openroot-loop", "exam.json"))
    ap.add_argument("--queue-db", default=os.path.join(HOME, "openroot", "state", "crew", "task_queue.sqlite"))
    ap.add_argument("--chain", default=os.path.join(HOME, "openroot-loop", "bot_chain.jsonl"))
    ap.add_argument("--max-per-seed", type=int, default=2)
    args = ap.parse_args()

    # If called from system python while ~/venvs/zim/bin/python exists and has libzim, re-exec once.
    if args.zim and os.path.isfile(ZIM_VENV_PY) and os.path.realpath(sys.executable) != os.path.realpath(ZIM_VENV_PY):
        try:
            import libzim  # noqa: F401
        except ImportError:
            os.execv(ZIM_VENV_PY, [ZIM_VENV_PY, __file__, "--pod", args.pod, "--zim", args.zim,
                                   "--exam", args.exam, "--queue-db", args.queue_db,
                                   "--chain", args.chain, "--max-per-seed", str(args.max_per_seed)])

    con = init_pod(args.pod)
    seeds = collect_seeds(args.exam, args.queue_db, args.chain)
    new_mistakes = record_mistakes(con, args.queue_db, args.chain)
    added = ingest_from_zim(con, args.zim, seeds, args.max_per_seed) if (args.zim and os.path.isfile(args.zim)) else 0
    run_id = f"cheater-{utc_now()}"
    con.execute(
        "INSERT OR REPLACE INTO gap_runs(run_id, zim_used, seed_count, articles_added, new_mistakes, created_at) VALUES(?,?,?,?,?,?)",
        (run_id, args.zim or None, len(seeds), added, new_mistakes, utc_now()),
    )
    con.commit()
    total_articles = con.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    total_mistakes = con.execute("SELECT COUNT(*) FROM mistakes_seen").fetchone()[0]
    con.close()
    print(json.dumps({
        "pod": args.pod,
        "zim_used": args.zim if (args.zim and os.path.isfile(args.zim)) else None,
        "seeds": len(seeds),
        "articles_added": added,
        "total_articles": total_articles,
        "new_mistakes": new_mistakes,
        "total_mistake_signatures": total_mistakes,
    }, indent=2))

if __name__ == "__main__":
    main()
