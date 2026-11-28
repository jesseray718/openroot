# OpenRoot: Sealed Tidbits, Verifiable Knowledge, and the Architecture of Trusted Zero-Recompute

*A working white paper and technical thesis on the OpenRoot system — its theory, its current state, its construction path, and its ultimate aim*

Version 1.1 — drafted 2026-11-28; v1.1 applies four corrections from independent cross-checking (Landauer constant re-derivation, payoff basis tag, PR-count scope pinning with pod shas, blake3-column housekeeping) plus two figure-identity fixes caught at landing (Appendix C, items 5–6). Corrections are marked **[v1.1]**. Nothing in this paper is claimed beyond its basis label.

---

## Part I — The Problem

### 1. The condition of personal and cooperative knowledge

Everything a modern person builds — code, notes, plans, lessons, configurations — accumulates as an unbounded, unverifiable mush. Files multiply across machines (an OptiPlex workstation, an Android phone, sdcard backups, GitHub remotes), each duplicated, drifted, half-organized. When a person asks "what do I actually know about X?", the honest answer is a shrug: the knowledge exists somewhere in thousands of files, but it is not *countable*, not *addressable*, and not *trustworthy* — you cannot distinguish the current truth from a stale copy without re-reading everything.

The standard remedies all fail at the same place:

- **Backups** protect bytes, not meaning. A backup cannot tell you which copy is canonical.
- **Search** (grep, FTS) finds text, but cannot prove the found text is intact, current, or relevant.
- **Cloud AI** answers questions but at recurring cost, with no provenance, no offline availability, and total dependence on external infrastructure. Its answers cannot be verified against your actual corpus; they are trusted on the provider's word.
- **Documentation** decays instantly, because documents are copies of knowledge that the source of truth never references back.

The failure common to all four: **trust does not propagate**. Verifying any unit of knowledge requires re-deriving it from scratch, every time, by hand.

### 2. The core thesis

OpenRoot is the proposition that this condition is fixable with a known pattern: **decomposition → independent verification → recombination**.

Break knowledge into small, sealed units ("tidbits"), each carrying cryptographic proof of its own content. Link every unit to its source through Merkle provenance, so any claim can be traced upward to the original state of a repository, a document, a commit. Record every computation in an append-only, hash-chained ledger. Then — and only then — recombine the units: search them, compose them into working systems, measure which combinations yield new capability.

This is not a new pattern. Science institutionalized it (reproducible units of result, verification by replication). Mathematics built on it (lemmas proven once, reused forever). Unix applied it to software (small tools composed by pipes). Git applied it to version history (content-addressed objects, verification by hash). OpenRoot applies it deliberately, locally, and personally — at the scale of one person's accumulated knowledge, on hardware that person owns, with every joule of energy measured.

The payoff structure, argued in detail below (each carries its basis):

1. **Understanding becomes a measurable quantity** — knowledge reduces to a countable set of sealed units with a graph of relations. (*measured*: the harvest, the pod audits)
2. **Trust compresses to O(1)** — one 32-byte Merkle root attests to an entire corpus or a composed system. (*measured*: chain-walks, inclusion-proof sizes in §4)
3. **Retrieval-cost collapses** — a small local model plus a curated evidence packet rivals a frontier model guessing from nothing, at zero API cost, fully offline. **[v1.1]** *basis: `hypothesis_pending_bench`* — the proof obligation is the ten-question bench (Part IV); this paper does not claim it as fact until that bench runs.
4. **Recombination becomes searchable** — the space of useful combinations becomes navigable, which is where novelty comes from. (*design claim, mechanism specified; not yet exercised*)
5. **Degradation becomes graceful** — corruption quarantines a leaf, not a system. (*measured*: held-not-failed replay behavior)

---

## Part II — The Concepts (definitions, precisely)

### 3. Primitives

