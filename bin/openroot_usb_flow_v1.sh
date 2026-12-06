#!/usr/bin/env bash
# openroot_usb_flow_v1.sh - find the USB's old manifests, import only what the OptiPlex lacks, dedupe against the
# whole system, and back up the SHAREABLE CORE (committed git content only) to the stick. Never deletes anything,
# never writes to the stick except the backup stage, never modifies the source repo.
#
#   bash openroot_usb_flow_v1.sh discover                 # read-only: identify the SanDisk, list manifests + old imports
#   USB=/mnt/sdb1 bash openroot_usb_flow_v1.sh dedupe     # read-only: which USB files already exist on this system (sha256-proven)
#   USB=/mnt/sdb1 MODE=live bash openroot_usb_flow_v1.sh import   # copy ONLY the files the system lacks (IMPORT_ALL=1 copies everything)
#   USB=/mnt/sdb1 MODE=live bash openroot_usb_flow_v1.sh backup   # bundle + tarball of committed main, manifest, verify
#   USB=/mnt/sdb1 bash openroot_usb_flow_v1.sh all        # discover, dedupe, import, backup (dry unless MODE=live)
# Env: USB MODE(dry|live) SYS_ROOTS(default $HOME) IMPORT_ROOT RUNS RUN LABEL REPO BRANCH IMPORT_ALL
set -uo pipefail
STAGE="${1:-}"
MODE="${MODE:-dry}"
case "$MODE" in dry|live) ;; *) echo "FATAL: MODE must be dry or live"; exit 2;; esac
TS=$(date -u +%Y%m%dT%H%M%SZ)
USB="${USB:-}"
SYS_ROOTS="${SYS_ROOTS:-$HOME}"
IMPORT_ROOT="${IMPORT_ROOT:-$HOME/usb_incoming}"
RUNS="${RUNS:-$HOME/usb_flow}"
REPO="${REPO:-$HOME/github/openroot}"
BRANCH="${BRANCH:-main}"
IMPORT_ALL="${IMPORT_ALL:-0}"
SECRET_RE='ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----'

usb_mounts() { findmnt -rno TARGET,FSTYPE 2>/dev/null | awk '$1 ~ /^\/(mnt|media|run\/media)/ && $2 !~ /^(tmpfs|squashfs|overlay)$/ {print $1}'; }
need_usb() {
  if [ -z "$USB" ]; then
    mapfile -t M < <(usb_mounts)
    if [ "${#M[@]}" -eq 1 ]; then USB="${M[0]}"; else echo "FATAL: set USB=/mount/path (mounted candidates: ${M[*]:-none})"; exit 2; fi
  fi
  [ -d "$USB" ] || { echo "FATAL: $USB is not a directory"; exit 2; }
  mountpoint -q "$USB" 2>/dev/null || echo "WARN: $USB is not a mount point"
  USB=$(cd "$USB" && pwd)
  echo "USB=$USB MODE=$MODE"
}
latest_run() { if [ -n "${RUN:-}" ]; then echo "$RUN"; elif [ -f "$RUNS/latest" ]; then cat "$RUNS/latest"; fi; }

discover() {
  echo "== 1. block devices (look for the SanDisk by VENDOR/MODEL)"
  if command -v lsblk >/dev/null 2>&1; then lsblk -o NAME,VENDOR,MODEL,SIZE,FSTYPE,LABEL,TRAN,MOUNTPOINT 2>/dev/null | grep -Ev 'loop|squashfs' ; else echo "(lsblk not available)"; fi
  echo; echo "== 2. USB-looking mounts"; usb_mounts
  echo; echo "== 3. manifest-like files on mounts (depth<=4, newest first)"
  local roots; roots=$( [ -n "$USB" ] && echo "$USB" || usb_mounts )
  for m in $roots; do
    echo "-- $m"
    find "$m" -maxdepth 4 -type f \( -iname 'MANIFEST*' -o -iname '*manifest*.json' -o -iname '*.sha256' -o -iname 'hash_manifest*' -o -iname '*sha256sum*' \) -printf '%TY-%Tm-%Td %TH:%TM %10s  %p\n' 2>/dev/null | sort -r | head -30
  done
  echo; echo "== 4. SanDisk / usb named paths under home (depth<=3)"
  find "$HOME" -maxdepth 3 \( -iname '*sandisk*' -o -iname 'usb*' \) -not -path '*/.cache/*' 2>/dev/null | head -20
  echo; echo "== 5. manifest-like files under home (depth<=3)"
  find "$HOME" -maxdepth 3 -type f \( -iname 'MANIFEST*' -o -iname '*manifest*.json' -o -iname 'hash_manifest*' -o -iname '*usb*manifest*' \) -not -path '*/.cache/*' -not -path '*/node_modules/*' -printf '%TY-%Tm-%Td %10s  %p\n' 2>/dev/null | sort -r | head -30
  echo; echo "== 6. earlier import folders"
  for d in "$HOME/usb-recovery" "$HOME/usb_migration" "$HOME/usb_incoming" "$HOME/openroot-backup"; do
    [ -d "$d" ] && echo "$d : $(ls -A "$d" 2>/dev/null | wc -l) top-level entries, modified $(stat -c %y "$d" | cut -c1-16)"
  done
  return 0
}

