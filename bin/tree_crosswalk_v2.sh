#!/usr/bin/env bash
# tree_crosswalk_v2.sh — crosswalk tree with hash CACHE FIRST (doctrine: no recompute when receipts exist)
# Pass 0: load known hashes from pod cell tables + dedupe manifests + stage0 receipts, keyed (path,size,mtime).
# Pass 1: walk; adopt cached hash on exact match (source-tagged); hash fresh only on miss.
# Pass 2: pod cell join + orphans. Read-only inputs; writes only to workareas + receipts.
set -u
BASE="${1:-$HOME}"
OUT="${2:-$HOME/openroot/workareas/tree_crosswalk_$(date -u +%Y%m%dT%H%M%SZ)}"
RECEIPTS="$HOME/openroot/receipts"
mkdir -p "$OUT" "$RECEIPTS"

cat > "$OUT/driver.py" <<'PY'
#!/usr/bin/env python3
import hashlib, json, os, pathlib, sqlite3, time
BASE = pathlib.Path(os.environ["BASE"])
OUT = pathlib.Path(os.environ["OUT"])
SKIP_DIRS = {".cache", "node_modules", ".git", "__pycache__", "quarantine", ".stfolder", "_SYNC"}
MAX_FILE = 512 * 1024 * 1024

try:
    import blake3; HAVE_B3 = True
except ImportError:
    HAVE_B3 = False

# ---------- Pass 0: load known hashes ----------
# cache[(abs_path, size, mtime)] = {"sha256":..., "blake3":..., "src":...}
cache = {}

def put(p, size, mtime, sha, b3, src):
    cur = cache.get((p, size, mtime))
    if cur is None:
        cache[(p, size, mtime)] = {"sha256": sha, "blake3": b3, "src": src}
    else:
        # merge: prefer entry that now has both algorithms
        if sha and not cur["sha256"]: cur["sha256"] = sha; cur["src"] = src
        if b3 and not cur["blake3"]: cur["blake3"] = b3
        elif b3 and cur["blake3"] and cur["blake3"] != b3:
            cur["blake3"] = b3; cur["src"] = src  # conflict: last writer wins, receipted

# 0a. pod cell tables (hash_cells_v1 schema: filepath, blake3, sha256, mtime, bytes)
import glob as _g
cell_candidates = []
for root in (pathlib.Path.home()/"pods", pathlib.Path.home()/"openroot"/"pods"):
    if root.is_dir():
        cell_candidates += [p for p in root.rglob("*.db")] + [p for p in root.rglob("*.sqlite3")]
n_cell_db = 0
for pdb in cell_candidates:
    if any(s in str(pdb) for s in SKIP_DIRS): continue
    try:
        c = sqlite3.connect(f"file:{pdb}?mode=ro", uri=True, timeout=3)
        tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        for t in tabs:
            try:
                cols = [r[1] for r in c.execute(f"PRAGMA table_info('{t}')")]
            except sqlite3.Error: continue
            if "filepath" not in cols and "path" not in cols: continue
            b3c = "blake3" if "blake3" in cols else None
            shc = "sha256" if "sha256" in cols else None
            if not (b3c or shc): continue
            pcol = "filepath" if "filepath" in cols else "path"
            mcol = "mtime" if "mtime" in cols else None
            scol = next((k for k in ("bytes","size","st_size") if k in cols), None)
            if not (mcol and scol): continue
            sel = f"SELECT {pcol}, {scol}, {mcol}"
            if shc: sel += f", {shc}"
            if b3c: sel += f", {b3c}"
            sel += f" FROM '{t}'"
            try:
                for row in c.execute(sel):
                    fp, sz, mt = str(row[0]), row[1], row[2]
                    sha = b3 = None
                    idx = 3
                    if shc: sha = row[idx]; idx += 1
                    if b3c: b3 = row[idx]
                    if isinstance(sha, str) and len(sha) != 64: sha = None
                    if isinstance(b3, str) and len(b3) != 64: b3 = None
                    if sha or b3:
                        put(fp, sz, mt, sha, b3, f"cells:{pdb.name}:{t}")
            except sqlite3.Error: continue
        c.close(); n_cell_db += 1
    except sqlite3.Error: continue
