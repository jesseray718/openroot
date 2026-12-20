# OpenRoot

<!-- BEGIN:VERIFIED-RECEIPTS -->
## Verified Receipts & Merge Status (2026-12-19)
- **Mainline:** `main` synced with `origin/main` at `34fd4491b3b9894fbc778e7581044df5c504c8cf` (PR `#258` squash-merged); `ledger/newton_chain.jsonl` verified through `block_id: 2566` (`9092988dd979`).
- **Flagship pod:** `~/openroot/pods/cells.pod.sqlite3` (`pragma quick_check` ok, `page_count: 69673`, `freelist: 0`, SHA-256 `1ade0ee0b5a2e182581c1ba24cd6cb5ada3936e88e9021616d98a88983ebe0b1`).
- **Bundles & offloads:** `grant-bundle-v2-20261220T011426Z.tar.gz` (`24c52170...`), `README.consolidated.md` (`829a17ba...`), `golden-attic-v1-20261219T225818Z.tar.zst` (`53b50ac6...`), `openroot-untracked-20261219T231111Z.tar.zst` (SHA-256 + `zstd -t` OK).
- **Retrieval gate:** `grade-lift-1a` mean `0.517` across 26 golden pods (`>= 0.500` threshold).
- **Boundary:** Integrity hashes and ledger chains prove byte continuity and ordering, not physical, thermal, or factual proof.
<!-- END:VERIFIED-RECEIPTS -->


**AeroCement Commons: open research into whether low-cost foamed cement can
make locally buildable shelter and passive thermal systems practical.**

We publish designs, tests, and failures so others can reproduce and improve
them. OpenRoot is the evidence infrastructure: local-first knowledge pods,
full-text search, and hash-chained receipts so every result can be traced to
its sources and checked on your own machine.

**Current stage: promising concepts and preliminary work. Material properties
and system performance still need independent testing — see the
[claims table](docs/CLAIMS_TABLE.md).**

## Start here
- [Research brief](docs/RESEARCH_BRIEF_AEROCEMENT.md) — the one-page summary of hypothesis, first experiment, and help requested
- [Claims table](docs/CLAIMS_TABLE.md) — what is external, observed, hypothesis, or replicated
- [Operating manual](docs/OPERATING_MANUAL_v1.md) — run the local pod/search/verify workflow
- [Whitepaper](docs/) — full architecture

## Path
**Materials research -> tested components -> tested thermal system -> open designs others can adapt**

