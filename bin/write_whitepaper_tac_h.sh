#!/usr/bin/env bash
set -euo pipefail
ROOT=/home/jesse/openroot
OUT=$ROOT/docs/WHITEPAPER_TAC_H.md
[ -s "$OUT" ] && { echo "REFUSING: $OUT already exists (never destroy; supersede with a new version file)"; exit 1; }
cat > "$OUT" << 'TEOF'
# Appendix H — Tac: First Operational Results of the Tidbit Substrate

Supplement to Whitepaper v1.4, dated 2026-11-30. Basis labels per house rule.
Additive only; nothing in Parts I-VIII or Appendices A-G is modified.

## H.1 The cross-device zero-recompute demonstration (basis: measured)

1. A status dossier was generated on optiplex3060 by a local generator/verifier pair
   (qwen2.5:3b generating, granite4:1b critiquing - different model families, strengthening
   verifier independence from gen!=verifier to gen-family!=verifier-family).
2. Sealed as a tidbit (t:de7a7c53...; sha256, BLAKE3, byte count, mtime) via the merged
   substrate (lib/openroot_tidbit, PR #172 squash e0e6c0a3).
3. Chain ads_sealed_chain.jsonl genesis row (tip 538ae73a...), OTS-stamped, pending
   Bitcoin confirmation at time of writing.
4. a15 (Android/Termux) verified seal and content from sealed artifacts alone -
   approximately 7 KB transferred, no network to the generating machine, no model
   inference, no tunnel. Four checks (seal recompute, sha256, BLAKE3, bytes) all True,
   at hash-cost measured in microseconds.

Proves: verification propagated across devices at O(payload size), independent of the
O(inference) cost that produced the artifact. Does not prove (unchanged): semantic
truth, availability, authenticity of authorship. Payoff #2: measured at single-artifact
scale. Payoff #3 remains hypothesis_pending_bench.

## H.2 The verifier pass and degeneration (basis: measured, n=1)

Single-shot generation of a synthesis challenge (12-question quiz run on a15, no
critique loop) produced a degenerate output: plausible opening diagnosis followed by a
repeated-verbatim line consuming the token budget, plus hallucinated commands. The
gen->critique->revise cycle on the same models produced coherent, self-qualifying
output. Provisional finding: the critique/revision pass is the observed difference
between usable and degenerate output from small local models. Seed data point for the
Appendix-F bench; candidate new bench stratum (single-shot vs looped).

## H.3 Defects the gates caught (basis: measured)

1. Circular seal id - id inside its own digest material; verification impossible.
   Caught by round-trip gate before any production record shipped.
2. Argument-shift in chat() - stray prompt string became max_tokens; instant HTTP 500.
   Four theories died to one monkeypatch printing the error body. DOCTRINE: error
   bodies beat theories. Defensive int() coercion masked the bug first - boundary
   patches can hide structural defects; assert-first surgical patches are the pattern.
3. Stale-ref/stale-branch traps - one working tree, two remotes: stashes, vanished
   untracked files, stale openroot/main ref. Doctrine: two clones, two trees (queued).
4. Environment leak - exported GEN_MODEL silently overrode script defaults; thinking
   models returned empty content. Doctrine: env -u at launch boundaries.

Every defect caught by a gate, probe, or paste-back loop; none caused data loss or an
unreceipted mutation. The doctrine proved itself against its worst session.

## H.4 Automation state (basis: measured)

Daily cron 08:00 now runs the sealed cycle (generate->critique->revise->seal->chain);
hourly popw continues RAPL+OTS. Dead hybrid-loop cron repointed, old crontab parked as
receipt. Debt: a15 verification leg is manual; scripting it converts H.1 into an
unattended daily proof.

## H.5 Retrieval state (basis: measured)

query_pipeline ask works via QPIPE_QUESTION env interface: POD=cheatsheets pod,
QPIPE_QUESTION="how do I structure bash install scripts" -> incidences 240, 8-cell
route with tids, grounded answer, 7,623 J / 188 s. Retried argv-passing returned
incidences:0 - the question never reached FTS5 MATCH. Doctrine: confirm the interface
contract before diagnosing the model. Retrieval doctrine going forward: FTS5 alone
(universal lattice pod, chunks_fts) is the zero-AI tier for locating; the pipeline
ask is the synthesis tier when evidence-backed answers justify the joules.

## H.6 Open threads register

| # | Thread | Status |
|---|--------|--------|
| 1 | query_pipeline incidences:0 routing | CLOSED - QPIPE_QUESTION env interface (H.5) |
| 2 | Two-clones split | Open |
| 3 | Remaining OPEN registry entries (needle pattern proven) | Open |
| 4 | Whitepaper v1.4 landing (Markor capture was v1.3 truncated at 50,000 B) | Open |
| 5 | Stage-0 dedupe: 19,172 clusters, canonicalization unprocessed | Open |
| 6 | .env-destination guard for manifest generators | Open |
| 7 | a15 census filter tightening before hash pass (135,582 files) | Open |
| 8 | Appendix-F bench (H.2 supplies a candidate stratum) | Standing obligation |

## H.7 Tac close

The whitepaper argued that decomposition -> verification -> recombination makes trust
portable. This tac records the first night the argument ran: a phone proved a
workstation's work with mathematics alone, the gates caught every bug before any of
them could lie, and the ledger - not memory - holds the difference between what was
claimed and what was measured. The atom works. What remains is repetition, automation,
and the bench that converts the remaining hypotheses into numbers.
TEOF
bash -n "$0" 2>/dev/null || true
wc -c "$OUT"
python3 - <<'PYEOF'
import hashlib, time
h = hashlib.sha256(open("/home/jesse/openroot/docs/WHITEPAPER_TAC_H.md","rb").read()).hexdigest()
ts = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
line = f"- {ts} WHITEPAPER TAC H written: docs/WHITEPAPER_TAC_H.md sha256={h} (additive appendix; thread #1 closed in H.5; pending v1.4 landing per correction-log entry 30)\n"
open("/home/jesse/openroot/WORK_LOG.md","a").write(line)
print("receipt tipped:", line.strip()[:100], "...")
PYEOF
