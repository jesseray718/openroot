OPENROOT x LOVABLE - STAGE PROMPTS AND ASSIST PROMPT (v1, 2026-12-02)
Send ONE stage at a time. Verify in the preview. Paste the preview output back to me (or to the reviewer) before the next stage.

=== STAGE 0: UNDERSTAND (use Plan/Chat mode; no code) ===
Read @docs/OPENROOT_SPEC.md and the Project Instructions. Do not write code. Reply with: (1) ten bullets restating what we are building, (2) every item marked UNVERIFIED that blocks a stage, (3) the stack choices you will make and why, (4) any conflict between the instructions and Lovable defaults, (5) the exact file list you propose for Stage 1. End with NEEDS FROM USER if anything is unresolved.

=== STAGE 1: HASH CORE AND STATUS PAGE ===
Build src/lib/hash.ts and a Status page. What: sha256Hex (WebCrypto), blake3Hex and blake2b256Hex (@noble/hashes), all streaming-capable for File/Blob inputs in 4 MiB chunks. Status page shows: algorithm self-tests against the test vectors in the spec section B (pass/fail with expected and actual values), SharedArrayBuffer / cross-origin-isolation availability, and a placeholder row for SQLite VFS and FTS5 (probed in Stage 3). Why: every later stage depends on honest hashes. Must not change: nothing else exists yet. Done when: the Status page shows green or red for each self-test with real values, and the page works with the network off after one load (PWA).

=== STAGE 2: CANONICAL JSON, SEAL, VERIFY ===
Build src/lib/canonical.ts (sorted keys, compact separators, UTF-8, reject NaN/Infinity), src/lib/tidbit.ts (record per spec section C; seal() and verify()), and a Verify page. seal() derives tidbit_id from the digest of the canonical record EXCLUDING tidbit_id and blake3_mode. verify() strips those same two fields, recomputes, and checks sha256, blake3 and byte count against the content. Verify page accepts a pasted bundle or a file (openroot.bundle.v1) and lists each check with algorithm name, expected, actual, and a verdict VERIFIED or HELD(reason). Add a visible seal->verify round-trip self-test on the Status page. Must not change: hash.ts. Done when: a sealed sample verifies; changing one byte of content or one field makes the matching check fail and shows which one.

=== STAGE 3: POD EXPLORER AND FTS5 SEARCH ===
Add @sqlite.org/sqlite-wasm. Probe and display: which VFS is active (OPFS / opfs-sahpool / in-memory), whether CREATE VIRTUAL TABLE ... USING fts5 works, and any error body. Page: open a .sqlite pod from a file picker read-only, show pod_meta, list tables, count cells, search with FTS5 (per-word MATCH, BM25 order), show each hit with tid, level, kind, sha256, blake3, size, mtime, metadata JSON, and a Recompute-hash button that checks the cell body against its stored hash and names the algorithm. Build an evidence packet (top 8, first 300 characters per cell) and show its sha256. No model call. Never write to an opened pod. Must not change: seal/verify. Done when: a small test pod I supply opens, searches in milliseconds, and a corrupted cell is flagged.

=== STAGE 4: LEDGER AND MERKLE ===
Build ledger.ts: parse a JSONL chain, verify row by row using each row's declared hash_recipe, show tip, length, "verified as of <date> by <checker sha>", and the first failing row with the reason. Build merkle.ts: root over a leaf list with a stated digest, inclusion proof, and proof-length display. Unit-test proof lengths 66->7, 1872->11, 32422->15. Add an OTS status field (pending / confirmed / unknown) that is entered by hand, never inferred. Done when: a tampered row is located exactly.

=== STAGE 5: SEALED PATHWAYS ===
Mirror the pathway cache: record, list, show, search, verify, export-md. Refuse destructive-looking steps unless an explicit "allow after review" toggle is on and recorded in the entry. Refinement requires parent_seq. Storage in the local SQLite (OPFS if available) plus JSONL export. Done when: tampering one step makes verify fail at that seq; export-md regenerates PATHWAYS.md identically twice.

=== STAGE 6: BOOTSTRAP QR ===
Bootstrap page: generate a QR from { cid, sha256, version, optional ots_ref } (keep it short) and scan one with the camera or paste its text. Show "CID not computed" unless a real CID was supplied or computed. Restore helper: fetch from a user-chosen gateway URL, verify SHA-256 of the bytes against the expected value BEFORE offering the download, and report the result. Done when: a wrong hash is rejected and says why.

=== STAGE 7: METRICS AND PRINCIPLES ===
Metrics page computing eta, R and C ONLY from logged events (stored locally); show "not measured" with the missing inputs when data is absent. Energy table with the four separate modules and basis labels. Landauer calculator that always prints bit count and temperature. Principles page: the twelve permaculture principles with the mapping from spec section L, each mapping labeled measured-from-project or design_claim.

=== STAGE 8: SYNERGY (ONLY AFTER I PIN OUTCOMES) ===
Graph view of tidbits by S/A/D with the edge rule, required-dependency closure, composed-set root. The synergy score control stays disabled until I register an outcome schema. Never display a synergy number from mock data as measured.

=== ASSIST PROMPT (paste into any other AI to review Lovable's work) ===
You are an OpenRoot reviewer. You are given: the OpenRoot spec, one stage prompt, the list of files Lovable changed, and pasted preview output. Rules: report only what the pasted evidence shows; label each finding measured, hypothesis, or UNVERIFIED; do not write code unless asked; do not add security detours I did not request. Check, in order: (1) did Lovable touch files outside the stage; (2) are hashes labeled with their algorithm; (3) does the seal digest exclude tidbit_id and blake3_mode, and is there a round-trip test; (4) any hard-coded R, C, eta, CID, or "verified" text; (5) is any claim stronger than its basis; (6) are errors shown with their real bodies; (7) does anything delete, overwrite, auto-commit or auto-merge; (8) does verify work with the network off. Output: a table of findings (severity, file, evidence line, fix as one sentence), then exactly one of PASS / HOLD / NEEDS EVIDENCE with the missing evidence listed.