A **primitive** is the smallest operation a system treats as *given* — the level below which you substitute verification for understanding. Primitives are defined by scope, not size: a CPU's add instruction, Python's dict, a cryptographic hash function, Unix's pipe, or a behavioral rule like "gate first, receipts after" are all primitives at different layers.

The critical property: **algorithms compose primitives, and then become primitives themselves.** Your scorer (FTS5 lookups weighted by 1/(1+hᵢᵗₛ) → top-k selection) is an algorithm built from SQL primitives; once sealed and pinned, it becomes a primitive your replay machinery trusts by hash (`resolver_sha256`). Every layer of OpenRoot operates this way.

**Why cryptographic primitives matter especially:** they are the one class of primitive whose security can be analyzed once and then composed without limit. That is why the layered-hash design works at all:

- **SHA-256** — the external boundary protocol. Git objects, OpenTimestamps (which anchors to Bitcoin, itself SHA-256), any external verifier, evidence snapshots. Slow-ish, universal, non-negotiable at interfaces.
- **BLAKE3** — the fast internal currency. Natively a Merkle tree (chunks its input into 1 KiB blocks, hashes each in parallel, builds a tree over chunk states), giving byte-range proofs and multi-GB/s throughput. Used for per-file tidbit seals (verified: `optiplex_bin.db.cells.blake3` holds real BLAKE3 of file bytes, confirmed 222/222 by probe).
- **BLAKE2b-256** — the pod-cell and ledger-chain hash. Fast, stdlib-available (no pip dependency), configurable; used for `cell_schema.py` chunk hashes and the query_pathways chain. A known naming footgun: the pod `cell` column *mislabels* BLAKE2b-256 as "blake3" while the tidbit DB's blake3 column is truthful — same column name, two algorithms, never to be conflated. **[v1.1]** Housekeeping (Stage 1): the fix is a read-only view or alias column in the *next* pod build; sealed mode-444 pods are never mutated.

### 4. Hashing, Merkle trees, and trust compression

A **hash** is a content fingerprint: same bytes → same digest forever; one changed bit → unrecognizably different digest. It converts *equality of meaning* into *equality of bytes you can check*.

A **Merkle tree** stacks hashes: leaves are hashes of data blocks; each parent hashes its children; the **root** is one digest that secretly describes everything below. Three properties follow:

- **Change detection with locality** — change one leaf, and only its path to the root changes; diffing two roots and walking down locates the change without re-reading the corpus.
- **Proof of inclusion** — log₂(n) sibling hashes prove a given block belongs to a published root. *Measured receipts from the live system:* a 66-entry ledger needs 7 sibling hashes for inclusion; 1,872 entries need 11; the 32,422-cell pod needs 15.
- **Incremental update** — O(log n) to re-seal after one change.

The deep result: **a Merkle root compresses trust from O(everything) to O(1).** One 32-byte number, timestamped via OpenTimestamps into the Bitcoin blockchain, attests "this entire corpus existed, intact, at this time" — verifiable by anyone, forever, without trusting any server. Backups protect data; Merkle roots protect *the knowledge that your data is intact*.

### 5. Ledgers, chains, and receipts

