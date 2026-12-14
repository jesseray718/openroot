# OpenRoot Glossary

Every term below is grounded in the sealed corpus: FTS5 hits from
knowledge.pod.sqlite3 are quoted under each entry (evidence lines).
Wikilinks ([[Term]]) mark the concept graph; Obsidian renders them natively;
here they are a greppable convention.
Generated 2026-12-14 12:20 UTC by glossary_build_v2.

## [[AeroCement]]
microporous open-cell aerocement; concrete-like composite whose interconnected cells carry airflow and heat — the material substrate of panels and labyrinth.
>  ... pin 4 repos + [PHOTO] slot in openroot README - [ ] [aerocement]-panel-v0 standalone repo with build evidence - [ ] SARE grant framing (COP ... 
>  ... pin 4 repos + [PHOTO] slot in openroot README - [ ] [ ] [aerocement]-panel-v0 standalone repo with build evidence - [ ] [ ] SARE grant framing (COP ... 

## [[OpenCell]]
interconnected cell structure enabling airflow (inlet/outlet) — what makes aerocement a thermal medium, not just mass.
>  ... AeroCement/[OpenCell] physical validation (panel casts, logging, SARE grant framing) - C: Community growth (Reh1t onboarding, README/GRLE visibility, profile pinning ... 
>  ... qa_engine.py:110 | | 33 | Fix [OpenCell] contact placeholder + license decision | easy | [OpenCell]-Thermal-System README |  Harder tasks (medium/hard ... 

## [[ThermalLabyrinth]]
buried wet open-cell aerocement passages driving ground-coupled pre-cool and evaporative cold in transit via stack suction.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[H-003]]
the Breathing Cascade: passive open-loop atmospheric thermal engine — two modes sharing plumbing, buoyancy as only moving force.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[BlackLocustRMH]]
rocket mass heater head on coppiced black-locust fuel; the only head reaching steam/mechanical temperatures; Mode B driver.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[StackEffect]]
buoyancy-driven draft — the single pump of the cascade; must close the Ergun pressure budget before any flow claim (rule 5).
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[EtaRaw]]
pinned denominator (spec rule 8): banked hot kWh / 24h incident kWh on aperture. Other denominators are separate named metrics..
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[CrownMetric]]
spec rule 3: kWh(hot)+kWh(cold) banked per m2 aperture per day vs incident solar; expect ratio < 1.0 on Mode A.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[ModeA]]
solar daylight breath — heat + cold harvester; the machine honest physics supports; zero mechanical/electrical from this head.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[ModeB]]
RMH night/boost breath — heat + the mechanical chain (Stirling 7-11%, TEG 3-5%, feasible flywheel).
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[Tidbit]]
minimal sealed knowledge unit with deterministic id t:<blake3_hex>; typed kinds fact/procedure/param/code/test/correction.
>  ... This is the "test connections of all kinds" harness referenced in the [tidbit] library. It checks:   1. Every [tidbit]/external ... 
>  ... coder.py │       ├── 0785_or_coder_node.py │       ├── 0786_test_[tidbit]_library.py │       ├── 0787_generate_rmh_report.py │       ├── 0788___init__.py ... 

## [[Pod]]
universal sqlite knowledge cell store: filepath + metadata + mtime + sha256 + blake3 + blake2b per file, with FTS5 word index.
> bench(podbench-100-v3): three-[pod] receipt 20261105T212200Z-A15-V3 (UNREFINED_BASELINE, 28/100, draft 80/100, 50033.6J) 
>  ... generalized [pod] builder v1 (FTS5, sha256+blake3+base36 cell discipline) 48714b96d2d8ec62253586874d66e48028d699c5 6ccbffeae4b6d2af6152bdb8542a17370ca4e65d Jesse McMillen <jrm8908@proton.me> 1793909546 -0600	commit 

## [[GoldenPod]]
dense precompiled per-keyword pod — the answer compressed ahead of the question.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[CheaterPod]]
pod built specifically to fill a retrieval gap the system just failed; patch, not achievement.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[Seal]]
hash-chained append-only record; a seal proves a record has not changed, not that it is true — basis labels carry truth.
>  ... resolve clean main integration, sync payloads, and [seal] canon (=1, C=0$) e0a0c26ad0ad05645b7f8f27b75e25efaa1eed17 df1cb46cdcebad340374ae0f19196271e19bd831 Jesse McMillen <jrm8908@proton.me> 1793838136 ... 
>  ... Jesse McMillen <jrm8908@proton.me> 1793751844 -0600	commit: feat: [seal] genesis block (125 records, 28 derived, 38 attested) c52b82516cea187515c41f38a3bc583eb89fb059 2f9ab9a2343002fe6b4246685035e501aaf90b76 ... 

