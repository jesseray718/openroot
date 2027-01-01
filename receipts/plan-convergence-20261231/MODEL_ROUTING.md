# PHASE 5 — Model Routing: Cheapest-Yet-Capable per Task Role

Pricing basis=MEASURED: live OpenRouter /api/v1/models fetch via urllib, 2026-12-31 (~19:2x UTC),
489 models enumerated. Free/router pseudo-ids ($-1e6 sentinels) excluded as non-billable noise.
Winner per role is a single model (no option lists); escalation paths named but not offered.
Capability judgments are labeled INFERRED where pricing cannot prove them — prices measured,
reasoning quality priors flagged.

| Task role | Winning model | $/M in | $/M out | Why it wins |
|---|---|---|---|---|
| Scientific/math claim validation | deepseek/deepseek-v4.1-flash | 0.04 | 0.30 | Cheapest credible reasoning-tier model on the board (batch variant 0.04/0.15 if latency-tolerant). Formal checks (re-derivation audits, unit algebra) reward cheap high-volume retries over raw IQ; deterministic harness still owns arithmetic — the model only attacks setup. Capability tier INFERRED; price MEASURED. |
| Long-context code fix | openai/gpt-oss-120b | 0.09 | 0.36 | Cheapest 100B-class open-weight coder with generous context; 120b beats gpt-oss-20b (0.03/0.13) on multi-file refactors while staying <1/10th closed-frontier cost. Batch route (0.03/0.14) halves spend for overnight queues. Capability INFERRED; price MEASURED. |
| Fast corpus-grounded Q&A | LOCAL abliterated 9B seat (:8085/:39091 live; :8010 dead) | 0 | 0 | Retrieval beats model on lookup: FTS5 dossier answers in ms at 0 J inference; seat only synthesizes dossier-present facts and must abstain otherwise (constraint #1). Roster pin conflict documented in WIRING_MAP — resolve before volume use. Price MEASURED (live endpoints); availability MEASURED. |
| Synthesis / long-horizon planning | anthropic/claude-sonnet-5.6:batch | 1.00 | 5.00 | Cheapest frontier-grade reasoning per useful token among batch tiers (non-batch sonnet 5.x family sits higher; opus 2.00/10.00 doubles again without changing this program's failure modes — verification gates catch errors either way). Used ONLY after local seat abstains or gauntlet flags HARD_REASONING. Capability INFERRED (program-level judgment, not benchmarked here); price MEASURED. |
| Cheap embed/classify | mistralai/mistral-nemo | 0.03 | 0.03 | Symmetric near-zero pricing ties the cheapest capable small model; embeddings proper returned NO paid listing in the fetch (GAP → cheater pod: embedding-endpoint-audit; interim = local sentence-transformers or ollama nomic at $0). Classification into LOOKUP/GROUNDED_SYNTHESIS/HARD buckets is a 3-label job any sub-$0.05 model does at ceiling. Price MEASURED; embed-GAP honest. |
| Web-grounded fact fetch | perplexity/sonar | 1.00 | 1.00 | Search-native flat pricing (retrieval included); grant/OSINT rows need citation-bearing answers, not raw completion. sonar-reasoning-pro (2/8) reserved for disputed figures; deep-research never (cost without gate value). Price MEASURED. |

## Routing rule (pseudocode, verbatim contract)

```
if task.kind == LOOKUP            -> FTS5 bot (0$, 0J; hub + golden pods + claims_fts)
elif task.kind == GROUNDED_SYNTH  -> dossier + local abliterated seat (0$; corpus-only,
                                     grounding=corpus tag mandatory, abstain on gaps)
elif task.kind == HARD_REASONING or local seat abstained:
    role == validate   -> deepseek-v4.1-flash (+dossier, adversarial framing prompt)
    role == codefix    -> gpt-oss-120b (+dossier, repo-scoped)
    role == synthesize -> claude-sonnet-5.6:batch (+dossier, planner seat)
    role == webfetch   -> sonar (+claim-template output, basis labels enforced)
else                         -> escalate to human (FAIL-OPEN, never guess)
always: writeback_hook grade -> graded_answers_v3 (promotions/quarantine gates)
        -> seal_session bank receipt -> semantic chain row (Phase-2 schema)
```

Budget guardrails: per-task spend cap $0.25 default / $2.00 hard; monthly OpenRouter ledger
tracked against data/cost_ledger.jsonl convention; any role exceeding cap 3 weeks running gets
a cheaper-model downgrade review instead of silent drift. Joule accounting: local seats consume
POSC-measured joules (rapl collector status = UNKNOWN, questions-100 item 9 unresolved → flagged
as INF-1 prerequisite for ACRE joule-backing stream).
