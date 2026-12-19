#!/usr/bin/env python3
import argparse, datetime, hashlib, html, os, re, sqlite3, sys, time

def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="replace")).hexdigest()

def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def html_to_text(raw: str) -> str:
    txt = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    txt = re.sub(r"</?(p|div|br|h[1-6]|li|tr|table|blockquote|pre)[^>]*>", "\n", txt, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"[ \t\r\f\v]+", " ", txt)
    txt = re.sub(r"\n\s*\n+", "\n\n", txt)
    return txt.strip()

def init_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.executescript("""
    CREATE TABLE IF NOT EXISTS pages (
        entry_path TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        text_sha TEXT NOT NULL,
        chars INTEGER NOT NULL,
        body TEXT NOT NULL,
        extracted_at TEXT NOT NULL
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS pages_fts USING fts5(
        title, body, content='pages', content_rowid='rowid'
    );
    CREATE TRIGGER IF NOT EXISTS pages_ai AFTER INSERT ON pages BEGIN
        INSERT INTO pages_fts(rowid, title, body) VALUES (new.rowid, new.title, new.body);
    END;
    """)
    con.commit()
    return con

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zim", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="0 = all entries")
    ap.add_argument("--commit-every", type=int, default=500)
    args = ap.parse_args()

    from libzim.reader import Archive
    archive = Archive(args.zim)
    con = init_db(args.out)
    total = archive.entry_count
    max_i = total if args.limit <= 0 else min(total, args.limit)
    inserted = skipped = errors = 0
    t0 = time.time()

    for i in range(max_i):
        try:
            entry = archive._get_entry_by_id(i) if hasattr(archive, "_get_entry_by_id") else None
            if entry is None:
                continue
            path = entry.path
            if con.execute("SELECT 1 FROM pages WHERE entry_path=?", (path,)).fetchone():
                skipped += 1
                continue
            if entry.is_redirect:
                continue
            item = entry.get_item()
            mime = getattr(item, "mimetype", "") or ""
            if "html" not in mime and "text" not in mime:
                continue
            raw = bytes(item.content).decode("utf-8", errors="replace")
            body = html_to_text(raw)
            if len(body) < 80:
                continue
            title = entry.title or path
            tsha = sha256_text(body)
            con.execute(
                "INSERT OR IGNORE INTO pages(entry_path, title, text_sha, chars, body, extracted_at) VALUES(?,?,?,?,?,?)",
                (path, title, tsha, len(body), body, utc_now()),
            )
            inserted += 1
            if inserted % args.commit_every == 0:
                con.commit()
                rate = (i + 1) / max(time.time() - t0, 0.001)
                print(f"[{i+1}/{max_i}] inserted={inserted} skipped={skipped} err={errors} rate={rate:.1f}/s", flush=True)
        except Exception:
            errors += 1

    con.commit()
    con.close()
    print(f"DONE inserted={inserted} skipped={skipped} err={errors} out={args.out}")

if __name__ == "__main__":
    main()
