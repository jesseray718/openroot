# OpenRoot Chain Viewer — lovable.dev build prompt
# Paste this into lovable.dev as the single project prompt.

Build a single-page web app called "OpenRoot Chain Viewer" — a zero-trust verifier
and public front door for a verifiable-records system. Static frontend only, no
server, no accounts, no database. Everything runs client-side in vanilla JS.

DATA INPUT (two ways):
1. File upload (drag-drop): accepts a sessions.jsonl file (one JSON object per line).
2. Camera scan: use the browser BarcodeDetector API (or a JS QR lib) to scan a QR
   code whose payload is like "OPENROOT-CHAIN:<64-hex-head>:<N>ROWS" — display the
   head and row count prominently and let the user paste/upload the matching
   jsonl to verify against it.

RECORD SCHEMA (each JSONL line):
{ts, window, payload_ref, payload_sha, prev_head, note, record_digest, head}
Canonicalization rule: canonical = JSON.stringify(record, sort_keys=true, compact
separators, ensure_ascii=false) EXCLUDING record_digest and head fields.
record_digest = blake2b-256 (32-byte digest) hex of canonical record.
head = blake2b-256 hex of (prev_head + record_digest) as a utf-8 string.
First row's prev_head is "GENESIS".
Use a JS blake2b library (e.g. blakejs or hash-wasm — must run fully client-side).

VIEW 1 — CHAIN: render each row as a card: ts, window, note, payload_sha
(truncated, click-to-copy), prev_head->head transition (truncated hex). Recompute
every record_digest and head locally; show a green "VERIFIED" badge per row when
recomputed values match, red "BROKEN" when not, and mark the first row where a
break occurs. Header shows: total rows, chain INTACT/BROKEN, final head full-width
in a copyable monospace bar, QR button (generate QR of
"OPENROOT-CHAIN:<head>:<N>ROWS" so users can share the state).
VIEW 2 — CLAIMS: parse an optional second uploaded file claims.tsv (columns: claim,
label, identifier, component, prior_grade — tab-separated, first line header).
Render a filterable/sortable table: filter chips for SEEN / INFERRED / NOT SHOWN /
OPERATOR-REPORTED / CLAIMED; each row shows claim, label chip (color-coded: green
SEEN, amber INFERRED, gray NOT SHOWN), identifier in monospace with copy button.
Search box across all text.
VIEW 3 — TASKS: optional third file task_queue.tsv (id, command, threshold,
status). Table with status chips (READY green, DONE blue, READY-RETRY amber),
command in monospace copyable. Show a banner: "Submit tasks via PR to
jesseray718/openroot".
DESIGN: dark theme, monospace-forward (JetBrains Mono or similar), minimal — this
is a security/verification tool, not a marketing site. Purple accent (#6d4aff
family). No images. One toolbar: Upload chain / Scan QR / Claims / Tasks.
Mobile-first, must work well on a phone since the primary scan input is a phone
camera.
FOOTER: "Verification is local. This page never uploads your files." — make that
literal: no network calls except the CDN loading the page itself.
Stretch goal (optional toggle): drag-drop a payload file (folder manifest or
results.json) plus its .ots file and display the OpenTimestamps pending/confirmed
state if parseable.
