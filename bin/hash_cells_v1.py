#!/usr/bin/env python3
"""hash_cells_v1.py -- every file on a tree -> its own cell in sqlite3.

Per cell: filepath, sha256, blake3 (native, b3: prefix), mtime, size,
metadata (ext, owner, perms, kind), plus analytics tables.
Read-only toward the source tree; writes ONLY the db given.

Usage: python3 hash_cells_v1.py SRC_ROOT OUT.sqlite3 [--max-bytes N] [--deep]
  --deep    hash full content of files larger than 8MB too (slower)
Environment: B3_PY=/tmp/blake3_venv/bin/python for native blake3.
"""
import hashlib, os, sqlite3, subprocess, sys, time, argparse

DDL = """
CREATE TABLE IF NOT EXISTS cell(
  cid INTEGER PRIMARY KEY,
  filepath TEXT UNIQUE, filename TEXT, ext TEXT,
  size INTEGER, mtime INTEGER, mtime_iso TEXT,
  sha256 TEXT, blake3 TEXT, b3_scheme TEXT,
  uid INTEGER, gid INTEGER, mode TEXT, is_text INTEGER,
  lines INTEGER, words INTEGER, sha1 TEXT);
CREATE INDEX IF NOT EXISTS idx_cell_sha ON cell(sha256);
CREATE INDEX IF NOT EXISTS idx_cell_b3  ON cell(blake3);
CREATE INDEX IF NOT EXISTS idx_cell_ext ON cell(ext);
CREATE TABLE IF NOT EXISTS analytics_dupes AS
  SELECT sha256, COUNT(*) n, SUM(size) wasted, MIN(filepath) keep
  FROM cell GROUP BY sha256 HAVING n > 1;
CREATE TABLE IF NOT EXISTS analytics_ext AS
  SELECT ext, COUNT(*) n_files, SUM(size) bytes FROM cell GROUP BY ext ORDER BY bytes DESC;
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""

def b3_native(path, venv_py):
    try:
        r = subprocess.run([venv_py, "-c",
            "import blake3,sys;sys.stdout.write(blake3.blake3(open(sys.argv[1],'rb').read()).hexdigest())",
            path], capture_output=True, text=True)
        if r.returncode == 0 and len(r.stdout.strip()) == 64:
            return "b3:" + r.stdout.strip(), "blake3-native"
    except OSError:
        pass
    return None, None

def sha1_of(data):
    return hashlib.sha1(data).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("db")
    ap.add_argument("--max-bytes", type=int, default=8 << 20)
    ap.add_argument("--deep", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    if not os.path.isdir(root): sys.exit("not a dir: " + root)
    venv_py = os.environ.get("B3_PY", "/tmp/blake3_venv/bin/python")
    if not os.path.exists(venv_py): venv_py = None

    skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv",
                 ".cache", ".stfolder", ".stversions", ".npm", ".cargo",
                 ".rustup", "lost+found", "snap"}
    con = sqlite3.connect(a.db)
    con.executescript(DDL)
    for k, v in (("root", root), ("b3_python", venv_py or "fallback"),
                 ("generated", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))):
        con.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, v))

    n = skipped = native = fallback = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        for name in sorted(filenames):
            p = os.path.join(dirpath, name)
            try:
                if os.path.islink(p) or not os.path.isfile(p):
                    skipped += 1; continue
                st = os.lstat(p)
                if st.st_size > a.max_bytes and not a.deep:
                    skipped += 1; continue
                with open(p, "rb") as f:
                    data = f.read()
                sha = hashlib.sha256(data).hexdigest()
                b3v, scheme = b3_native(p, venv_py) if venv_py else (None, None)
                if b3v is None:
                    b3v = "b2b:" + hashlib.blake2b(data, digest_size=32).hexdigest()
                    scheme = "blake2b-fallback"
                    fallback += 1
                else:
                    native += 1
                st_ = os.stat(p)
                ext = os.path.splitext(name)[1].lower()[:24]
                try:
                    text = data.decode("utf-8"); is_text = 1
                    lines = text.count("\n") + 1
                    words = len(text.split())
                except UnicodeDecodeError:
                    is_text, lines, words = 0, None, None
                con.execute("INSERT OR REPLACE INTO cell VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (os.path.relpath(p, root), name, ext, st.st_size, int(st.st_mtime),
                     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(st.st_mtime)),
                     sha, b3v, scheme, st_.st_uid, st_.st_gid,
                     oct(st_.st_mode)[-4:], is_text, lines, words, sha1_of(data)))
                n += 1
                if n % 2000 == 0:
                    con.commit(); print("  ...%d cells" % n, flush=True)
            except OSError:
                skipped += 1
    con.commit()
    total = con.execute("SELECT COUNT(*) FROM cell").fetchone()[0]
    dupe_waste = con.execute("SELECT COALESCE(SUM(wasted),0) FROM analytics_dupes").fetchone()[0]
    biggest = con.execute("SELECT filepath, size FROM cell ORDER BY size DESC LIMIT 5").fetchall()
    by_ext = con.execute("SELECT ext, n_files, bytes FROM analytics_ext LIMIT 8").fetchall()
    print("== hash_cells_v1 ==")
    print("cells: %d  (skipped: %d)  blake3-native: %d  fallback-b2b: %d" % (total, skipped, native, fallback))
    print("duplicate waste (reclaimable): %.1f MB across %d hash groups" %
          (dupe_waste / 1048576.0, con.execute("SELECT COUNT(*) FROM analytics_dupes").fetchone()[0]))
    print("largest files:")
    for fp, sz in biggest: print("  %10.1f MB  %s" % (sz / 1048576.0, fp))
    print("top extensions by bytes:")
    for ext, nf, by in by_ext: print("  %-12s %6d files  %10.1f MB" % (ext or "(none)", nf, by / 1048576.0))
    con.close()
    print("[done] " + a.db)

if __name__ == "__main__":
    main()