Anyone can: **[See the experiment](docs/RESEARCH_BRIEF_AEROCEMENT.md)** /
**[Help test it](https://github.com/jesseray718/openroot/issues)** / **[Explore the long-term vision](docs/)**

---


Local-first knowledge pods: SHA-256-sealed corpora, FTS5 + Nomic hybrid retrieval, grounded local-model answers, correction-ledger evaluation.

Site: [OpenRoot overview](https://jesseray718.github.io/openroot/) · [Open the OpenRoot Chain Viewer](https://screenshot-to-scene-9489.lovable.app)

## Why it matters

OpenRoot pairs a receipts-first knowledge commons (sealed, chained, FTS-searchable pods) with
open hardware for shelter: the Closed Thermal Loop - desiccant-dried air through a wet
open-cell aerocement labyrinth into cold storage, through a solar absorber panel or a
black-locust rocket mass heater into hot storage, pumped by nothing but stack effect.
basis=design_intent; measurement protocols in docs/research/.

## What OpenRoot is

One trunk for shelter, heat, and compute you can stand up on a phone and a used PC:

- **Compute** — a local 7B coder runs on an OptiPlex; the phone (Termux) is the client over a Tailscale SSH tunnel. No cloud inference, ever. Inference passes through a sealed pathway ledger (plan - execute - verify - seal).
- **Proof-of-physical-work** — an append-only, hash-linked JSONL ledger. Seals are verified in microseconds; work is only recomputed on seal failure. `v1.2.1-popw-ledger`.
- **Mesh** — two-node Syncthing v2 mesh (a15 + OptiPlex) over the tailnet, per-file BLAKE3 seals planned, SQLite pod index derived locally per node (never synced). Transport carries payloads; the ledger carries truth.
- **Release rail (dossier doctrine)** — every commit passes the gate first: `bash -n` on scripts, `py_compile` on Python, first-principles table drift checks. Receipts (GATE_RECEIPT.txt, BUILD_STATUS.md, append-only WORK_LOG.md) ship with the tree. No history rewrites.
- **Thermal layer** — AeroCement open-cell mixes, Carnot/Stirling delta-T bounds, wet-bulb limits, earth-battery sizing, and cardboard geodesic formwork — all stdlib-only Python, all gated, all in `tools/`.

## The one metric

eta = useful_joules / human_joules

If a component does not raise that ratio, it is archived or pinned — not featured.

## Spokes

Spokes derive from `openroot-canon` (the whole-goal constitution). Do not clone everything:

| Need | Repo |
|---|---|
| Engineering hub | `openroot` (this repo) |
| Dashboard | `canonical` (pins only) |
| Stack template | `openroot-spoke-template` |
| Operator kit | `wisdom-scaffold` |
| Sealed mesh + thermal | `aperture-mesh` |
| Thesis | `openroot-thesis` |

## License

GPL-3.0. This is a public workshop, not a product funnel.

<!-- BEGIN:REPO-MAP (generated) -->
## Reproduce

```bash
git clone --depth 1 https://github.com/jesseray718/openroot.git
cd openroot
pip install --require-hashes -r requirements-ci.txt
bash scripts/verify.sh
bash scripts/demo.sh
```

verify.sh runs a Python parse check and the same test commands as CI.

Tracked files: 1759.

## Layout

| Path | Files |
|---|---|
| `(root)` | 73 |
| `.github` | 18 |
| `ai_pipeline` | 2 |
| `analysis` | 47 |
| `archive` | 4 |
| `bench` | 66 |
| `bin` | 364 |
| `canon` | 1 |
| `commons` | 4 |
| `components` | 4 |
| `context_bridge` | 71 |
| `crypto` | 5 |
| `data` | 55 |
| `db` | 1 |
| `dist` | 16 |
| `docs` | 41 |
| `emergence` | 2 |
| `examples` | 7 |
| `harvest` | 1 |
| `inbox` | 1 |
| `ledger` | 844 |
| `lessons` | 1 |
| `lib` | 5 |
| `oscillator` | 4 |
| `outbox` | 2 |
| `receipts` | 7 |
| `reports` | 50 |
| `research` | 1 |
| `scripts` | 7 |
| `sessions` | 11 |
| `site` | 1 |
| `tests` | 15 |
| `tmp` | 1 |
| `tools` | 6 |
| `wiki` | 4 |
| `workareas` | 17 |

## Documents

- [AEROCEMENT_COMMONS.md](docs/AEROCEMENT_COMMONS.md)
- [ANSWER-LOOP-SPEC.md](docs/ANSWER-LOOP-SPEC.md)
- [BLOCKCHAIN-OF-CONTRIBUTIONS.md](docs/BLOCKCHAIN-OF-CONTRIBUTIONS.md)
- [Breathing_Cascade_Spec_v1.1.md](docs/Breathing_Cascade_Spec_v1.1.md)
- [CLAIMS-AND-EVIDENCE.md](docs/CLAIMS-AND-EVIDENCE.md)
- [ERRATA-action-chain-20261206.md](docs/ERRATA-action-chain-20261206.md)
- [LIVE_FRONT_DOOR.md](docs/LIVE_FRONT_DOOR.md)
- [MANUAL_v1.md](docs/MANUAL_v1.md)
- [NEWTON_CHAIN.md](docs/NEWTON_CHAIN.md)
- [OPENROOT_PIPELINE_USER_MANUAL.md](docs/OPENROOT_PIPELINE_USER_MANUAL.md)
- [README.draft.md](docs/README.draft.md)
- [REGENERATIVE-COMMONS.md](docs/REGENERATIVE-COMMONS.md)
- [STATUS-2026-11-23.md](docs/STATUS-2026-11-23.md)
- [SYSTEM-QUESTIONS-2026-11-23.md](docs/SYSTEM-QUESTIONS-2026-11-23.md)
- [TIDBIT_SPEC.md](docs/TIDBIT_SPEC.md)
- [WHITEPAPER_TAC_H.md](docs/WHITEPAPER_TAC_H.md)
- [WHITEPAPER_v1.4.md](docs/WHITEPAPER_v1.4.md)
- [WHITEPAPER_v1.5.md](docs/WHITEPAPER_v1.5.md)
- [2026-11-22-cell-fast-path.md](docs/benchmarks/2026-11-22-cell-fast-path.md)
- [2026-11-22-chain10-a15-replay.md](docs/benchmarks/2026-11-22-chain10-a15-replay.md)
- [EVIDENCE_STATUS.md](docs/h003_evidence/EVIDENCE_STATUS.md)
- [ELEMENTS.md](docs/newton_chain/ELEMENTS.md)
- [INFERENCE_RULES.md](docs/newton_chain/INFERENCE_RULES.md)
- [README.md](docs/newton_chain/README.md)
- [bash_install_scripts_notes.md](docs/notes/bash_install_scripts_notes.md)
- [part_ix_addendum.md](docs/part_ix_addendum.md)
- [COMPILED_DOSSIER_V2.md](docs/recovery/COMPILED_DOSSIER_V2.md)
- [argf-durability.md](docs/research/argf-durability.md)
- [cardboard-membrane.md](docs/research/cardboard-membrane.md)
- [cascade-heatbalance.md](docs/research/cascade-heatbalance.md)
- [cloud9-relay.md](docs/research/cloud9-relay.md)
- [dish-mesh-reflector.md](docs/research/dish-mesh-reflector.md)
- [double-skin-catenary.md](docs/research/double-skin-catenary.md)
- [labyrinth-cooling.md](docs/research/labyrinth-cooling.md)
- [opencell-absorber.md](docs/research/opencell-absorber.md)
- [thixo-foam.md](docs/research/thixo-foam.md)
- [FINDINGS.md](docs/session-20261116/FINDINGS.md)
- [production-ingestion-integration.md](docs/status/production-ingestion-integration.md)
- [OPENROOT_PROJECT_SURVEY_20261105.md](docs/survey/OPENROOT_PROJECT_SURVEY_20261105.md)

Removed material is preserved at tags: `archive/attic-20261207-0336`, `archive/proposal-whitepaper-v1`, `archive/prune-20261207-0507` (see `git tag -l 'archive/*'`).
<!-- END:REPO-MAP -->

## Recent Milestones
### 2026-12-13
- Offline operating manual v1 + QR bootstrap v2 (chain head=195ab97ff74c7aaa rows=45)


### 2026-12-10
**FULLY OPERATIONAL TWO-NODE VERIFIED SYSTEM + PUBLIC FRONT DOOR**

- Session chain live: 11 rows INTACT, head `bdc34af5...` — same chain verified by **three independent implementations** (Python sealer on OptiPlex, JS/blakejs viewer, a15 phone verifier). Live vectors from the real chain are merged as tests in the chain-viewer repo.
- Offline answering on the phone: 8 sealed golden packets, hash-verified, answer lookups with **zero model, zero internet**.
- Energy-measured AI: RAPL-metered (~12–16 kJ per local model call); hybrid routing proven — FTS5 bot beats the local 7B model on lookups at ~0 J (graded 0.33 vs 0.00; honestly below gate, v3 rerun queued).
- QR bootstrap camera-verified cross-phone; OpenTimestamps receipts pending Bitcoin confirmation.
- Inter-AI meta-workflow published (PR #221): any AI, any person, can run the intake/convergence protocol.

## Glossary

New to the vocabulary? Start at [docs/GLOSSARY.md](docs/GLOSSARY.md) — every term, plain language, evidence-quoted.
