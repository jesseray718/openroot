#!/usr/bin/env bash
set -euo pipefail
ROOT=/home/jesse/openroot
RUN=$ROOT/workareas/stage1-analytics-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$RUN"
RECEIPT=$ROOT/receipts/stage0/stage0_dedupe_valid_20261130T052844Z.json
[ -s "$RECEIPT" ] || { echo "valid stage0 receipt missing"; exit 1; }

python3 - "$RECEIPT" "$RUN" << 'PYEOF'
import json, sys, collections, os, time
receipt, run = sys.argv[1], sys.argv[2]
d = json.load(open(receipt))
A, B = d["root_a"], d["root_b"]
cm = d["canonical_map"]
print(f"[analytics] clusters={d['cluster_count']} dup_paths={d['duplicate_paths']}")
print(f"[analytics] A={d['file_count_a']} files ({A})  B={d['file_count_b']} files ({B})")

# 1. direction
pair = collections.Counter()
for alias in cm:
    pair[(alias.split(":",1)[0], cm[alias].split(":",1)[0])] += 1
print("\n[1] duplicate direction:")
for (s,t), n in pair.most_common():
    print(f"    {s:>8} -> {t:<8} : {n:6d}")

# 2. extensions
ext = collections.Counter()
for alias in cm:
    e = os.path.splitext(alias.split(":",1)[1])[1].lower() or "(none)"
    ext[e] += 1
print("\n[2] top 20 extensions among duplicate paths:")
for e, n in ext.most_common(20):
    print(f"    {e:<10} : {n:6d}")

# 3. hotspots
hot = collections.Counter()
for alias in cm:
    parts = alias.split(":",1)[1].lstrip("/").split("/")
    hot["/" + "/".join(parts[:3])] += 1
print("\n[3] top 25 directory hotspots (depth-3):")
for k, n in hot.most_common(25):
    print(f"    {n:6d}  {k[:95]}")

# 4. junk signatures
JUNK = (".ollama","node_modules","__pycache__",".cache",".git/","dist_upload",
        "do_not_upload",".bak",".tmp","tmp_transfer","syncthing",".thumbnails",
        "android/media","backup","archive_duplicates","consolidation-backups")
junk = sum(1 for a in cm if any(j in a.lower() for j in JUNK))
print(f"\n[4] junk-signature aliases: {junk} / {len(cm)} ({100*junk/max(1,len(cm)):.1f}%)")

# 5. BYTE-WASTE: re-hash only clusters too big for the cap? No - measure via disk.
#    Sample strategy: take up to 400 non-junk clusters, stat their real sizes
#    on disk where they exist, extrapolate per-class, label as estimate_sampled.
import random
random.seed(7)
nonjunk = [a for a in cm if not any(j in a.lower() for j in JUNK)]
sample = random.sample(nonjunk, min(400, len(nonjunk)))
tot, miss = 0, 0
per_ext = collections.Counter()
for alias in sample:
    site, p = alias.split(":",1)
    root = A if site.startswith(("optiplex","a")) else A
    full = os.path.join(A, p.lstrip("/"))
    if not os.path.exists(full):
        full = os.path.join(B, p.lstrip("/"))
    if os.path.exists(full):
        try: sz = os.path.getsize(full)
        except OSError: miss += 1; continue
        tot += sz
        e = os.path.splitext(p)[1].lower() or "(none)"
        per_ext[e] += sz
    else:
        miss += 1
avg = tot / max(1, len(sample) - miss)
est_total_gb = avg * len(nonjunk) / 1e9
print(f"\n[5] BYTE-WASTE ESTIMATE (basis: estimate_sampled, n={len(sample)-miss}/{len(sample)})")
print(f"    sampled bytes={tot/1e6:.1f} MB, avg={avg/1024:.1f} KB/file, misses(on-disk)={miss}")
print(f"    extrapolated reclaimable: ~{est_total_gb:.2f} GB across {len(nonjunk)} non-junk alias paths")
print(f"    biggest sampled classes by bytes:")
for e, sz in per_ext.most_common(8):
    print(f"      {e:<10} ~{sz/1e6:.1f} MB in sample")

# 6. ACTIONS (decision buckets, not actions yet)
buckets = collections.Counter()
for alias in cm:
    if any(j in alias.lower() for j in JUNK):
        buckets["auto-junk (safe to never-propagate)"] += 1
    elif alias.split(":",1)[0] != cm[alias].split(":",1)[0]:
        buckets["cross-site mirror (choose canonical, keep other as pointer)"] += 1
    else:
        buckets["same-site copy (true duplicate, human review)"] += 1
print("\n[6] DECISION BUCKETS (nothing moved):")
for k, n in buckets.most_common():
    print(f"    {n:6d}  {k}")

# receipt
out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "basis": "measured_counts+estimate_sampled_bytes",
       "clusters": d["cluster_count"], "dup_paths": d["duplicate_paths"],
       "direction": {f"{s}->{t}": n for (s,t),n in pair.most_common()},
       "junk_aliases": junk, "nonjunk_aliases": len(nonjunk),
       "byte_estimate_sample": {"n": len(sample), "bytes": tot, "misses": miss,
                                "extrapolated_GB_nonjunk": round(est_total_gb, 2)},
       "buckets": dict(buckets)}
rp = f"{run}/stage1_analytics.json"
json.dump(out, open(rp, "w"), indent=2, sort_keys=True)
print(f"\n[receipt] {rp}")
print("[NOTE] record-only: nothing moved, nothing deleted. Next stage only after review.")
PYEOF

echo "- $(date -u +%Y-%m-%dT%H:%M:%SZ) STAGE1 ANALYTICS over stage0 clusters: record-only breakdown, receipt in $RUN" | tee -a "$ROOT/WORK_LOG.md"