print(f"pass0: cell DBs read: {n_cell_db} | cache entries: {len(cache)}")

# 0b. dedupe manifests (tonight's quarantine receipts carry sha256 + origin)
for mf in pathlib.Path.home().glob("quarantine/*/QUARANTINE_MANIFEST.json"):
    try:
        for r in json.loads(mf.read_text()):
            fp = r.get("moved_from") or r.get("origin") or ""
            sha = r.get("sha256") or r.get("sha") or ""
            if fp and isinstance(sha, str) and len(sha) == 64:
                put(fp, -1, 0, sha, None, f"manifest:{mf.parent.name}")  # size/mtime unknown: match on path only later
    except Exception: continue
print(f"pass0: after manifests | cache entries: {len(cache)}")

# 0c. stage0 receipts (large JSON; stream-parse if possible)
for sf in (pathlib.Path.home()/"openroot"/"receipts"/"stage0").glob("*.json"):
    try:
        d = json.loads(sf.read_text())
        items = d if isinstance(d, list) else d.get("files") or d.get("rows") or []
        for r in items:
            if not isinstance(r, dict): continue
            fp = r.get("path") or r.get("filepath") or ""
            sha = r.get("sha256"); b3 = r.get("blake3")
            sz = r.get("bytes") or r.get("size") or -1
            mt = r.get("mtime") or 0
            if fp and (sha or b3):
                put(str(fp), sz, mt, sha if isinstance(sha, str) and len(sha)==64 else None,
                    b3 if isinstance(b3, str) and len(b3)==64 else None, f"stage0:{sf.name}")
    except Exception: continue
print(f"pass0: after stage0 receipts | cache entries: {len(cache)}")

# ---------- Pass 1: walk; adopt or hash ----------
rows = []
n_adopt = n_fresh = n_miss_hash = 0
hash_seconds = 0.0
for dp, dn, fn in os.walk(BASE):
    dn[:] = [d for d in dn if d not in SKIP_DIRS and not d.startswith(".sync")]
    for name in fn:
        if ".sync_bak-" in name or name.startswith(".tmp-"): continue
        p = pathlib.Path(dp) / name
        try: st = p.stat()
        except OSError: continue
        size, mtime = st.st_size, int(st.st_mtime)
        rel = str(p.relative_to(BASE))
        sha = b3 = src = None
        # exact cache hit
        ent = cache.get((str(p), size, mtime)) or cache.get((rel, size, mtime))
        # manifests stored path-only with size=-1: accept if size/mtime unknown there
        if ent is None:
            ent = next((v for (cp, csz, cmt), v in cache.items() if cp in (str(p), rel) and csz == -1), None)
        if ent and (ent["sha256"] or ent["blake3"]):
            sha, b3, src = ent.get("sha256"), ent.get("blake3"), ent.get("src")
            # fill the missing algorithm by hashing if file is modest and algo available
            if (not b3) and HAVE_B3 and size <= 64*1024*1024:
                t0 = time.time()
                hb = blake3.blake3()
                with open(p, "rb") as f:
                    for ch in iter(lambda: f.read(1<<20), b""): hb.update(ch)
                b3 = hb.hexdigest(); hash_seconds += time.time()-t0; n_miss_hash += 1
            n_adopt += 1
        elif size <= MAX_FILE:
            try:
                t0 = time.time()
                h_s = hashlib.sha256(); h_b = blake3.blake3() if HAVE_B3 else None
                with open(p, "rb") as f:
                    for ch in iter(lambda: f.read(1<<20), b""):
                        h_s.update(ch)
                        if h_b: h_b.update(ch)
                sha = h_s.hexdigest(); b3 = h_b.hexdigest() if h_b else None
                hash_seconds += time.time()-t0; n_fresh += 1
                src = "fresh"
            except OSError:
                src = "unreadable"
        else:
            src = "oversize-not-hashed"
        rows.append({"path": rel, "abs": str(p), "bytes": size, "mtime": mtime,
                     "sha256": sha, "blake3": b3, "hash_src": src})