## [[ZeroRecompute]]
verification of a result from its seal without re-running the work; measured first across devices 2026-11 (a15 verified optiplex dossier).
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[NonRecompute]]
mistake-engine cache restore of a previously-solved error instead of re-solving; first live: 2026-12-14 (key d85dbc31e6594b99).
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[ChainHead]]
latest hash binding the sealed sessions ledger; exported as OPENROOT-CHAIN:<head>:rows=<n> QR.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[OTS]]
OpenTimestamps — anchoring sealed receipts to Bitcoin for externally verifiable timestamps.
>  ... block_hash,         "[ots]_timestamp": timestamp,         "popw_thermo_ledger": {"mean_eta": 2.145, "coordination_overhead": 0.0},         "analytical_data": report     }          out ... 
>  ... block_hash, "[ots]_timestamp": timestamp, "popw_thermo_ledger": {"mean_eta": sum(t["eta_ratio"] for t in test_suite) / len ... 

## [[Popw]]
proof-of-physical-work: RAPL-metered energy receipts + OTS timestamps over thermal/compute cycles; a joule is a joule.
>  ... Proof of Physical Work](https://img.shields.io/badge/[PoPW]-8.13M%20ACRE-brightgreen?style=flat-square&logo=bitcoin) | ![Thermal ... 
>  ... 100-tier progressive difficulty validation runner with automated USB/local backup redundancy. * **Thermodynamic [PoPW] Engine**: Quantifies mechanical-to-human operational ... 

## [[Composter]]
the mistake engine: shape-keyed solution cache; recurrence = instant known-fix restore instead of repeat debugging.
> #!/usr/bin/env python3 # SPDX-License-Identifier: GPL-3.0-only """Mistake [composter] v1 — real-time terminal mistake ingestion.

## [[Pulse]]
single-command system health check: git state, vault chain, FTS5 retrieval, pathway chain (bin/pulse.sh).
>  ... fenced markdown wrappers break heredoc pastes (terminator never - stack_gate.sh v2 recovery — unresolved (carried) - quarantine-[pulse]-20260918 branch on ... 
>  ... fenced markdown wrappers break heredoc pastes (terminator never - [ ] stack_gate.sh v2 recovery — unresolved (carried) - [ ] quarantine-[pulse]-20260918 branch on ... 

## [[WorkArea]]
timestamped directory holding one task's run artifacts and receipts.
> #!/usr/bin/env python3 """window_fuse_v1.py - window extraction + isolated fresh-mind fusion [workarea] + Matthew 25:40 floor-lift ... 
>  ... Termux bash history (client-side ssh wrappers), remote [workarea] logs, canary output, bridge cycle logs. Boundary: 24h, approximated by mtime ... 

## [[Vault]]
append-only hash-chained sessions.jsonl intake ledger; mistakes corrected by amendment rows, never rewrites.
>  ... scripts (onepass_v2.sh, agent.sh, etc.)     ├── data/              # Handoffs, [vault] extracts, remine logs     ├── HANDBOOK/          # This guide     ├── reports/           # Generated reports (JSON ... 
>  ... r.returncode})  # [2] FTS5 full-text index over local markdown [vault] (action #3 — executed now) fts = {"files_indexed": 0, "engine ... 

## [[PacketGround]]
sealed bundle consumed on a constrained node with no model or internet; answer-from-packet-only with receipts.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[Agape]]
core value term; original-language word tracked through semantic drift with sha256 etymology chains.
>  ... 20-floorlift 415cefef199f6c5c6657f4e252f955170a2b29b5 bb68b93b61c517f4e0151f10b9d4ff08ff08bc17 refs/tags/v2026.09.21-[agape]-cascade-ledger-discipline 5091c6d2f4591b1edc5f320b2e08a6877e6318d1 78467d3e0e528c6d0c142c2
>  ... 09.20-floorlift bb68b93b61c517f4e0151f10b9d4ff08ff08bc17	refs/tags/v2026.09.21-[agape]-cascade-ledger-discipline 78467d3e0e528c6d0c142c25f4e55f493e129cf4	refs/tags/v2026.09.21-staging ... 

## [[SynergeticCalculus]]
probing compounds whose whole exceeds the sum of parts; the unseen force studied via oscillators and the engine.
> (no corpus evidence indexed — candidate cheater-pod gap)

## [[CredibilityNotes]]
standing record distinguishing measured / sim / design_claim figures; born from the 12.91 kWh resolution (PR #233).
> (no corpus evidence indexed — candidate cheater-pod gap)
