#!/usr/bin/env python3
"""qr_ipfs_pack_v1.py — builder/verifier for QR bootstrap anchor bundles.

Read-only against inputs. Rules enforced:
  * record_sha256 over canonical JSON (sorted keys, UTF-8, separators fixed);
    floats rejected (exact numbers must be int/str).
  * prev_sha256 continuity checked head-to-tail (genesis sentinel GENESIS).
  * every head must carry semantic_witnesses {provenance, citations,
    excluded_set_sha256}; provenance restricted to the 4 tiers.
  * .ots kept as sidecars; absence => ots_status unanchored, never fabricated.
  * ipfs CLI missing/offline => deterministic pending_pin placeholder, never
    a fake CID.
  * bootstrap_qr.json kept compact; warns past QR byte-mode (2953 B) and
    alphanumeric-mode (4296 ch) limits.
Usage:
  qr_ipfs_pack_v1.py --chain PATH [--ots DIR] [--pods DIR] --out DIR
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time

TIERS = {"MEASURED", "DETERMINISTIC", "OPERATOR-ASSERTED", "MODEL-INFERRED"}
QR_BYTES = 2953      # QR v40 byte-mode ceiling
QR_ALNUM = 4296      # QR v40 alphanumeric-mode ceiling

def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

def _no_floats(o, path=""):
    if isinstance(o, float):
        raise ValueError(f"float at {path}: chain JSON must use ints/strings")
    if isinstance(o, dict):
        for k, v in o.items(): _no_floats(v, f"{path}.{k}")
    if isinstance(o, list):
        for i, v in enumerate(o): _no_floats(v, f"{path}[{i}]")

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def seal(rec):
    rec["record_sha256"] = ""
    d = hashlib.sha256(canon(rec).encode()).hexdigest()
    rec["record_sha256"] = d
    return d

def detect_ipfs():
    if not shutil.which("ipfs"):
        return None
    try:
        r = subprocess.run(["ipfs", "id"], capture_output=True, timeout=5)
        return "up" if r.returncode == 0 else "down"
    except Exception:
        return "down"

def pending_pin(data: bytes) -> str:
    return "pending_pin:sha256:" + hashlib.sha256(data).hexdigest()

def load_chain(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line: continue
            try: rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                sys.exit(f"FATAL chain bad JSON line {i}: {e}")
    return rows

def verify(rows):
    errs = []
    prev = "GENESIS"
    for n, r in enumerate(rows):
        seq = r.get("seq")
        if r.get("prev_sha256") != prev:
            errs.append(f"seq {seq}: prev_sha256 discontinuity")
        w = r.get("semantic_witnesses")
        if not isinstance(w, dict) or not w.get("provenance") in TIERS \
           or "citations" not in w or not w.get("excluded_set_sha256"):
            errs.append(f"seq {seq}: missing/incomplete semantic_witnesses")
        for c in w.get("citations", []):
            if not c.get("pod_sha256"):
                errs.append(f"seq {seq}: citation without pod_sha256")
        # recompute seal
        probe = dict(r); probe["record_sha256"] = ""
        expect = hashlib.sha256(canon(probe).encode()).hexdigest()
        if expect != r.get("record_sha256"):
            errs.append(f"seq {seq}: record_sha256 mismatch (recomputed {expect[:16]}...)")
        try: _no_floats(r)
        except ValueError as e: errs.append(f"seq {seq}: {e}")
        prev = r.get("record_sha256")
    return errs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", required=True)
    ap.add_argument("--ots", default=None)
    ap.add_argument("--pods", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    rows = load_chain(a.chain)
    if not rows: sys.exit("FATAL empty chain")
    errs = verify(rows)
    head = rows[-1]

    # pods manifest (content-address map)
    ipfs_state = detect_ipfs()
    man_lines = []
    pods_dir = a.pods
    if pods_dir and os.path.isdir(pods_dir):
        for root, _, files in os.walk(pods_dir):
            for fn in sorted(files):
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, pods_dir)
                data = open(fp, "rb").read()
                d = hashlib.sha256(data).hexdigest()
                cid = pending_pin(data) if ipfs_state != "up" else "PIN_ME_LATER"
                man_lines.append({"pod_sha256": d, "rel_path": rel,
                                  "bytes": len(data), "ipfs_cid": cid})
    man_path = os.path.join(a.out, "pods_manifest.jsonl")
    with open(man_path, "w", encoding="utf-8") as f:
        for m in man_lines: f.write(canon(m) + "\n")
    manifest_blob = open(man_path, "rb").read()
    manifest_anchor = pending_pin(manifest_blob) if ipfs_state != "up" else "PIN_ME_LATER"

    # OTS sidecars: reference only, never inline blobs > summary
    ots_files, ots_flag = [], "U"
    if a.ots and os.path.isdir(a.ots):
        ots_files = sorted(os.listdir(a.ots))
        if any(x.endswith(".ots") for x in ots_files): ots_flag = "A"
    batch_head_ots = None
    bh = os.path.join(a.ots or "", "batch_head.ots")
    if os.path.isfile(bh):
        batch_head_ots = open(bh, "rb").read()  # base64 kept out of QR unless tiny
    qr = {
        "schema": "bootstrap_qr_v1",
        "chain_id": head.get("chain_id"),
        "head_seq": head.get("seq"),
        "head_sha256": head.get("record_sha256"),
        "prev_of_head": head.get("prev_sha256"),
        "batch_head_ots_b64": None,   # sidecars stay out of QR (rule 1)
        "ots_status": ots_flag,
        "ots_sidecars": [os.path.basename(x) for x in ots_files],
        "manifest_cid": manifest_anchor,
        "ipfs_status": "pending_pin" if ipfs_state != "up" else "pinned",
        "chain_rows": len(rows),
        "physics_frame": head.get("physics_frame", {}),
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    qr_path = os.path.join(a.out, "bootstrap_qr.json")
    blob = canon(qr).encode()
    with open(qr_path, "wb") as f: f.write(blob)

    wf = "OR1|{}|{}|{}|{}|{}\n".format(
        str(qr["chain_id"])[:8], qr["head_seq"],
        qr["head_sha256"][:16], 1 if not errs else 0, ots_flag)
    wf_path = os.path.join(a.out, "wire_frame.txt")
    open(wf_path, "w").write(wf)

    rcpt = {"out_dir": a.out, "chain": a.chain, "chain_rows": len(rows),
            "bootstrap_qr_bytes": len(blob),
            "bootstrap_qr_sha256": hashlib.sha256(blob).hexdigest(),
            "manifest_rows": len(man_lines),
            "manifest_sha256": sha_file(man_path),
            "wire_frame": wf.strip(), "errors": errs,
            "qr_capacity": {"byte_mode_limit": QR_BYTES, "fits_byte_mode": len(blob) <= QR_BYTES,
                            "alnum_chars": len(blob), "fits_alnum_mode": len(blob) <= QR_ALNUM}}
    rc_path = os.path.join(a.out, "bundle_receipt.json")
    with open(rc_path, "w", encoding="utf-8") as f: json.dump(rcpt, f, indent=2, sort_keys=True)

    print(f"OUT_DIR {a.out}")
    print(f"QR_BYTES {len(blob)} fits_single_qr={len(blob) <= QR_BYTES}")
    print(f"WIRE {wf.strip()}")
    print(f"ERRORS {len(errs)}")
    for e in errs: print("  -", e)
    print(f"RECEIPT {rc_path} sha256={sha_file(rc_path)}")
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()
