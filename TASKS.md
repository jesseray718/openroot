# OpenRoot — Running Task List

## Open (machine-tracked — live truth is the task queue: task_queue_v1.py stats)
- [ ] Bot-builder pipeline: coder writes bots for recurring shapes (bot_harvest_v1.sh live once first candidates appear)
- [ ] Crew fetch: finish downloads, pins=4, seal roster (in flight in tmux 'fetch')
- [ ] First dispatch shift: MODE=live crew_dispatch_v1.sh, watch RAM for swap
- [ ] Healer v3: fold crew seats + roster into healer classes once dispatch runs

## Open (human-tracked)
- [ ] Outreach: 10-15 personal messages pointing at issues #249/#250/#251
- [ ] a15 keeper: confirm 8013 HEALTHY with Qwen3-1.7B, first live keeper pass receipt
- [ ] Issue bodies: swap relative links for absolute URLs (minor polish)

## Loop closure — AI hybrid loop (tracker: #276, gate table: docs/status/LOOP-CLOSURE-2026-12-21.md)
- [x] Loop-closure status doc committed (gate table, evidence receipts, reproduce/adapt quickstart)
- [ ] One full dated cycle: phases 0–6 receipts in one run directory, NQ >= 3, exit 0
- [ ] scripts/check_tracked_chains.py covers data/pathway_cache.jsonl (+ friction ledger if chain-shaped)
- [ ] PATHWAYS.md regenerated post-cycle, diff-clean
- [ ] Auto dossier with classification counts, sealed
- [ ] a15 keeper: loop_e2e replay verdict EXACT on phone (unblock: pip install huggingface_hub[cli] in Termux)
- [ ] OTS 3/3 confirmed; openroot-ots-upgrade.timer opens the PR
- [ ] Third-party reproduction of quickstart phases 1+5 reported on #276

## Done (recent)
- [x] Front door overhaul (PR #247) + link fix (PR #248) + review issues (#249-251, PR #252)
- [x] Autohealer v2 live: */5 cron, 4 classes, selftest 12s, chain rows 92
- [x] Task queue v1 live: smoke PASS, intake wired, 3 NEEDS-HUMAN coder tasks queued (rows 93)
- [x] PR #275 merged: verification status epoch 20261221T004432Z
- [x] Loop-closure docs pass (PR: status doc + SESSION_STATE fill + this section)