A **hash chain** (OpenRoot's ledger format) links records linearly: each record embeds the hash of the previous one, plus a hash of itself. Tamper-evidence by re-walk: `find_cached` and `openroot_chain_check_v4.py` verify `ledger/query_pathways.jsonl` (66 entries, tip `786e986a…`), `newton_chain.jsonl` (1,872 entries), `popw_thermal.jsonl` (243, mixed-era hash recipes handled per-row), `query_corrections.jsonl` (1 entry, the BLOCK record), all chain-verified OK.

The **claims-merkle receipt envelope** (inherited from agape-primitives' `BENCHMARK_RESULT.json`) extends this: a receipt is a claim list — each claim carrying `name, value, unit, basis, notes` — sealed by a Merkle root over the claims, with a trace Merkle over the run, the backend name, and a timestamp. The `basis` field is the honesty marker: `measured`, `estimate_*`, `landauer_lower_bound`, `derived`, `hypothesis_pending_bench` **[v1.1]** — never silently mixed. (A recovered defect now codified as a rule: a mock-backend run may not carry `basis: measured`.)

**The energy dimension — with the constant stated correctly [v1.1]:**

The Landauer limit is **k_B·T·ln2 ≈ 2.87×10⁻²¹ J per bit erased at 300 K** (1.380649×10⁻²³ J/K × 300 K × ln 2). The October receipt's `landauer_J = 1.326×10⁻¹⁷` is a *per-operation* floor, not the per-bit constant: 1.326×10⁻¹⁷ ÷ 2.87×10⁻²¹ ≈ **4,620 bits (≈ 578 bytes)** — the receipt evidently priced one specific operation (≈4.6 kbit of erasure), which is the correct way to use the bound. Every joule computation is measured above that floor via Intel RAPL counters. Efficiency is `eta = useful_joules / human_joules` — inherited from the recovered cooperation formula: `η_coop = Σ(useful_output_to_least_node) / (human_effort × (1 + extraction_penalty))`. The philosophy is identical: maximize useful output, penalize extraction (of energy, of trust, of rent). **Rule going forward: a Landauer figure must always be quoted with its bit count.**

### 6. Tidbits

A **tidbit** is the smallest self-contained, sealed unit that does one thing, which declares what it needs that is not inside it. (TIDBIT_SPEC v2, current draft.)

- **Sealed**: one file (or chunk) with sha256 + BLAKE3 + size + mtime.
- **Self-contained, one thing**: the heredoc-delivered install script, the chain-walk verifier, the RAPL read wrapper — not 5,000-line programs.
- **Declares its needs**: a dependency notation. This is the hard, unsolved half of the definition — without it, "compilable set" is meaningless.

**The provenance Merkle — original state down to tidbit — is the central structure of the whole design:**

```
LEVEL 0   Original state        GitHub repo @ commit (git SHA-256 objects) ──┐ OTS-anchored
LEVEL 1   Snapshot root         Merkle over per-file SHA-256s               │
LEVEL 2   File identity         per-file BLAKE3 (native chunk-tree: byte-    │
                                 range proofs inside the file for free)      │
LEVEL 3   Tidbit cells           per-tidbit BLAKE3 + sha256 + mtime + tag    │
LEVEL 4   Dependency DAG        S/A/D declarations linking tidbits          │
LEVEL 5   Composed sets         Merkle root over member tidbit SHA-256s ────┘ sealed as one working system
```

Each level verifies independently, and each link is checkable without recompute: a tidbit cites its file; the file cites its snapshot; the snapshot cites its commit; the commit is anchored in Bitcoin time. Change anything anywhere and the path of hashes breaks loudly. **This is "trusted zero-recompute" for the deterministic core: if the inputs' root matches, the output is proven — recompute is skipped, not performed.** (Non-deterministic compute — LLM generation — cannot be *proven* this way; it can only be *sealed with evidence*: the answer, its input citations, and their hashes, replayable and auditable, which is exactly what `evidence_snapshot` implements in the query pipeline.)

The honest limit, stated plainly: cryptography proves identity and integrity; it cannot adjudicate preference or taste. Which tidbit is *better*, which composition is *worth building* — those remain human (or human-delegated, with receipts) decisions. The system's job is to make those decisions cheap and informed, not to make them for you.

### 7. The Source/Action/Destination grammar

Inherited from the recovered *Encyclopedia of Universical Primes* (July 2026): a 36-symbol alphabet (each symbol a semantic charge: VOID through ZEAL, TRUTH/verify, ENERGY/flow, AGAPE/give…), composed into 3-position primes — Source → Action → Destination — yielding 46,656 possible compositions, seeded with 31 verified axiom-mappings ("Love grows the Kingdom" = source AGAPE, action GROW, destination ESTABLISH, axiom: "Power multiplies when distributed").

OpenRoot inherits the *shape*, not the symbolism: every tidbit declares **S:** what it reads, **A:** what it does, **D:** what it feeds. Free-text in Stage 1. This is the dependency notation the definition demands — and it is also the *edge rule* for the synergy graph: **two tidbits connect when one's Destination feeds another's Source.** The composition grammar and the dependency DAG are the same object. That is the design's deepest economy. **[v1.1]** Constraint carried forward: Stage-3 graph closure over free text requires a controlled vocabulary, so the 10–20-file hand-annotation pilot must double as the *vocabulary-seeding exercise* — the annotation decisions themselves are recorded as tidbits.

### 8. The composition ladder

Inherited from `optiplex_bin.db.compounding_log` (verified schema): five named levels — **bits | functions | systems | infrastructure | global**. Knowledge compounds upward through the levels; each promotion is an order-raising (a component expands into sub-components, recursively — the L-system/grammar operation: `a → abc`, where a, b, c are themselves expandable). Crucial properties of uniform recursive expansion:

- **One verification rule at every depth** — the rule that checks composition at level 1 works identically at level 7 (why the chain-walk validates a 1-entry and a 1,872-entry ledger with the same code).
- **Flatten/expand equivalence** — a tree of sealed units and its flattened chain are the same structure in two representations; store one, verify the other (navigable tree for local repair, linear chain for one-pass tip checks).
- **Depth is free; seams and loops are not** — the only real friction in recursive composition lives at component interfaces (typing: does 5's output fit 1's input?) and in loop behavior (emergence: iteration can do what no single pass predicts). Engineering attention belongs there, and nowhere else.

The ladder's five stages map onto OpenRoot's reality: bits = sealed files; functions = the scorer, the chain-walk, the seal; systems = the retrieval pipeline, the sync mesh; infrastructure = the two-machine tailnet with Syncthing and SSH; global = the open, worldwide extension (Part VI).

---

## Part III — What Is Built (verified state, 2026-11-28)

**[v1.1] Figure-integrity rule for this Part: every count carries the artifact identity it was measured on. Where two builds of the same artifact produced different counts, both are cited with their identifiers rather than silently superseded.**

**Machine layer.** optiplex3060 (Ubuntu 24.04, RAPL-metered, Ollama on :11434, Syncthing v2.1.7 freshly migrated to a user unit with all four folders deliberately paused for staged unpause) and a15 (Android/Termux, Tailscale peer 100.74.230.127), joined by a tailnet; connection proven live (SSH round-trips in every session paste).

**Cell sealing.** `bin/cell_schema.py` — chunk-grain cells (level, parent_tid, tid derived from level+kind+parent+salted-body-hash, BLAKE2b-256 body hash, sha256, prev-chain), FTS5 index, verify subcommand, sealed read-only pods (mode 444). Pods, by build (both figures retained with their identities): an earlier build reported **32,170 cells / 1,961 files**; the current production pod `cheatsheets-20261128-045116.pod.sqlite3` (sha256 `b998114370bb90c8…`) reports **32,422 cells / 1,981 files**, AUDIT OK. The delta (+252 cells / +20 files) reflects collector repairs and re-collection between builds; the current pod is authoritative going forward.

**Retrieval pipeline.** `bin/query_pipeline.py` — question → stopword-filtered per-word FTS5 MATCH (top 400, first 40 distinct tids) → reciprocal-weight scoring (1/(1+len(hits)) per word) → top-8 evidence packet (first 300 chars per cell) → local model (qwen2.5:3b default) answers using ONLY that context. **Scorer fidelity verified 24/24** against recorded real routes. Modes: ask / baseline / replay / export. Probe findings: chunk truncation hides ~20% of a typical cell but rarely hides matched words (4/24 cells affected) — chunk size is not the current lever; the flat-tie behavior of the scorer on common words is. Literal-token questions route to own code (verified); natural-language questions tie. Embeddings (sqlite-vec, local generation) are the designated fix for paraphrase recall — deliberately deferred until a real failing question is named.

**Ledgers.** All chains verified (`no broken chain`): query_pathways (66, blake2b256-spaced), newton_chain (1,872, sha256), popw_thermal (243, mixed recipes detected per-row by the v4 checker), query_corrections (1 BLOCK record, validated three independent ways), pathway_cache (5). Replay validation is paranoid by design: held — not silently failed — on any chain break, evidence mismatch, resolver-identity change, or correction-gate conflict; the correction gate itself is SHA-pinned (`692bd1bb…`) inside the pipeline and matches across working tree and origin/main.

**Timestamping.** OpenTimestamps proofs over thermal/ledger cycle tips; 233 Bitcoin-confirmed proofs committed and merged **[v1.1]** (PR #4 in the **openroot-dossier** repo, squash-merged as `bc9a8add` at 2026-11-28T10:37:14Z — API-verified file split: exactly 233 `.ots` proofs plus 235 hourly `tip-*.jsonl` logs under `ledger/receipts/ots/`, the two newest proofs still pending and excluded); hourly tips OTS-stamped by the popw loop; the popw tip double-serves as the .ots filename (each proof stamps that hour's ledger tip — discovered, not designed, and elegant).

**Sync and repo hygiene.** The collector's self-indexing bug (its own question list outranking everything in retrieval) is patched with backup, verification, and auto-revert (dry-run-first script). Syncthing's v1/v2 config collision is resolved with a drop-in override; folders await phased unpause (termlogs48 → openroot → mp38w-wrryj → default; one-way phone→OptiPlex for termlogs48, receive-only on the OptiPlex). **[v1.1]** openroot-dossier main is reconciled to `1ccebd53` (the PR #5 squash for the query-corrections chain), gate and pod hashes pinned and matched, WORK_LOG receipts flowing for every action; openroot main tips at `f5b03d92` (the #168 squash). **[v1.1] Merge record, scope pinned:** four PRs merged through branch-and-squash in the audited window as drafted — openroot #166, #167, #168, plus openroot-dossier #4 (the OTS proofs receipt); openroot-dossier #5 (query-corrections chain) merged the same day at 11:08:02Z and now tips that repo's main; openroot's broader same-day history additionally contains PRs 159–165 — ten overall on openroot. Figures here refer to the audited window unless stated otherwise; no direct-to-main pushes.

**Recovered ancestry (this week's archaeology).** agape-primitives fully recovered from GitHub (commit `702d6354`, clean clone at HEAD): the bootstrap forge (which materializes three packages from embedded templates — the heredoc-as-forging pattern), the 6-nanobot cooperation pipeline (translate→analyze→feedback→synthesize→validate→amplify — the generator/verifier loop in embryo), the claims-merkle receipt format, `landauer_cost`/`measure`/`merkle_root`/`commit`/`raise_order` as named primitives, the φ-scaled cooperation formula, and the sibling `optiplex_bin.db` — 236 file-grain cells (all sha256-distinct, one tag), real BLAKE3 (probe-verified 222/222), unpopulated merkle and synergy_edge tables, and the compounding ladder. Ancestors: the 36-symbol universical grammar with 31 seeded axioms; FUNDAMENTALS.md's five survival pillars (water, fire, shelter, food, health — the physical OpenRoot mission). **The gap between October's artifacts and the current stack is not design — the pieces were never run together.**

**Harvest results (fresh).** Of the 236 October cells: 222 unchanged, 8 changed (matching the 8 locally-modified tracked files), 6 gone (all Syncthing temp files — not real losses), 38 new. All rows accounted. Synergy seeding under recovered rules: **0 edges, honestly earned** — every file's hash is distinct (no content duplication in bin/) and the single constant tag connects nothing. The graph begins when S/A/D declarations exist.

---

## Part IV — What Needs To Be Built (roadmap, in order)

**Stage 0 — Dedupe (cross-device).** One-time, content-hash based, record-only: a15 manifest (sha256 tsv over shared storage, riding SSH since Syncthing is paused) joined against the OptiPlex side, reusing existing hashes (home_file_pod / files_pod) plus an mtime-delta rehash rather than a full re-walk. Deliverable: a finite map of duplicate clusters — canonical copy plus aliases, nothing deleted, everything parked. This is the substrate honesty pass; tidbits born on a deduplicated corpus keep honest counts forever.

**Stage 1 — Tidbitize one repo (openroot first).** TIDBIT_SPEC v2 exists in draft; the missing half is the S/A/D annotation pass — begin with a pilot set of 10–20 high-value files, annotated by hand (the corrections of hand-annotation become the benchmark for any automated extractor later), recording the annotation decisions themselves as tidbits to seed the controlled vocabulary. Populate the merkle table (snapshot roots over per-file SHA-256s, one row per repo state). Housekeeping **[v1.1]**: add the read-only `blake3`-column alias/view at the next pod build (never mutate a sealed pod). Exit test: the query pipeline answers a question about the repo with routes citing tidbits whose provenance verifies repo → commit → file → tidbit.

**Stage 2 — Second repo, unchanged.** aperture-mesh through the identical tidbitizer. Recurrence detection: exact duplicates by BLAKE3 equality, near-duplicates by shingle/FTS similarity. The recurring set across the two repos is the first true tidbit library — expected small and dense (the shared bash-doctrine patterns, the argparse idioms, the sealing routines — visible tonight in the probes already).

**Stage 3 — Dependency closure, smallest version.** Given tidbit T, find the minimal set of tidbits that makes T work — a graph walk over S/A/D edges (now over the seeded controlled vocabulary), polynomial, no NP-hardness. Run on 10 hand-picked tidbits. Target: ONE demonstrated cross-repo synergy — two tidbits never designed to interact, combined, verified working, sealed with a Merkle root over their sha256s and a claims-merkle receipt naming its energy cost.

**Stage 4 — Synergy search — only after "outcome" is defined.** The naive objective ("most tidbits") is a garbage magnet: size-maximization rewards disconnected trivia and dependency-chain bloat. The correct objective is **marginal synergy: most new reachable, previously-unreachable outcomes per unit of added complexity.** The complexity denominator is pinned **[v1.1]**: **joules, measured via RAPL**, is primary — the system already speaks that currency — with sealed bytes as secondary. An outcome must be concrete (a test passes; a question answers with verified provenance; a script runs end-to-end). Until "outcome" is defined, the optimizer stays unbuilt — a synergy search with a bad objective confidently produces noise with receipts attached.

**Standing audits (continuous thereafter).** Never-selected tidbits (redundant → merge; stale → retire with receipt; orphaned → supply the missing dependency) and often-selected-but-failing tidbits (weak load-bearing knowledge → a prioritized, evidence-generated study list). The repo green-sweep philosophy, applied to knowledge itself.

**Deferred until measured failure: embeddings.** sqlite-vec + local embedding generation, fused-rank with FTS5, for paraphrase recall. Everything above works without it.

**Bench (the proof obligation, gated separately).** The ten-question answer-quality bench on the new pod, honest floors, energy-accounted — the experiment that converts Payoff #3 from `hypothesis_pending_bench` to `measured`. Necessary before any public claim, and before this paper is cited as established rather than argued.

---

## Part V — How It All Ties Together

Walk one question through the whole system, and every layer pays off at once:

*"How do I structure bash install scripts?"*

1. The **pipeline** scores your question per-word against the FTS5 index over sealed cells and retrieves your own gate scripts (`stack_gate.sh`, `rebuild_core_workflow.sh` — verified live tonight: 4 of 8 top cells were own code).
2. Each retrieved cell carries a **tid** — a hash derived from its content and its parent — so the answer cites evidence that *verifies against the pod by hash*, not by trust.
3. The answer, its route, its evidence snapshot, its model, its measured joules, and its runtime seal into the **ledger** as one append-only record, chained to every prior record.
4. Periodically the **OTS** loop stamps the ledger's tip into Bitcoin, making the entire history of questions-and-answers externally, permanently timestamped.
5. Tomorrow, the same question **replays from cache** — zero recompute, zero regeneration, the sealed answer returned with `evidence_integrity: MATCHED_AT_REPLAY` after the chain, the evidence hashes, and the pinned resolver identities all re-verify in milliseconds.
6. Over months, the tidbit layer beneath it converts the corpus into units with S/A/D declarations, so the same retrieval question now navigates a **synergy graph** — and "which of my practices appear in both the bash doctrine and the Python doctrine?" becomes a query instead of an intuition.

That is the compounding design: **each layer converts a trust obligation into a hash check, and each hash check is reusable by every layer above it.** Hashing feeds sealing; sealing feeds retrieval provenance; provenance feeds receipts; receipts feed chains; chains feed Merkle roots; roots feed external anchoring; and the whole apparatus feeds the one economic claim that makes local AI viable: *the cheapest trustworthy answer is one you never have to recompute or re-verify by hand* — a claim this paper itself carries as `hypothesis_pending_bench`.

---

## Part VI — The Ultimate Vision

The long arc, stated honestly with its limits:

**Personally:** a lifetime of knowledge as one sealed, countable, recombineable asset. Quiz tools, retrieval, sealing, verification, and composition all operate on the same unit — the moment tidbits become the shared currency, the proliferating tools collapse into facets of one system (tool sprawl is the symptom of a missing atom; the atom is the tidbit). Every answer verifiable, every combination receipted, every capability measurable in joules-per-outcome — an energy-rationed epistemology on meters you own.

**Cooperatively:** sealed tidbits as universal objects, Merkle roots as universal citations. Any two parties can exchange knowledge with integrity guaranteed by hashes rather than reputation. Forks and rankings choose; cryptography proves. The same dynamic that lets you delegate to an AI assistant today — hand it a sealed substrate, verify its output against roots, trust the hashes not the agent — extends to any number of collaborators. That inverts the chronic AI-compliance problem: instructions can be misheard; roots cannot.

**Globally (the North Star, not the next sprint):** deterministic computation trusted without recompute (content-addressed, Nix-style — your ledger and pods already implement the essence), knowledge contributions accumulating the way open source does, but with every artifact self-verifying and every claim citing its root — "GitHub, but nothing can rot unnoticed." Worldwide cooperation on one shared build, with the energy ledger making contribution honest and extraction visible. The permanent limits are respected by design: nondeterministic intelligence is sealed-with-evidence, never proven; preference adjudication stays human; and the local instance is deliberately built as *the same code with more peers* — which is precisely why getting the atom right matters more than any single feature.

**And beneath the computing, the physical mission it serves:** shelter, heat, and compute — the five survival pillars, aerocement panels with opencell airflow, geodesic geometry, thermal mass, stack-effect capture — civilization-restructuring capability assembled the same way the knowledge layer is: from minimal proven units, verified, combined, sealed. The Merkle tree from an original state down to a tidbit is the same pattern whether the tidbit is a bash idiom or a ferrocement mix proportion. **Decomposition-verification-recombination is the only known pattern that lets trust grow faster than the thing being trusted** — and it works identically at the scale of one person, one homestead, or one civilization rebuilding its knowledge commons from sealed, honest parts.

---

## Appendix A — Doctrine (the operating rules that made the above buildable)

1. Gate first, receipts after (dry-run defaults; explicit apply; WORK_LOG receipts).
2. Never destroy — park, move-aside, supersede (vN+1), conflict files never auto-merged.
3. No pushed-history rewrites; ledgers append-only.
4. Payload never in git; tips and receipts in git, growing data outside.
5. Verify after write: syntax gates, hash comparisons, auto-revert from backup.
6. No machine-absolute paths in public files; roots derived from `Path(__file__)`.
7. Measured energy (RAPL) and external time (OTS) on every consequential computation.
8. Offline-first; the cloud is an optional accelerant, never a dependency.
9. One stage at a time; each exits with a working artifact and a receipt before the next begins.
10. Every hash claim names its algorithm; every receipt names its basis; every UNVERIFIED stays UNVERIFIED until a probe or paste resolves it.
11. **[v1.1]** Every countable figure cites the artifact identity (sha, commit, build) it was measured on.
12. **[v1.1]** Every Landauer figure is quoted with its bit count; per-operation floors are never misquoted as per-bit constants.

## Appendix B — Lineage table (September 2026 → present)

| Layer | Recovered ancestor | Current descendant |
|---|---|---|
| Grammar | 36 symbols × 3 positions, 31 seeded axioms | S/A/D dependency notation |
| Cells | `optiplex_bin.db` (236 file-grain cells, real BLAKE3) | `cell_schema.py` pods (32k chunk cells) |
| Sealing | `commit()`, claims-merkle envelope | `seal_append`, query_pathways chain |
| Energy | `landauer_cost`, `measure`, cooperation η | RAPL + popw + OTS + eta receipts |
| Composition | `raise_order`, fractal levels, compounding ladder | tidbit stacking, S/A/D closure (Stage 3) |
| Cooperation | 6-nanobot pipeline, 1.88x mock synergy | generator/verifier autodossier (real models) |
| Security | five pillars, fusion protocol | the physical OpenRoot mission |

## Appendix C — [v1.1] Correction log

1. **Landauer constant** (hard error in v1.0): v1.0 quoted k_B·T·ln2 as ≈1.3×10⁻¹⁷ J/bit; correct value is ≈2.87×10⁻²¹ J/bit at 300 K. The v1.0 figure was the October receipt's *per-operation* floor (≈4,620 bits erased), misquoted as the per-bit constant. §5 rewritten; headroom statement removed in favor of the receipt's actual basis; doctrine rule A.12 added.
2. **Payoff #3 basis** (soft): retrieval-cost-collapse was stated as achieved; now tagged `hypothesis_pending_bench` in §2 and §5 of Part V, with the bench named as the conversion experiment.
3. **PR-count scope** (soft): "four PRs merged" now pinned to the audited window including OTS PR #4, with the wider ten-PR history (159–168) noted; pod cell counts now cite both builds by identity (32,170/1,961 earlier; 32,422/1,981 in pod `b998114370bb90c8…`), rule A.11 added.
4. **blake3-column fix** promoted from implicit to explicit Stage-1 housekeeping (read-only view/alias at next pod build; sealed pods never mutated).
5. **Unit slip caught at landing [v1.1]**: §5 glossed the per-operation floor as "~4.6 kB"; 4,620 bits ≈ 4.6 kbit ≈ 578 bytes — kilobits, not kilobytes (8× off). Fixed at landing.
6. **Repository attribution caught at landing [v1.1]**: the OTS receipts PR is #4 on **openroot-dossier**, not openroot (openroot has no PR or issue #4, and `bc9a8add` is not an openroot commit — it is the dossier squash `bc9a8addb3032569a4883641f7ebc41dec94bb29`, merged 2026-11-28T10:37:14Z; file split API-verified at exactly 233 `.ots` + 235 tip logs = 468). The `1ccebd53` main tip is openroot-dossier's (PR #5 squash); openroot main tips at `f5b03d92` (#168 squash). §5 timestamping and the Part III merge record now name each repo and artifact identity (rule A.11).

*Nothing in this paper was invented from nothing. Every design decision cites its ancestor or is flagged NEW — and every error is logged, not quietly patched — which is itself the doctrine.*
