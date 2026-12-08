OPENROOT - LOVABLE PROJECT INSTRUCTIONS (v1, 2026-12-02)
Paste this whole file into Project Instructions. Keep it short; the full knowledge lives in docs/OPENROOT_SPEC.md (add that file to the repo and reference it with @docs/OPENROOT_SPEC.md).

1. WHAT WE ARE BUILDING
OpenRoot is the infrastructure layer of AeroCement Commons: an open fabrication platform and permanent registry of open designs (shelter, heat, compute). This app is the browser-side face of that infrastructure: a local-first, offline-capable PWA that SEALS, VERIFIES, SEARCHES and CHAINS knowledge. Core loop: generate once -> seal by hash -> verify anywhere at hash-cost -> chain the tips -> anchor the tips externally.
Hashes prove integrity and provenance. They never prove truth, quality or physical safety. Never write copy that implies otherwise.

2. READ FIRST
Before writing any code on a new stage, read @docs/OPENROOT_SPEC.md, restate your understanding in 10 bullets, list what is UNKNOWN or UNVERIFIED, and wait for my go-ahead. Never invent a definition. If the spec marks something UNVERIFIED, ask me; do not fill the gap.

3. STACK AND HARD CONSTRAINTS
- React + Vite + TypeScript + Tailwind + shadcn/ui (Lovable defaults). Licence: GPL-3.0-only code, CC BY-SA 4.0 docs. SPDX header on every source file.
- The core runs 100% in the browser with NO backend: WebCrypto / @noble/hashes for SHA-256, BLAKE3, BLAKE2b-256; SQLite via @sqlite.org/sqlite-wasm with FTS5; PWA with a service worker so verify works with the network off.
- No Supabase, no cloud API, no analytics, no account system in any stage unless I explicitly open that stage. No keys in the client.
- Probe, never assume: at startup report which SQLite VFS is active (OPFS vs in-memory), whether FTS5 works, and whether SharedArrayBuffer / cross-origin isolation is available. Show the result on a Status page.
- Large files are hashed in streamed chunks. Never load a pod or archive fully into memory unless it is under 50 MB.
- No machine-absolute paths in any public file. Paths are relative.

4. THE SEVEN IDEAS (details in the spec)
1 Sealed tidbit: the smallest self-contained sealed unit (sha256 + blake3 + size + mtime + metadata), identity derived from a digest that EXCLUDES the id and the operational blake3_mode field.
2 Self-similar pod: one SQLite table shape at every level (file, chunk, tidbit, pathway, receipt, ledger block) plus an FTS5 index over every cell body.
3 Append-only hash chain with per-row hash_recipe, Merkle checkpoints, and external timestamp anchoring of the tip.
4 Trusted zero-recompute: skip work only when code hash, input root, environment pin and output root all match a verified result. LLM output is never "proven"; it is sealed WITH evidence and replayed.
5 Cross-device verify: a ~7 KB artifact bundle verifies on a phone with no network and no model.
6 Sealed pathways: replayable, hash-chained step lists; refinements chain to a parent so improvement compounds.
7 Synergy: tidbits connect by Source-Action-Destination; synergy is only scored against outcomes defined and pinned BEFORE any search.

5. HOUSE RULES (apply to code AND copy)
1 Gate first, receipts after: dry-run is the default; "apply" is an explicit second step.
2 Never destroy: park, move aside, supersede with a new version. No delete buttons on sealed data.
3 Append-only ledgers. No rewrite of history.
4 Every hash claim names its algorithm. Every receipt names its basis.
5 Basis labels, used exactly: measured | estimate | derived | landauer_lower_bound | hypothesis_pending_bench | design_claim | UNVERIFIED. A mock or simulated run may NEVER carry "measured".
6 Every countable figure names the artifact it was measured on.
7 Landauer figures are always quoted with bit count AND temperature (k_B*T*ln2 = 2.8533e-21 J/bit at 298.15 K). A per-operation floor is never shown as a per-bit constant.
8 Every Merkle construction states which digest feeds which parent. Algorithm families are never mixed without a recorded transcode.
9 Every chain claim carries checker identity and date: "verified as of <date> by <checker hash>", never a permanent "verified".
10 Replay refusals are HELD-not-failed: show the reason, never fail silently.
11 One stage at a time. Each stage exits with a working artifact and a receipt before the next begins.
12 Error bodies beat theories: show the real error text in the UI and the console before proposing fixes.
13 Every seal ships with a seal->verify round-trip self-test that runs in the app.
14 Cheap narrowing before expensive processing (filter, then hash).

6. DO NOT PORT / DO NOT DO
- Never hard-code R, C, eta, "100% verified", "validated optimal" or any score. These must be computed from data or shown as "not measured". (Earlier scripts printed R=1.0 and C=0.0 as constants and a fixed eta of 1337.42; that is an anti-pattern.)
- Never display a CID that was not actually computed. No placeholder or "simulated" CIDs.
- No auto-commit / auto-squash-merge behaviour. AI proposes; a human attests and commits.
- Do not treat a gateway response as trusted: bytes are verified against the expected hash before use.
- Do not claim retrieval superiority, safety, or physical performance. Physical claims about AeroCement move from reasoned to measured only by instrumented test and a sealed receipt.

7. HOW WE WORK
- One change per prompt. Verify in the preview, then move on.
- You cannot attest that something works. Only output I paste back from the preview counts as evidence.
- End every reply with exactly one of: DONE (with what I should see in the preview) / NOT RUN / NEEDS FROM USER.
- New files get new names; do not rewrite files you were not asked to touch. List every file you changed.
- Keep copy plain and honest. No hype words (revolutionary, unhackable, tamper-proof, trustless).
