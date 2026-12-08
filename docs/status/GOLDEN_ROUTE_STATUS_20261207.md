# Golden-route status, 2026-12-07

Basis labels: measured = printed by the run itself (timings, counts, error bodies); reported = stated by the operator without raw output; none = no evidence yet.

## Where it stands
Working: question -> golden keyword packets (read-only FTS5) -> dedupe/rank/budget dossier -> local llama.cpp model -> answer. A no-model snippet bot (fts_bot_v3) also runs. Neither has passed a graded run against the six series questions.

## Stages
| Stage | Status | Basis |
|---|---|---|
| Golden keyword packets built and sealed (v1 quarantined, v2 ~30 keywords; chunk and char counts printed per build) | done | measured |
| Dossier retrieval 55 ms (9 packets, 175 unique candidates, 6 cells, 24k chars) | done | measured |
| Local model answer on a golden dossier (n_ctx 8192; 95.7 s, prompt_n 1132, 2.45 gen tok/s); answer generic | works, generic output | measured |
| Series baseline, query_pipeline_v2 route: mean must-keyword 0.08 both arms | done | measured |
| Chaining test (chained_q=5, cache 0): no lift, 4374 J vs 1062 J | done | measured |
| Graded run of golden route and bot on the six questions | not run | none |
| Router (coverage or must-keyword check, escalate to model on fail) | not built | none |
| Verifier gate before seal | not built | none |
| Packet evidence builder: evidence hashes e3b0c442... (empty) vs snapshot | open bug | measured |
| OTS anchoring of pathway heads | stamp pending, no verified anchor | measured |
| a15 sync and no-model verification | not started | none |

## Claims not yet supported
- "Bot beats model on lookup": one question, ungraded, no energy or latency in the captured output.
- "~0 J" for the bot: not captured.
- Corpus includes WORK_LOG and eval transcripts: self-referential retrieval risk when grading.
- Which dossier the 95.7 s timing belongs to: prompt_n 1132 is far below the 8454 tokens recorded for the 24k-char dossier; confirm before citing the timing as a 24k-dossier result.

## Repo hygiene
- Main accepts direct pushes that bypass 4 required status checks (observed on three pushes, 2026-12-07).
- PR #215 open (court SNIP, logbridge columns); PR #206 draft.
- Live ledger churn leaves the working tree dirty by design.

## Next lane
Router, then a graded must-keyword run on the six questions, then verifier gate, packet evidence fix, OTS anchor, a15 sync.
