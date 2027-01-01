# CORRECTIONS — Phase 0 grounding deltas found during Phase 1 wiring

Append-only companion to GROUNDING_REPORT.md (sealed first, sha preserved untouched).
Four Phase-0 GAP findings were SUPERSEDED by deeper probes; recording here so the sealed
report's error register stays auditable instead of silently wrong.

1. GAP#1 (roster pins missing) — PARTIALLY RETRACTED: roster.json EXISTS at
   ~/openroot/state/crew/roster.json (Phase-0 find used too-shallow roots). Pins verified
   [measured]: coder/verifier/synthesizer/analyst seats 8010/8012/8014/8016, all roles pinned to
   Qwen_Qwen3.5-9B-Q4_K_M.gguf sha256 d784ce9eda1a5a7b51e8f705… — on-disk file MATCHES pin.
   REMAINING TRUE ISSUE: live seats (:8085/:39091) serve the ABLITERATED gguf
   (sha bb30f918bfeb0b31…, differs from pin) while brief constraint #1 declares abliterated the
   corpus-only seat → pin-vs-live conflict needs operator decision (PLAN_BOARD INF-2).
2. GAP#4 (verify_pathway_chain_v2.py missing) — RETRACTED: file exists at
   ~/github/openroot/bin/verify_pathway_chain_v2.py ("Tolerant pathway chain verifier v2") AND
   legacy copy; earlier find had an -o precedence bug. fts_dossier_v2.py, fts_bot_v1/v2/v3.py,
   flood_harvest_v1/v2 likewise located (home-root / bin/) — misfiled, not missing.
3. Writeback dirs: ~/pods/writeback EMPTY (as reported) BUT canonical writeback tree is
   ~/openroot/pods/writeback/ with graded_answers_v1/v2/v3 pods; v3 measured cells=13,
   promotions=13, quarantine=6. promoter-v3 standalone script still NOT FOUND by name — its logic
   lives inside writeback_hook_v1.sh ("same gates as promoter v3", header comment).
4. kw_golden schema: EXISTS as derived pod ~/openroot/pods/derived/kw_golden_v1.sqlite3
   (kw_fts: 132,301 rows; cols kw/sha256/text) + golden_union_v3.sqlite3 (cf 1,368 / cf_v 9,666 /
   cs 1,368). Phase-0 statement "no literal kw_golden table anywhere" was scoped to golden pods
   only — overbroad as written; corrected here.

Unchanged true gaps: :8010 dead (measured connection refused); crontab EMPTY (measured — nothing
is scheduled on this host); python blake3 module ABSENT (import fails, measured); openroot-private
repo not visible to public API enumeration; session falsification-bank artifacts indexed in zero
pods (delta probe, unchanged).

Sealing note: this corrections doc is itself sealed as a chain row; GROUNDING_REPORT.md bytes are
unchanged post-seal (append-only convention — corrections land as NEW files, never edits).
