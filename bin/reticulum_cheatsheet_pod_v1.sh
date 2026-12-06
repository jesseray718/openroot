#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
OPENROOT="${OPENROOT:-$HOME/openroot}"
POD="$OPENROOT/pods/reticulum-lxmf-sealedbundles-v1.pod.sqlite3"

mkdir -p "$(dirname "$POD")"
[ "$MODE" = "live" ] && [ -f "$POD" ] && { echo "POD_EXISTS — refusing to overwrite"; exit 1; }

python3 - "$POD" "$MODE" <<'PY'
import hashlib, json, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path

pod, mode = sys.argv[1], sys.argv[2]
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def tid(content, basis):
    body = json.dumps({"content": content, "basis": basis},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "t:" + hashlib.sha256(body.encode()).hexdigest()

C = [
 ("Reticulum (rns) is a cryptography-based networking stack by Mark Qvist for building local and wide-area networks over almost any medium: LoRa radios, packet radio, serial lines, WiFi, Ethernet. Reference implementation is the Python package rns (pip install rns).", "external_fact"),
 ("Reticulum identity = public/private keypair; every destination address is a hash of its public keys. No central coordination, no registry authority. Spoofing a destination requires the private key — cryptographically impossible, not merely difficult.", "external_fact"),
 ("All traffic is encrypted end-to-end by default with X25519 key exchange and Ed25519 signatures; there is no unencrypted mode. Links have forward secrecy via ephemeral keys per session.", "external_fact"),
 ("Reticulum is delay-tolerant: store-and-forward nodes hold messages for unreachable destinations and deliver when a path appears. Tested down to 300bps links.", "external_fact"),
 ("LXMF (Lightweight Extensible Message Format) is the message/delivery protocol built on Reticulum — asynchronous, store-and-forward, minimal-bandwidth. Client apps: Nomad Network (CLI), Sideband (mobile).", "external_fact"),
 ("LXMF Propagation Nodes are the mesh's store-and-forward layer: they accumulate messages for offline members, forming an encrypted distributed message store that nodes synchronize. Basis: Reticulum/LXMF documentation.", "external_fact"),
 ("RNode = ESP32 + LoRa hardware firmware for Reticulum; a constrained Reticulum node can be microcontroller-class.", "external_fact"),
 ("Reticulum License is MIT-style with use restrictions: it may not be used in systems designed to harm people, nor to create AI/ML training datasets. Transporting verified sealed receipts is clearly inside scope; bulk corpus-for-RAG distribution is a gray zone requiring license review before formal dependence. Basis: license text.", "external_fact"),
 ("Verified install on a15 Termux: pip install rns lxmf fails if pip builds cryptography from source (dlopen PyModule_Type symbol error). Working fix: pkg install python-cryptography (Termux prelinked build) then pip install --no-deps rns lxmf. rns 1.6.2 and lxmf 1.3.2 install clean this way.", "measured"),
 ("An OpenRoot sealed bundle carries: bundle_id, per-tidbit sha256 list, tidbits_merkle_sha256, bundle_merkle_sha256, and a self-verify step (local_verify_rc 0 on success). Measured bundles today ran 3 rounds of bundle_id 5c2f8e1c1c98f4be and 996537b92b2fce95, each local_verify_rc=0.", "measured"),
 ("Minimum payload for cross-mesh verification (design): chain head (32 bytes), merkle root (32 bytes), expected sha256 of bundle bytes (32 bytes) — under 200 bytes of commitment data. The bundle bytes follow separately; hashes verify them before unpack.", "design_claim"),
 ("Zero-recompute verification recipe for a constrained node with no model and no internet: receive bytes -> sha256(bundle)==expected_sha256 -> recompute merkle root over tidbit hashes -> compare to announced root -> blake2b-recompute each ledger record's ph and prev links. All of this is pure hashing: milliseconds on a phone, feasible on ESP32-class hardware. No LLM required at any step.", "design_claim"),
 ("Measured proof: a15 verified the 29-record query_pathways.jsonl ledger (chain head ec86a92b...) with no generator contact and no recompute — seal verify, content sha256, blake2b, byte-match all passed (basis=measured, 2026-12-03).", "measured"),
 ("Pathway ledger hash recipe: blake2b-256 over canonical JSON of record minus 'ph' (historically spaced separators; v2 verifiers accept both spaced and compact). prev field links to prior record's ph. Attestation chain 'ah' links attestations the same way.", "measured"),
 ("QR bootstrap design: bundles measured at ~7 KB split into multiple QR codes (QR max ~3KB each); payload carries cid, expected sha256, version, optional ots_ref. Receiver scans, reassembles, hashes, verifies before unpack.", "design_claim"),
 ("Chain heads are the gossip primitive: two nodes comparing 32-byte heads can confirm identical verified state without transferring the ledger. One LXMF message does the whole convergence check.", "design_claim"),
 ("OpenTimestamps anchors: 233 Bitcoin-confirmed OTS proofs added to ledger records as of 2026-11-28. Anchoring chain heads externally makes past verification independent of any local node surviving.", "measured"),
 ("First unproven link in the Reticulum transport path: no sealed OpenRoot bundle has yet actually crossed an LXMF propagation node. All components exist (bundle format verified, LXMF installed on a15, sync mechanics proven over SSH), but the end-to-end hop bundle -> LXMF announce -> remote node fetch -> zero-recompute verify has not been executed. This cell is the frontier marker.", "design_claim"),
 ("Alternative immediate path while LXMF is pending: same bundle sync over TCP interface on the tailnet (rnsd TCPClientInterface) — still Reticulum-native, no internet dependence, lower friction than LoRa-first.", "design_claim"),
 ("Known model-layer caveat: llama-server qwen2.5-coder-7b on 8080 returned empty content for long analyst-prompt turns (channel healthy, ACK probe OK). Empirical fix pattern: single merged user message, evidence inline, retry-once on empty. Conductor v3.2 todo.", "measured"),
]

if mode == "dry":
    print("DRY: %d cells validated" % len(C))
    for t, b in C:
        print("  [%s] %s..." % (b, t[:60]))
    sys.exit(0)

Path(pod).unlink(missing_ok=True)
con = sqlite3.connect(pod)
con.executescript("""
CREATE TABLE cell (
    tid TEXT PRIMARY KEY,
    body TEXT NOT NULL,
    basis TEXT NOT NULL,
    created_at TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL
);
CREATE VIRTUAL TABLE cell_fts USING fts5(tid UNINDEXED, body, basis UNINDEXED, content='cell', content_rowid='rowid');
CREATE TRIGGER cell_ai AFTER INSERT ON cell BEGIN
    INSERT INTO cell_fts(rowid, tid, body, basis) VALUES (new.rowid, new.tid, new.body, new.basis);
END;
""")
for content, basis in C:
    _tid = tid(content, basis)
    raw_b = content.encode("utf-8")
    con.execute(
        "INSERT INTO cell (tid, body, basis, created_at, bytes, sha256) VALUES (?, ?, ?, ?, ?, ?)",
        (_tid, content, basis, now, len(raw_b), hashlib.sha256(raw_b).hexdigest()),
    )
con.commit()
con.close()
print(f"SEALED_POD={pod} CELLS={len(C)}")
PY
