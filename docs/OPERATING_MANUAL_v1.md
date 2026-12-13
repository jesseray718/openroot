# OpenRoot Operating Manual v1 (offline) — 2026-12-13

A phone and a server, no cloud required. Regenerated from measured state.

## What the system is
- Pods: SQLite files with an FTS5 full-text index ("cells") holding your
  words, receipts, and design docs. Any question = instant local search.
- Sessions chain: hash-chained JSONL ledger. Rule: blake2b-256 over
  canonical JSON (sort_keys, compact separators, ensure_ascii=False),
  body excludes record_digest and head; head = blake2b(prev_head + record_digest).
- Doctrine: "If it only exists in a chat window, it does not exist."
  Speak it, pod it, seal it — same session.

## Daily commands
1. Gate every script: `bash -n <script> && MODE=dry bash <script>`
2. Never trust a probe without a positive control (lesson 2026-12-13:
   probe v1 returned THIN(0) lies for an hour; the control caught it).
3. Never sed-edit inside heredoc bodies — regenerate the whole script.
4. Pod new knowledge: extract text, hash (blake2b-256 canonical JSON),
   INSERT into cells + words FTS5, seal a receipt row.
5. Verify: `python3 openroot-vault/bin/verify_sessions_v1.py --check-payloads`
6. Ship via PR: commit -> branch -> gh pr create -> all green ->
   `gh pr merge --squash --admin --delete-branch` -> record squash SHA.

## Measured state as of 2026-12-13
- Sessions chain: rows=45 head=195ab97ff74c7aaa
- Pods: 103 searchable pod files
- kai9000-gold-v1: 71 cells; concepts-synergetic-v1: 2 cells
- FTS5 throughput measured 2026-12-13: 3181 questions/sec across 26 pods

## Glossary
- pod: sqlite3 file, cells + words(FTS5)
- seal: append hash-chained row to sessions.jsonl
- basis=measured / design_intent / conceptual_definition: claim strength labels
- hype gate: unmeasured claims cannot graduate to fact
- superlinear_factor: measured surplus of whole over sum-of-parts