dedupe() {
  need_usb
  RUN="$RUNS/$TS"; mkdir -p "$RUN" || exit 2
  export USB RUN SYS_ROOTS
  python3 - <<'PYEOF'
import os, sys, hashlib, collections, stat
usb = os.path.abspath(os.environ["USB"]); out = os.environ["RUN"]; roots = os.environ["SYS_ROOTS"].split()
SKIP_USB = {"System Volume Information", "$RECYCLE.BIN", ".Trash-1000", ".Spotlight-V100", "lost+found"}
SKIP_ROOT = {"proc", "sys", "dev", "run", "snap", "tmp"}
def human(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB": return f"{n:.1f}{u}" if u != "B" else f"{n}B"
        n /= 1024
def sha(p, limit=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        if limit is None:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        else: h.update(f.read(limit))
    return h.hexdigest()
usb_files = []; zero = 0
for dp, dn, fn in os.walk(usb):
    dn[:] = [d for d in dn if d not in SKIP_USB]
    for f in fn:
        p = os.path.join(dp, f)
        if os.path.islink(p) or not os.path.isfile(p): continue
        sz = os.path.getsize(p)
        if sz == 0: zero += 1; continue
        usb_files.append((os.path.relpath(p, usb), sz))
sizes = {s for _, s in usb_files}
print(f"usb files={len(usb_files)} (zero-byte skipped={zero}) total={human(sum(s for _, s in usb_files))}", flush=True)
by_size = collections.defaultdict(list); seen = 0
for root in roots:
    root = os.path.abspath(root)
    for dp, dn, fn in os.walk(root):
        keep = []
        for d in dn:
            full = os.path.join(dp, d)
            if dp == "/" and d in SKIP_ROOT: continue
            if d == ".cache": continue
            if full == usb or full.startswith(usb + os.sep): continue
            if os.path.ismount(full) and full != root: continue
            keep.append(d)
        dn[:] = keep
        for f in fn:
            p = os.path.join(dp, f); seen += 1
            if seen % 500000 == 0: print(f"  scanned {seen} system files...", file=sys.stderr, flush=True)
            try:
                st = os.lstat(p)
                if stat.S_ISREG(st.st_mode) and st.st_size in sizes: by_size[st.st_size].append(p)
            except OSError: pass
print(f"system files scanned={seen}; size-matching candidates={sum(len(v) for v in by_size.values())}", flush=True)
qc = {}; fc = {}
def quick(p, sz):
    if p not in qc: qc[p] = sha(p, 65536) if sz > 65536 else sha(p)
    return qc[p]
def full(p):
    if p not in fc: fc[p] = sha(p)
    return fc[p]
dups = []; uniq = []; bad = []
for rel, sz in sorted(usb_files):
    up = os.path.join(usb, rel); cands = by_size.get(sz)
    try:
        if not cands: uniq.append((rel, sz)); continue
        qu = quick(up, sz); match = None
        cs = []
        for c in cands:
            try:
                if quick(c, sz) == qu: cs.append(c)
            except OSError: pass
        if cs:
            fu = full(up)
            for c in cs:
                try:
                    if full(c) == fu: match = (fu, c); break
                except OSError: pass
        if match: dups.append((rel, sz, match[0], match[1]))
        else: uniq.append((rel, sz))
    except OSError as e: bad.append((rel, sz))
with open(os.path.join(out, "usb_dups.tsv"), "w", errors="surrogateescape") as f:
    for r in dups: f.write("\t".join(map(str, r)) + "\n")
with open(os.path.join(out, "usb_unique.tsv"), "w", errors="surrogateescape") as f:
    for r in uniq: f.write(f"{r[0]}\t{r[1]}\n")
with open(os.path.join(out, "usb_unreadable.tsv"), "w", errors="surrogateescape") as f:
    for r in bad: f.write(f"{r[0]}\t{r[1]}\n")
db = sum(r[1] for r in dups); ub = sum(r[1] for r in uniq)
print(f"ALREADY ON SYSTEM (sha256-proven): {len(dups)} files, {human(db)}")
print(f"ONLY ON THE STICK:                 {len(uniq)} files, {human(ub)}")
print(f"UNREADABLE:                        {len(bad)} files")
top = collections.Counter()
for rel, sz in uniq: top[rel.split(os.sep)[0]] += sz
for k, v in top.most_common(8): print(f"   unique {human(v):>9}  {k}")
open(os.path.join(os.path.dirname(out), "latest"), "w").write(out + "\n")
print(f"run dir: {out}")
PYEOF
}

import_stage() {
  need_usb
  local R; R=$(latest_run)
  [ -n "$R" ] && [ -f "$R/usb_unique.tsv" ] || { echo "FATAL: no dedupe run found; run the dedupe stage first (or set RUN=)"; exit 2; }
  LABEL="${LABEL:-$(basename "$USB" | tr -c 'A-Za-z0-9._\n-' '_')}"
  export USB RUN="$R" IMPORT_ROOT LABEL MODE IMPORT_ALL
  python3 - <<'PYEOF'
import os, sys, hashlib, shutil
usb = os.environ["USB"]; run = os.environ["RUN"]; mode = os.environ["MODE"]
dest = os.path.join(os.environ["IMPORT_ROOT"], os.environ["LABEL"], os.path.basename(run.rstrip("/")))
def human(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB": return f"{n:.1f}{u}" if u != "B" else f"{n}B"
        n /= 1024
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(run, "usb_unique.tsv"), errors="surrogateescape") if l.strip()]
if os.environ.get("IMPORT_ALL") == "1":
    rows += [l.rstrip("\n").split("\t")[:2] for l in open(os.path.join(run, "usb_dups.tsv"), errors="surrogateescape") if l.strip()]
rows = [(r[0], int(r[1])) for r in rows]
tot = sum(s for _, s in rows)
probe = dest
while not os.path.exists(probe): probe = os.path.dirname(probe) or "/"
free = shutil.disk_usage(probe).free
print(f"import plan: {len(rows)} files, {human(tot)} -> {dest}   (free there: {human(free)}, IMPORT_ALL={os.environ.get('IMPORT_ALL')})")
if tot * 1.05 + (1 << 28) > free: print("FATAL: not enough free space (need size+5%+256MB)"); sys.exit(3)
if mode != "live": print("DRY: nothing copied. Re-run with MODE=live."); sys.exit(0)
os.makedirs(dest, exist_ok=True)
done = skipped = conflict = failed = 0; manifest = []
for rel, sz in rows:
    src = os.path.join(usb, rel); dst = os.path.join(dest, rel)
    try:
        if os.path.exists(dst):
            if os.path.getsize(dst) == sz and sha(dst) == sha(src): manifest.append((sha(dst), rel)); skipped += 1
            else: conflict += 1
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + ".part"; h = hashlib.sha256()
        with open(src, "rb") as fi, open(tmp, "wb") as fo:
            for b in iter(lambda: fi.read(1 << 20), b""): h.update(b); fo.write(b)
            fo.flush(); os.fsync(fo.fileno())
        d = h.hexdigest()
        if sha(tmp) != d: os.remove(tmp); failed += 1; continue
        shutil.copystat(src, tmp); os.rename(tmp, dst); manifest.append((d, rel)); done += 1
    except OSError: failed += 1
with open(os.path.join(dest, "MANIFEST.sha256"), "w", errors="surrogateescape") as f:
    for d, rel in sorted(manifest, key=lambda x: x[1]): f.write(f"{d}  {rel}\n")
print(f"RECEIPT copied={done} already_present={skipped} conflicts={conflict} failed={failed} dest={dest}")
print(f"verify later with: cd '{dest}' && sha256sum -c MANIFEST.sha256 --quiet")
sys.exit(1 if (failed or conflict) else 0)
PYEOF
}

backup_stage() {
  need_usb
  [ -d "$REPO/.git" ] || { echo "FATAL: $REPO is not a git repo"; exit 2; }
  git -C "$REPO" rev-parse --verify -q "$BRANCH" >/dev/null || { echo "FATAL: branch $BRANCH not found in $REPO"; exit 2; }
  local HEADSHA SHORT DEST NEED AVAIL
  HEADSHA=$(git -C "$REPO" rev-parse "$BRANCH"); SHORT=${HEADSHA:0:8}
  echo "shareable core = committed content of $BRANCH @ $SHORT ($(git -C "$REPO" log -1 --format=%s "$BRANCH" | cut -c1-70))"
  if git -C "$REPO" grep -qIE "$SECRET_RE" "$BRANCH" -- 2>/dev/null; then
    echo "FATAL: secret-looking string found in tracked files of $BRANCH; not copying to removable media"; echo "files:"; git -C "$REPO" grep -lIE "$SECRET_RE" "$BRANCH" -- | head -5; exit 4
  fi
  NEED=$(( $(du -sk "$REPO/.git" | cut -f1) * 2 + 51200 )); AVAIL=$(df -Pk "$USB" | awk 'NR==2{print $4}')
  DEST="$USB/openroot-shareable-core/$TS"
  echo "plan: $DEST/{openroot-$SHORT.bundle, openroot-$SHORT-tracked.tar.gz, MANIFEST.sha256, PROVENANCE.txt, RESTORE.txt}  need~${NEED}KB avail=${AVAIL}KB"
  [ "$AVAIL" -gt "$NEED" ] || { echo "FATAL: not enough free space on the stick"; exit 3; }
  [ "$MODE" = live ] || { echo "DRY: nothing written. Re-run with MODE=live."; return 0; }
  mkdir -p "$DEST.partial" || exit 2
  git -C "$REPO" bundle create "$DEST.partial/openroot-$SHORT.bundle" "$BRANCH" --tags >/dev/null 2>&1 || { echo "FATAL: bundle failed"; exit 2; }
  git -C "$REPO" archive --format=tar.gz --prefix="openroot-$SHORT/" -o "$DEST.partial/openroot-$SHORT-tracked.tar.gz" "$BRANCH" || { echo "FATAL: archive failed"; exit 2; }
  { echo "commit=$HEADSHA"; echo "branch=$BRANCH"; echo "created_utc=$TS"; echo "host=$(uname -n)"; echo "origin=$(git -C "$REPO" remote get-url origin 2>/dev/null || echo none)"
    echo "contents=committed files only (no pods, models, backups, ledgers payloads, untracked or ignored files)"; } > "$DEST.partial/PROVENANCE.txt"
  { echo "Restore full history:  git clone -b $BRANCH openroot-$SHORT.bundle openroot"
    echo "Restore a clean tree:  tar -xzf openroot-$SHORT-tracked.tar.gz"
    echo "Verify integrity:      sha256sum -c MANIFEST.sha256 --quiet"; } > "$DEST.partial/RESTORE.txt"
  ( cd "$DEST.partial" && sha256sum openroot-"$SHORT".bundle openroot-"$SHORT"-tracked.tar.gz PROVENANCE.txt RESTORE.txt > MANIFEST.sha256 )
  sync; mv "$DEST.partial" "$DEST" || exit 2; sync
  ( cd "$DEST" && sha256sum -c MANIFEST.sha256 --quiet ) && echo "HASHES OK on the stick" || { echo "FATAL: hash mismatch on stick"; exit 5; }
  git -C "$REPO" bundle verify "$DEST/openroot-$SHORT.bundle" >/dev/null 2>&1 && echo "BUNDLE OK" || { echo "FATAL: bundle verify failed"; exit 5; }
  echo "RECEIPT shareable core $SHORT backed up to $DEST ($(du -sh "$DEST" | cut -f1)); eject safely: sync && udisksctl unmount -b <device>"
}

case "$STAGE" in
  discover) discover ;;
  dedupe) dedupe ;;
  import) import_stage ;;
  backup) backup_stage ;;
  all) discover; echo; echo "######## DEDUPE"; dedupe; echo; echo "######## IMPORT"; import_stage; echo; echo "######## BACKUP"; backup_stage ;;
  *) echo "usage: [USB=/mnt/x] [MODE=live] bash $0 discover|dedupe|import|backup|all"; exit 2 ;;
esac