print(f"pass1: adopted {n_adopt} | fresh-hashed {n_fresh} | partial-fill {n_miss_hash} | hash time {hash_seconds:.1f}s")

# ---------- Pass 2: pod join + orphans ----------
xwalk = {}
n_pods = 0
for pdb in cell_candidates:
    if any(s in str(pdb) for s in SKIP_DIRS): continue
    try:
        c = sqlite3.connect(f"file:{pdb}?mode=ro", uri=True, timeout=3)
        for t in [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]:
            try: cols = [r[1] for r in c.execute(f"PRAGMA table_info('{t}')")]
            except sqlite3.Error: continue
            hc = next((k for k in ("blake3","sha256") if k in cols), None)
            if not hc: continue
            ic = next((k for k in ("tid","tidbit_id","id","cell_id") if k in cols), "rowid")
            try:
                for h, tid in c.execute(f"SELECT {hc}, {ic} FROM '{t}'"):
                    if isinstance(h, str) and len(h) >= 16:
                        key = h if hc == "blake3" else "s:" + h
                        xwalk.setdefault(key, []).append((str(pdb), str(tid), t))
            except sqlite3.Error: continue
        c.close(); n_pods += 1
    except sqlite3.Error: continue

annotated = []
n_ref = 0
for r in rows:
    refs = []
    if r["blake3"]: refs += xwalk.get(r["blake3"], [])
    if r["sha256"]: refs += xwalk.get("s:" + r["sha256"], [])
    if refs: n_ref += 1
    annotated.append({**r, "pod_refs": refs[:5], "pod_ref_count": len(refs)})

orphans = [r["path"] for r in annotated if r["pod_ref_count"] == 0 and r["sha256"]]
ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
(OUT/"tree_hashed.txt").write_text("".join(
    f"{(r['blake3'] or ('s:'+r['sha256'] if r['sha256'] else '-')):<66} {r['bytes']:>12} {r['path']}\n" for r in annotated))
(OUT/"crosswalk_annotated.json").write_text(json.dumps(annotated, indent=1))
(OUT/"orphans.txt").write_text("\n".join(orphans) + ("\n" if orphans else ""))

meta = {"schema":"tree_crosswalk_v2","ts":ts,"base":str(BASE),"files":len(rows),
        "adopted":n_adopt,"fresh":n_fresh,"hash_seconds":round(hash_seconds,1),
        "pods_scanned":n_pods,"cells_indexed":len(xwalk),
        "files_with_pod_refs":n_ref,"orphans":len(orphans),"blake3":HAVE_B3,
        "outputs":{"tree":str(OUT/"tree_hashed.txt"),"crosswalk":str(OUT/"crosswalk_annotated.json"),"orphans":str(OUT/"orphans.txt")}}
(pathlib.Path(os.environ["RECEIPTS"])/f"tree_crosswalk_{ts}.json").write_text(json.dumps(meta, indent=1))
print(json.dumps(meta, indent=1))
print("\nTop orphans by size:")
for r in sorted((r for r in annotated if r["pod_ref_count"]==0 and r["sha256"]), key=lambda r:-r["bytes"])[:15]:
    print(f"  {r['bytes']/1e6:9.1f}MB  {r['path']}")
print("\nAdoption sources breakdown:")
srcs = {}
for r in annotated:
    if r["hash_src"] and r["hash_src"] != "fresh":
        k = r["hash_src"].split(":")[0]
        srcs[k] = srcs.get(k,0)+1
print(json.dumps(srcs, indent=1))
PY

export BASE OUT RECEIPTS
echo "[crosswalk v2] base=$BASE out=$OUT"
time python3 "$OUT/driver.py"
rm -f "$OUT/driver.py"
echo "outputs in: $OUT"
