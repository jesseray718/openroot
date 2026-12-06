#!/usr/bin/env bash
# dossier_hash_diag_v1.sh — find WHY recorded dossier hash != recomputed hash.
# Runs on optiplex3060. Read-only: writes only to a workarea. MODE=dry default just reports targets.
# Strategy: (1) locate every hash-record/recompute site, (2) brute-test serialization
# variants against the recorded hash to identify the exact byte mismatch.
set -euo pipefail

MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
WORKAREA="$OPENROOT/workareas/dosshashdiag-$STAMP"
mkdir -p "$WORKAREA"

echo "[diagnostic $STAMP] MODE=$MODE OPENROOT=$OPENROOT"
echo "WORKAREA=$WORKAREA"

# ---- Step 1: find every place a dossier hash is recorded or recomputed ----
echo "--- hash sites (grep) ---"
grep -rn "dossier_hash" "$OPENROOT/bin" "$OPENROOT/lib" 2>/dev/null \
  | grep -v ".pyc" | tee "$WORKAREA/hash_sites.txt" || echo "(none found in bin/lib)"
grep -rn "exact_match_with_recorded" "$OPENROOT" --include="*.py" 2>/dev/null \
  | head -5 >> "$WORKAREA/hash_sites.txt" || true

# ---- Step 2: locate the most recent dossier artifact + its recorded hash ----
CANDIDATES=$(ls -1t "$OPENROOT"/workareas/*/sample_dossier.json "$OPENROOT"/corpus/dossiers/*.json 2>/dev/null | head -5 || true)
DOSSIER=""
for c in $CANDIDATES; do DOSSIER="$c"; break; done
if [ -z "$DOSSIER" ]; then
  echo "FATAL: no dossier artifact found under $OPENROOT workareas/ or corpus/dossiers/"
  echo "Paste this output back to Lumo so we can retarget the probe."
  exit 1
fi
echo "TARGET_DOSSIER=$DOSSIER"
cp "$DOSSIER" "$WORKAREA/sample_copy.json"

RECORDED=$(python3 - "$DOSSIER" <<'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
def hunt(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if "hash" in k.lower() and isinstance(v, str) and len(v) >= 16:
                print(f"{path}.{k}={v}")
            hunt(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o[:50]): hunt(v, f"{path}[{i}]")
hunt(d)
PYEOF
) || true
echo "--- recorded hashes inside artifact ---"
echo "$RECORDED" | tee "$WORKAREA/recorded_hashes.txt"

# ---- Step 3: brute-test serialization variants against each recorded hash ----
# We re-serialize the dossier payload under every common canonicalization and
# report which variant reproduces the recorded digest (sha256 + blake2b-256).
python3 - "$DOSSIER" "$WORKAREA" <<'PYEOF'
import json, sys, hashlib, itertools, pathlib

dos_path, wa = sys.argv[1], pathlib.Path(sys.argv[2])
d = json.load(open(dos_path))

# Candidate payload fields: sometimes the hash covers the whole doc, sometimes
# just the dossier body/text. Collect candidates.
payload_keys = [
    ("FULL_DOC", d),
    ("DOC_MINUS_META", {k: v for k, v in d.items() if "hash" not in k.lower()}),
]
if isinstance(d.get("dossier"), dict): payload_keys.append(("dossier_body", d["dossier"]))
if isinstance(d.get("sections"), dict): payload_keys.append(("sections", d["sections"]))
for sk in ("dossier_text", "text", "content", "summary"):
    if isinstance(d.get(sk), str): payload_keys.append((f"field:{sk}", d[sk]))

serializers = {
    "json_compact_sort":        lambda o: json.dumps(o, sort_keys=True, separators=(",", ":")),
    "json_compact_no_sort":     lambda o: json.dumps(o, separators=(",", ":")),
    "json_spaced_sort":         lambda o: json.dumps(o, sort_keys=True),
    "json_spaced_no_sort":      lambda o: json.dumps(o),
    "json_indent2_sort":         lambda o: json.dumps(o, sort_keys=True, indent=2),
    "json_indent4_sort":         lambda o: json.dumps(o, sort_keys=True, indent=4),
    "ensure_ascii_compact":      lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True),
    "ensure_ascii_false":        lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
}

# Raw bytes as stored on disk, if a serializer should have hashed the file itself.
raw = open(dos_path, "rb").read()
raw_variants = {"raw_file_bytes": raw, "raw_file_stripped": raw.strip(), "raw_file_utf8_strip_nl": raw.replace(b"\n", b"")}

targets = []
for line in (wa/"recorded_hashes.txt").read_text().splitlines():
    if "=" in line:
        k, v = line.split("=", 1)
        targets.append((k.strip("."), v.strip()))

report = []
for tname, thash in targets:
    hits = []
    for pname, payload in payload_keys:
        for sname, ser in serializers.items():
            try: blob = ser(payload).encode()
            except Exception: continue
            for alg, fn in (("sha256", hashlib.sha256), ("blake2b256", lambda b: hashlib.blake2b(b, digest_size=32))):
                if fn(blob).hexdigest() == thash: hits.append(f"MATCH {pname}/{sname}/{alg}")
    for rname, blob in raw_variants.items():
        for alg, fn in (("sha256", hashlib.sha256), ("blake2b256", lambda b: hashlib.blake2b(b, digest_size=32))):
            if fn(blob).hexdigest() == thash: hits.append(f"MATCH {rname}/{alg}")
    status = "; ".join(hits) if hits else "NO VARIANT MATCHES"
    report.append(f"target {tname}={thash[:16]}... -> {status}")

(wa/"variant_report.txt").write_text("\n".join(report) + "\n")
print("\n".join(report))
nomatch = sum(1 for r in report if "NO VARIANT" in r)
print(f"\nSUMMARY: {len(report)} recorded hashes tested, {len(report)-nomatch} explained, {nomatch} unexplained")

# Step 4 prep: if nothing matched, the recorded hash was computed over bytes we
# cannot reconstruct -> dump the diff-ready canonical form for manual inspection.
if nomatch == len(report) and report:
    canon = json.dumps(d, sort_keys=True, separators=(",", ":"))
    (wa/"canonical_form.json").write_text(canon)
    print(f"WROTE {wa}/canonical_form.json — record-time bytes differ from all standard forms.")
    print("NEXT: grep hash_sites.txt for where the hash is COMPUTED at record time, paste that function back to Lumo.")
PYEOF

# ---- Step 4: dump the record-time hash computation source for manual review ----
echo "--- record-time hash functions (for review) ---"
while IFS=: read -r f l; do
  echo "== $f : $l =="
  sed -n "$((l-6)),$((l+8))p" "$f" 2>/dev/null
done < <(cut -d: -f1,2 "$WORKAREA/hash_sites.txt" | sort -u) | tee "$WORKAREA/hash_context.txt"

echo "DONE. Workarea: $WORKAREA — paste variant_report.txt and hash_context.txt back to Lumo."
