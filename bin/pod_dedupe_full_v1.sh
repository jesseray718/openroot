#!/usr/bin/env bash
# pod_dedupe_full_v1.sh — full-sha256 dedupe of pod DB files from pod_inventory.json
# Keeps a canonical copy per hash-family (prefers shortest path, live dirs over backups);
# quarantines the rest on --execute. Dry-run default. Nothing deleted.
set -u
INV="${1:-$HOME/openroot/workareas/pod_inventory.json}"
QUAR="$HOME/quarantine/pod_dedupe_$(date -u +%Y%m%dT%H%M%SZ)"
RECEIPTS="$HOME/openroot/receipts"
MODE="dry"
for a in "$@"; do [ "$a" = "--execute" ] && MODE="execute"; done
mkdir -p "$QUAR" "$RECEIPTS"
LOG="$RECEIPTS/pod_dedupe_$(date -u +%Y%m%dT%H%M%SZ).log"

cat > "$QUAR.driver.py" <<'PY'
#!/usr/bin/env python3
import hashlib, json, os, pathlib, shutil, time
INV = pathlib.Path(os.environ["INV"])
QUAR = pathlib.Path(os.environ["QUAR"])
MODE = os.environ.get("MODE", "dry")
PREFER = ("backup", "clone", "copy", "scratch", "rebuild", "test", "fixture", "checkpoint", "oldmain", "exp_", "run_", "preserved", "readme-", "phone-cli", "publish-worktrees", "integration-worktrees", "labs/", "hardening-", "specialist-lab")

inv = json.loads(INV.read_text())
files = [pathlib.Path(r["path"]) for r in inv if pathlib.Path(r["path"]).is_file()]
print(f"inventory rows -> {len(files)} existing files; hashing full content...")

groups = {}
for i, p in enumerate(files, 1):
    h = hashlib.sha256()
    try:
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        continue
    groups.setdefault(h.hexdigest(), []).append(p)
    if i % 40 == 0: print(f"  {i}/{len(files)}...", flush=True)

fams = {h: ps for h, ps in groups.items() if len(ps) > 1}
extra = sum(len(ps) - 1 for ps in fams.values())
gb = lambda n: f"{n/1e9:.2f}GB" if n > 1e8 else f"{n/1e6:.1f}MB"

plan = []
for h, ps in fams.items():
    # canonical = fewest "junk" keywords in path, then shortest path
    def junk(p): return sum(k in str(p).lower() for k in PREFER)
    ps = sorted(ps, key=lambda p: (junk(p), len(str(p))))
    keep = ps[0]
    for extra_p in ps[1:]:
        plan.append({"keep": str(keep), "move": str(extra_p), "sha256": h[:16],
                      "bytes": extra_p.stat().st_size})

tot = sum(d["bytes"] for d in plan)
print(f"families: {len(fams)} | extra copies: {len(plan)} | reclaimable: {gb(tot)}")
for d in sorted(plan, key=lambda x: -x["bytes"])[:30]:
    print(f"  KEEP {pathlib.Path(d['keep']).name}")
    print(f"   DUP  {gb(d['bytes'])}  {d['move']}")

out = {"schema": "pod_dedupe_full_v1", "ts_utc": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
       "mode": MODE, "families": len(fams), "extras": len(plan), "reclaimable_bytes": tot, "plan": plan}
rp = pathlib.Path(os.environ["RECEIPTS"]) / f"pod_dedupe_{out['ts_utc']}.json"
rp.write_text(json.dumps(out, indent=1, sort_keys=True))
print("receipt:", rp)

if MODE == "execute":
    manifest = []
    for d in plan:
        src = pathlib.Path(d["move"])
        dst = QUAR / src.parent.name + "__" if False else QUAR / (src.parent.name + "__" + src.name)
        i = 0
        while dst.exists(): i += 1; dst = QUAR / (dst.name + f".{i}")
        shutil.move(str(src), str(dst))
        manifest.append({"moved_from": str(src), "moved_to": str(dst), "dup_of": d["keep"], "sha256": d["sha256"]})
    (QUAR / "QUARANTINE_MANIFEST.json").write_text(json.dumps(manifest, indent=1))
    print(f"EXECUTED: {len(manifest)} files -> {QUAR} (restore via manifest)")
else:
    print(f"DRY RUN: {len(plan)} would move to {QUAR}")
    print("NEXT STEP: review receipt, re-run with <inventory> --execute")
PY

export INV QUAR RECEIPTS MODE
echo "[$MODE] inventory=$INV"
python3 "$QUAR.driver.py" 2>&1 | tee "$LOG"
rm -f "$QUAR.driver.py"
echo "log: $LOG"
