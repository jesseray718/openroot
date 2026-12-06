# OpenRoot: Sealed Tidbits, Verifiable Knowledge, and the Architecture of Trusted Zero-Recompute

Version 1.3 — drafted 2026-11-28; v1.2 and v1.3 revisions dated 2026-11-29. A working white paper and technical thesis on the OpenRoot system: its theory, its verified state, its construction path, and its ultimate aim. Basis labels and the correction log (Appendix C) are normative for this document: nothing here outranks its stated basis.

## Abstract

OpenRoot is a local, hash-anchored architecture for turning accumulated personal knowledge into sealed, verifiable, recombineable units. It decomposes files and practices into tidbits, links them through Merkle provenance from original repo state down to the unit and back up to composed-set roots, records computations in append-only hash-chained ledgers, and anchors ledger tips externally via OpenTimestamps. It distinguishes measured results from estimates, hypotheses, and design claims — and it is explicit that hashes prove integrity and provenance, never truth or value. Its goal is not to replace human judgment, but to make knowledge countable, addressable, replayable, and auditable on hardware the user controls.

**OpenRoot is the infrastructure layer of AeroCement Commons**, an open fabrication platform and a permanent registry of open designs. Tidbits are the registry's atoms: sealed, parametric units whose lineage, receipts, and corrections are checkable. Hashes prove integrity and provenance, never truth. Physical claims about AeroCement move from reasoned to measured only by instrumented test and sealed receipt.

---

## Part I — The Problem

### 1. The condition of personal and cooperative knowledge

Everything a modern person builds — code, notes, plans, lessons, configurations — accumulates as an unbounded, unverifiable mush. Files multiply across machines (an OptiPlex workstation, an Android phone, sdcard backups, GitHub remotes), each duplicated, drifted, half-organized. When a person asks "what do I actually know about X?", the honest answer is a shrug: the knowledge exists somewhere in thousands of files, but it is not *countable*, not *addressable*, and not *trustworthy* — you cannot distinguish the current truth from a stale copy without re-reading everything.

The standard remedies, in their common forms, fail at the same place:

- **Backups** protect bytes, not meaning. A backup cannot tell you which copy is canonical.
- **Search** (grep, FTS) finds text, but cannot prove the found text is intact, current, or relevant.
- **Cloud AI** answers questions but at recurring cost, with no provenance, no offline availability, and total dependence on external infrastructure. Its answers cannot be verified against your actual corpus; they are trusted on the provider's word.
- **Documentation** decays instantly, because documents are copies of knowledge that the source of truth never references back.

The failure common to all four: **trust does not propagate**. Verifying any unit of knowledge requires re-deriving it from scratch, every time, by hand.

### 2. The core thesis

OpenRoot is the proposition that this condition is fixable with a known pattern: **decomposition → independent verification → recombination**.

Break knowledge into small, sealed units ("tidbits"), each carrying cryptographic proof of its own content. Link every unit to its source through Merkle provenance, so any claim can be traced upward to the original state of a repository, a document, a commit. Record every computation in an append-only, hash-chained ledger. Then — and only then — recombine the units: search them, compose them into working systems, measure which combinations yield new capability.

This is not a new pattern. Science institutionalized it (reproducible units of result, verification by replication). Mathematics built on it (lemmas proven once, reused forever). Unix applied it to software (small tools composed by pipes). Git applied it to version history (content-addressed objects, verification by hash). OpenRoot applies it deliberately, locally, and personally — at the scale of one person's accumulated knowledge, on hardware that person owns, with every joule of energy measured.

The payoff structure (each carries its basis):

1. **Understanding becomes more measurable**: knowledge is represented as a countable set of sealed units with a graph of relations, making coverage, provenance, and reuse auditable. (*measured*: the harvest, the pod audits)
2. **Trust verification compresses to O(1) in data size**: one 32-byte root, plus the verification rules and anchor, can attest to a large corpus or composed system. It does not remove cryptographic, manifest, or anchoring assumptions; it makes those assumptions compact and reusable. (*measured*: chain-walks; proof sizes in §4)
3. **Retrieval-cost collapses** — a small local model plus a curated evidence packet rivals a frontier model guessing from nothing, at zero API cost, fully offline. *basis: `hypothesis_pending_bench`* — the ten-question bench described in Appendix F is its **specification; the bench itself is not yet written** (the repo's existing `PODBENCH` is a different, destructive 100-question script and does not satisfy this obligation). This paper does not claim Payoff #3 as fact until the Appendix-F bench runs.
4. **Recombination becomes searchable** — the space of useful combinations becomes navigable, which is where novelty comes from. (*design claim, mechanism specified; not yet exercised*)
5. **Degradation becomes graceful** — corruption quarantines a leaf, not a system. (*measured*: held-not-failed replay behavior)

---

## Part II — The Concepts (definitions, precisely)

### 3. Primitives

A **primitive** is the smallest operation a system treats as *given* — the level below which you substitute verification for understanding. Primitives are defined by scope, not size: a CPU's add instruction, Python's dict, a cryptographic hash function, Unix's pipe, or a behavioral rule like "gate first, receipts after" are all primitives at different layers.

The critical property: **algorithms compose primitives, and then become primitives themselves.** Your scorer (FTS5 lookups weighted by 1/(1+hᵢᵗₛ) → top-k selection) is an algorithm built from SQL primitives; once sealed and pinned, it becomes a primitive your replay machinery trusts by hash (`resolver_sha256`). Every layer of OpenRoot operates this way.

**Why cryptographic primitives matter especially:** they are the one class of primitive whose security can be analyzed once and then composed without limit. That is why the layered-hash design works at all:

- **SHA-256** — the external boundary protocol. Git objects, OpenTimestamps (which anchors to Bitcoin, itself SHA-256), any external verifier, evidence snapshots. Universal, non-negotiable at interfaces.
- **BLAKE3** — the fast internal currency. Natively a Merkle tree over 1 KiB chunks, making byte-range proofs natural and efficient **when the relevant tree nodes are retained or can be recomputed**; a stored file root alone proves file identity, not ranges. Used for per-file tidbit seals (verified: `optiplex_bin.db.cells.blake3` holds real BLAKE3 of file bytes, confirmed 222/222 by probe).
- **BLAKE2b-256** — the pod-cell and ledger-chain hash. Fast, stdlib-available (no pip dependency), configurable; used for `cell_schema.py` chunk hashes and the query_pathways chain. Known naming footgun: the pod `cell` column *mislabels* BLAKE2b-256 as "blake3" while the tidbit DB's blake3 column is truthful — same column name, two algorithms, never conflated. Remediation (Stage 1 housekeeping): new pods use `hash_algo`/`hash` columns with the algorithm named; sealed mode-444 legacy pods get a read-only compatibility view exposing the column under its true name — never a second misleading alias, and never a mutation.

**Digest-flow rule (normative).** Every Merkle construction must state which digest is hashed into which parent: pod-cell Merkle trees hash BLAKE2b-256 leaf digests; tidbit file-grain Merkle trees hash BLAKE3 digests; composed-set roots hash member SHA-256s. Roots of different algorithm-families are never intermixed without an explicitly recorded transcode step.

### 4. Hashing, Merkle trees, and trust compression

A **hash** is a content fingerprint: same bytes → same digest forever; one changed bit → unrecognizably different digest. It converts *equality of meaning* into *equality of bytes you can check*.

A **Merkle tree** stacks hashes: leaves are hashes of data blocks; each parent hashes its children; the **root** is one digest that describes everything below. Three properties follow:

- **Change detection with locality** — change one leaf, and only its path to the root changes; diffing two roots and walking down locates the change without re-reading the corpus.
- **Proof of inclusion** — at most ⌈log₂(n)⌉ sibling hashes prove a leaf belongs to a published root (binary trees; exact count depends on tree shape and padding). *Measured receipts from the live system:* a 66-entry ledger needs 7 sibling hashes; 1,872 entries need 11; the 32,422-cell pod needs 15.
- **Incremental update** — O(log n) to re-seal after one change.

The deep result: **a Merkle root compresses integrity verification to O(1) in data size.** One 32-byte root, plus the manifest and verification rules, attests a large corpus or composed system. When the root is computed over a complete canonical manifest of the corpus — the manifest defines the leaf universe — and anchored via OpenTimestamps into the Bitcoin blockchain, it provides a permanent, externally checkable statement that the defined corpus existed, intact, at that time. The root does not remove all assumptions — hash algorithm, manifest definition, anchoring, and verifier integrity still matter — but it makes those assumptions compact, reusable, and independently checkable. Backups protect data; a well-formed anchored root protects *the knowledge that your data is intact*.

**Manifest rule (normative).** Every snapshot/pod/corpus root must be accompanied by a manifest record defining: `manifest_version, artifact_type, repo, commit, file_list_algo (sorted_by_path), hash_algo, leaf_schema, merkle_algo, root`. The claim "the corpus is intact" always means "the leaf set defined by this manifest is intact."

### 5. Ledgers, chains, and receipts

A **hash chain** (OpenRoot's ledger format) links records linearly: each record embeds the hash of the previous one, plus a hash of itself. Chain verification is a *time-stamped measurement*, not a permanent status: **at the 2026-11-28 audit**, `openroot_chain_check_v4.py` verified `ledger/query_pathways.jsonl` (66 entries, tip `786e986a…`), `newton_chain.jsonl` (1,872 entries), `popw_thermal.jsonl` (243, mixed-era hash recipes detected per-row), `query_corrections.jsonl` (1 entry, the BLOCK record), and pathway_cache (5), all OK. Replay validation is paranoid by design: held — not silently failed — on any chain break, evidence mismatch, resolver-identity change, or correction-gate conflict; the correction gate itself is SHA-pinned (`692bd1bb…`) and matches across working tree and origin/main.

**Ledger canonicalization (normative).** Every ledger row specifies: field order, canonical JSON encoding, timestamp format, `hash_recipe` (e.g. `blake2b256_v1`, `sha256_v1` — mandatory, since chains span eras with different recipes), `prev_hash`, and `self_hash`. Mixed-era chains verify per-row against each row's declared recipe.

The **claims-merkle receipt envelope** (inherited from agape-primitives' `BENCHMARK_RESULT.json`): a receipt is a claim list — each claim carrying `name, value, unit, basis, notes` — sealed by a Merkle root over the claims, with a trace Merkle over the run, the backend name, and a timestamp. The `basis` field is the honesty marker: `measured`, `estimate_*`, `landauer_lower_bound`, `derived`, `hypothesis_pending_bench` — never silently mixed. (A recovered defect now codified: a mock-backend run may not carry `basis: measured`.)

**Energy accounting — modular, not one ratio:**
- `rapl_joules`: measured device energy (RAPL counters).
- `landauer_bits` / `landauer_J`: theoretical erasure lower bound, always quoted with its bit count **and its temperature**. The Landauer limit is k_B·T·ln2 ≈ **2.85×10⁻²¹ J per bit at 298.15 K** (2.87×10⁻²¹ at 300 K). The October receipt — taken at 298.15 K, its own declared room temperature — carries `landauer_J = 1.3262×10⁻¹⁷` as a *per-operation* floor: 1.3262×10⁻¹⁷ ÷ 2.8533×10⁻²¹ ≈ **4,648 bits (581 bytes)**. Read it as pricing an operation erasing ≈4,648 bits, never as the per-bit constant.
- `useful_output`: a defined concrete outcome (verified answer, sealed artifact, passing test).
- `human_effort`: minutes, with its own basis (`measured` or `estimate_manual`), kept separate from physical joules.
- The inherited cooperation formula `η_coop = Σ(useful_output_to_least_node) / (human_effort × (1 + extraction_penalty))` is philosophy expressed as arithmetic: maximize useful output, penalize extraction. Physical and human costs are tracked as separate terms, never collapsed into one ambiguous ratio.

### 6. Tidbits

A **tidbit** is the smallest self-contained, sealed unit that does one thing, which declares what it needs that is not inside it. (TIDBIT_SPEC v2.)

- **Sealed**: one file (or chunk, or canonical record) with sha256 + BLAKE3 + size + mtime.
- **Self-contained, one thing**: the heredoc-delivered install script, the chain-walk verifier, the RAPL read wrapper — not 5,000-line programs.
- **Declares its needs**: a dependency notation — the hard, unsolved half of the definition.

**The provenance Merkle — original state down to tidbit — is the central structure of the whole design:**

```
LEVEL 0   Original state        GitHub repo @ commit (git SHA-256 objects) ──┐ OTS-anchored
LEVEL 1   Snapshot root         Merkle over per-file SHA-256s (manifest-     │
                                 defined leaf universe)                      │
LEVEL 2   File identity         per-file BLAKE3 (chunk-tree; range proofs    │
                                 need retained/recomputable tree material)   │
LEVEL 3   Tidbit cells           per-tidbit BLAKE3 + sha256 + mtime + tag    │
                                 (BLAKE2b-256 only inside legacy pod cells)  │
LEVEL 4   Dependency DAG        S/A/D declarations linking tidbits          │
LEVEL 5   Composed sets         Merkle root over member tidbit SHA-256s ────┘ sealed as one working system
```

**What each level verifies, and what "trusted zero-recompute" means — precisely:** for a *pinned deterministic function*, if the code hash, input root, environment pin, and output root all match a previously verified result, the system can skip recomputation and accept the cached output. This replaces expensive recomputation with cheap verification of identity and integrity. It proves: the output came from this code, over these inputs, in this environment. It does **not** prove semantic correctness, optimality, truth, or value.

Non-deterministic compute — including LLM generation — cannot be proven by input-root matching alone. It is **sealed with evidence**: the prompt, model identity, context hashes, answer hash, measured energy, timestamp, and replay result. This makes the generation auditable and reproducible in a bounded sense, not semantically proven. This is exactly what `evidence_snapshot` implements in the query pipeline.

The honest limit, stated plainly: cryptography proves identity and integrity; it cannot adjudicate preference or taste. Which tidbit is *better*, which composition is *worth building* — those remain human (or human-delegated, with receipts) decisions.

### 7. The Source/Action/Destination grammar

Inherited from the recovered *Encyclopedia of Universical Primes* (July 2026): a 36-symbol alphabet (each symbol a semantic charge: VOID through ZEAL, TRUTH/verify, ENERGY/flow, AGAPE/give…), composed into 3-position primes — Source → Action → Destination — yielding 46,656 possible compositions, seeded with 31 verified axiom-mappings.

OpenRoot inherits the *shape*, not the symbolism: every tidbit declares **S:** what it reads, **A:** what it does, **D:** what it feeds. The edge rule for the synergy graph: **two tidbits connect when one's Destination feeds another's Source.** The composition grammar and the dependency DAG are the same object — the design's deepest economy.

**Controlled vocabulary constraint (normative).** Free-text S/A/D fragments across repos; Stage-3 graph closure over free text is unreliable. Therefore the Stage-1 pilot (10–20 files, hand-annotated) doubles as the *vocabulary-seeding exercise*: canonical verb classes and noun/interface types are recorded as the annotation decisions themselves become tidbits. Edge creation is gated on vocabulary membership from Stage 2 onward.

### 8. The composition ladder

Inherited from `optiplex_bin.db.compounding_log` (verified schema): five named levels — **bits | functions | systems | infrastructure | global**. Knowledge compounds upward; each promotion is an order-raising (recursive expansion, the L-system/grammar operation: `a → abc`, where a, b, c are themselves expandable). Crucial properties:

- **One verification rule at every depth** — the rule that checks composition at level 1 works identically at level 7 (why the chain-walk validates a 1-entry and a 1,872-entry ledger with the same code).
- **Flatten/expand equivalence** — a tree of sealed units and its flattened chain are the same structure in two representations; store one, verify the other.
- **Depth is relatively cheap; seams and loops are where the cost concentrates** — recursive verification is uniform, but interface compatibility (does 5's output fit 1's input?) and loop behavior (emergence) are where failure concentrates. Engineering attention belongs there.

The ladder maps onto OpenRoot's reality: bits = sealed files; functions = the scorer, the chain-walk, the seal; systems = the retrieval pipeline, the sync mesh; infrastructure = the two-machine tailnet with Syncthing and SSH; global = AeroCement Commons — the open, worldwide registry this infrastructure serves (Part VI).

### 9. What OpenRoot does not claim

> OpenRoot does not claim that hashes make knowledge true. A sealed wrong note is still wrong. A sealed hallucinated answer is still an answer with provenance, not a proven fact. A sealed stale configuration is still stale. The system makes knowledge countable, addressable, replayable, and auditable. It does not adjudicate taste, truth, or value; it does not certify physical safety or correctness of engineered systems — physical claims about AeroCement materials and designs move from reasoned to measured only by instrumented test and sealed receipt. Those remain human responsibilities, supported by evidence.

---

## Part III — What Is Built (verified state, 2026-11-28 audit; repo state noted to 2026-11-29)

**Figure-integrity rule: every countable figure carries the artifact identity it was measured on** (full identifiers in Appendix E; prose uses short prefixes). Where two builds produced different counts, both are cited.

**Machine layer.** optiplex3060 (Ubuntu 24.04, RAPL-metered, Ollama on :11434, Syncthing v2.1.7 migrated to a user unit with all four folders deliberately paused for staged unpause) and a15 (Android/Termux, Tailscale peer), joined by a tailnet; connection proven live (SSH round-trips in every session paste).

**Cell sealing.** `bin/cell_schema.py` — chunk-grain cells (level, parent_tid, tid derived from level+kind+parent+salted-body-hash, BLAKE2b-256 body hash, sha256, prev-chain), FTS5 index, verify subcommand, sealed read-only pods (mode 444). Pods, by build: an earlier build reported **32,170 cells / 1,961 files**; the current production pod `cheatsheets-20261128-045116.pod.sqlite3` (`pod-b99811`) reports **32,422 cells / 1,981 files**; audit OK **as of 2026-11-28 via `cell_schema.py verify`** at its pinned hash. The delta (+252 cells / +20 files) reflects collector repairs and re-collection between builds; the current pod is authoritative going forward.

**Retrieval pipeline.** `bin/query_pipeline.py` — question → stopword-filtered per-word FTS5 MATCH (top 400, first 40 distinct tids) → reciprocal-weight scoring (1/(1+len(hits)) per word) → top-8 evidence packet (first 300 chars per cell) → local model answers using ONLY that context. **Scorer fidelity: 24/24 on the 24-route probe sample** against recorded real routes. Modes: ask / baseline / replay / export. Probe findings: in the 24-cell probe, truncation hid ≈20% of a typical cell's text but affected matched words in only 4/24 cells — chunk size is not the current lever; the flat-tie behavior of the scorer on common words is. Literal-token questions route to own code (verified); natural-language questions tie. Embeddings (sqlite-vec, local generation) are the designated fix for paraphrase recall — deferred until a real failing question is named.

**Model identity (receipt requirement, forward-looking).** The default model (`qwen2.5:3b` via Ollama) is currently identified by name only. Every future receipt must pin: model name, Ollama digest, quantization, sampling parameters, prompt-template hash, and evidence-packet construction hash — a cached answer is only meaningful if model and prompt construction are pinned.

**Ledgers.** At the 2026-11-28 audit (checker `openroot_chain_check_v4.py`): all listed chains verified OK — query_pathways (66), newton_chain (1,872, sha256), popw_thermal (243, mixed recipes per-row), query_corrections (1 BLOCK record, validated three independent ways), pathway_cache (5). Held-not-failed on any anomaly, by design.

**Timestamping.** OpenTimestamps proofs over thermal/ledger cycle tips; PR #4 in `openroot-dossier` merged with **233 Bitcoin-confirmed proofs plus 235 tip logs** (two newer proofs pending confirmation at audit); hourly tips OTS-stamped by the popw loop; the popw tip double-serves as the .ots filename (discovered, not designed, and elegant).

**Sync and repo hygiene.** The collector's self-indexing bug patched with backup, verification, and auto-revert (dry-run-first). Syncthing v1/v2 config collision resolved; folders await phased unpause (termlogs48 → openroot → mp38w-wrryj → default; one-way phone→OptiPlex for termlogs48). WORK_LOG receipts for every action. **Merge record, by repo (scope pinned):** in `openroot-dossier`, PRs #2–#5 (four) merged 2026-11-28, including OTS PR #4; in `openroot`, PRs #159–#168 (ten) merged 2026-11-27/28, and PR #169 merged 2026-11-29 13:14 UTC; issues/PRs #170 and #171 open at the time of this revision. **Direct-to-main pushes: none occurred in the audited ledger and receipt work; a blanket repo-wide claim is not made — `PODBENCHv3.py`'s history shows `git push origin main` ran at least once historically.** Local `main` is behind post-#169 origin; an overlap check precedes any pull.

**Recovered ancestry (this week's archaeology).** agape-primitives fully recovered from GitHub (commit `702d6354`, clean clone at HEAD): the bootstrap forge (materializes three packages from embedded templates — the heredoc-as-forging pattern), the 6-nanobot cooperation pipeline (translate→analyze→feedback→synthesize→validate→amplify — the generator/verifier loop in embryo), the claims-merkle receipt format, `landauer_cost`/`measure`/`merkle_root`/`commit`/`raise_order` as named primitives, the φ-scaled cooperation formula, and the sibling `optiplex_bin.db` — 236 file-grain cells (all sha256-distinct, one tag), real BLAKE3 (probe-verified 222/222), unpopulated merkle and synergy_edge tables, and the compounding ladder. Ancestors: the 36-symbol universical grammar with 31 seeded axioms; FUNDAMENTALS.md's five survival pillars. **The gap between October's artifacts and the current stack is not design — the pieces were never run together.**

**Harvest results (fresh).** Of the 236 October cells: 222 unchanged, 8 changed (matching the 8 locally-modified tracked files), 6 gone (all Syncthing temp files — not real losses), 38 new. All rows accounted. Synergy seeding under recovered rules: **0 edges, honestly earned** — every file's hash is distinct and the single constant tag connects nothing. The graph begins when S/A/D declarations exist.

**Logical-grain substrate (new).** A canonical tidbit schema and helper (schema `openroot.tidbit.v1`: digest over the logical canonical record, not raw files; ordered Merkle nodes with ordinals and edge kinds `merkle_child`/`requires`/`composes`/`corrects`; paired blake3+sha256 per record; FTS5 with sync triggers) has been drafted and reviewed. This is the **logical grain**, deliberately divergent from `optiplex_bin.db`'s file grain: the atom's digest attests the canonical record; file provenance lives one level up in merkle-node metadata and source-commit receipts. TIDBIT_SPEC v2 states which table serves which grain. A known defect is fixed before commit: the blake3-fallback note must never be injected into metadata *after* the digest is computed (that breaks reconstructability); it moves to a dedicated non-hashed column.

---

## Part IV — What Needs To Be Built (roadmap, in order)

| Stage | Work | Exit criterion |
|---|---|---|
| **0 — Dedupe** (cross-device) | One-time, content-hash, record-only: a15 manifest (sha256 tsv over shared storage, riding SSH while Syncthing is paused) joined against the OptiPlex side, reusing existing hashes plus an mtime-delta rehash. | Duplicate cluster map exists; canonical/alias relations recorded; nothing deleted; hashes cited in a WORK_LOG receipt. |
| **1 — Tidbitize one repo** (openroot first) | TIDBIT_SPEC v2 finalized (field list in Appendix D); S/A/D hand-annotation pilot on 10–20 high-value files, doubling as vocabulary seeding; populate the merkle table (manifest-defined snapshot roots). Legacy-pod alias view added at next pod build. | Query pipeline answers a repo question with routes citing tidbits whose provenance verifies repo → commit → file → tidbit; pilot vocabulary recorded as tidbits. |
| **2 — Second repo** (aperture-mesh, unchanged tooling) | Recurrence detection: exact duplicates by BLAKE3 equality, near-duplicates by shingle/FTS similarity. | Recurrence report produced; shared tidbit library identified across both repos. |
| **3 — Dependency closure (required only)** | **Required-dependency closure only:** the transitive closure of a tidbit's required S/A/D dependencies — a polynomial graph walk. Optional or substitutable dependency selection is out of scope here and deferred to Stage 4. | One cross-repo required-dependency closure demonstrated; one sealed synergy receipt (Merkle root over member sha256s + claims-merkle envelope naming its energy cost). |
| **4 — Synergy search** (only after "outcome" is defined) | Objective pinned before any optimization run: `score(S) = (new_outcomes(S) − baseline_outcomes) / (Δjoules + λ·Δsealed_bytes + μ·Δdependency_count)`, with concrete, verifiable outcomes and λ/μ pinned before search. Size-maximization is rejected outright. | Outcome schema defined; optimizer run only on defined outcomes; results receipted with basis labels. |

**Standing audits (continuous thereafter).** Never-selected tidbits (redundant → merge; stale → retire with receipt; orphaned → supply the missing dependency) and often-selected-but-failing tidbits (weak load-bearing knowledge → a prioritized, evidence-generated study list).

**Deferred until measured failure: embeddings.** sqlite-vec + local embedding generation, fused-rank with FTS5, for paraphrase recall. Everything above works without it.

**Bench (the proof obligation, gated separately).** The Appendix F protocol defines a ten-question bench; **that bench is not yet written** — the repo's existing `PODBENCH` script (100 questions, pod-deleting) is a different instrument and does not satisfy this obligation. **Public-claim gate: no external claim of retrieval superiority until the Appendix-F bench is written, run, and passes.**

---

## Part V — How It All Ties Together

Walk one question through the whole system, and every layer pays off at once:

*"How do I structure bash install scripts?"*

1. The **pipeline** scores your question per-word against the FTS5 index over sealed cells and retrieves your own gate scripts (verified live: 4 of 8 top cells were own code, on the 24-question probe).
2. Each retrieved cell carries a **tid** — a hash derived from its content and its parent — so the answer cites evidence that *verifies against the pod by hash*, not by trust.
3. The answer, its route, its evidence snapshot, its model identity, its measured joules, and its runtime seal into the **ledger** as one append-only record, chained to every prior record.
4. Periodically the **OTS** loop stamps the ledger's tip into Bitcoin, making the entire history of questions-and-answers externally, permanently timestamped.
5. Tomorrow, the same *normalized* question can **replay from cache** — skipping deterministic recomputation and model regeneration — provided the question normalization, resolver identity, evidence hashes, and chain tip all verify (`evidence_integrity: MATCHED_AT_REPLAY`).
6. Over months, the tidbit layer beneath converts the corpus into units with S/A/D declarations, so the same retrieval question navigates a **synergy graph** — "which of my practices appear in both the bash doctrine and the Python doctrine?" becomes a query instead of an intuition.

That is the compounding design: **each layer converts a trust obligation into a hash check, and each hash check is reusable by every layer above it.** And the whole apparatus feeds the one economic claim that makes local AI viable — *the cheapest trustworthy answer is one you never have to recompute or re-verify by hand* — a claim this paper carries as `hypothesis_pending_bench` until the bench says otherwise.

---

## Part VI — The Ultimate Vision

The long arc, stated honestly with its limits:

**Personally:** a lifetime of knowledge as one sealed, countable, recombineable asset. Quiz tools, retrieval, sealing, verification, and composition all operate on the same unit — the moment tidbits become the shared currency, the proliferating tools collapse into facets of one system (tool sprawl is the symptom of a missing atom; the atom is the tidbit). Every answer verifiable, every combination receipted, every capability measured in joules-per-outcome — an energy-rationed epistemology on meters you own.

**Cooperatively:** sealed tidbits as universal objects, Merkle roots as universal citations. **Integrity versus authenticity, stated plainly:** Merkle roots provide integrity — these bytes are these bytes. They do not establish who created a tidbit, whether the creator is authorized, licensing, or canonicity of forks. Signatures, keys, or namespace policies provide authenticity and authorization; OpenRoot's deterministic core runs on integrity alone, and cooperative use layers authorization on top. Within that boundary, any two parties can exchange knowledge with integrity guaranteed by hashes rather than reputation — forks and rankings choose; cryptography proves. The same dynamic that lets you delegate to an AI assistant today — hand it a sealed substrate, verify its output against roots, trust the hashes not the agent — extends to any number of collaborators, and inverts the chronic AI-compliance problem: instructions can be misheard; roots cannot.

**Globally — AeroCement Commons (the North Star, not the next sprint):** OpenRoot is the infrastructure layer of an open fabrication platform and a permanent registry of open designs. Deterministic computation trusted without recompute (content-addressed, Nix-style — the ledger and pods already implement the essence); design knowledge accumulating the way open source does, but with every artifact self-verifying and every claim citing its root — "a registry where nothing rots unnoticed." The permanent limits are respected by design: nondeterministic intelligence is sealed-with-evidence, never proven; preference adjudication stays human; anchoring proves existence, not availability — a root does not make data downloadable; and the local instance is deliberately built as *the same code with more peers*, which is precisely why getting the atom right matters more than any single feature.

**And the physical registry itself:** shelter, heat, and compute — the five survival pillars, aerocement panels with opencell airflow, geodesic geometry, thermal mass, stack-effect capture — designs assembled the same way the knowledge layer is: from minimal proven units, verified, combined, sealed. **Boundary kept explicit:** computational receipts (hashes, chains, replays) and instrumented physical test records (calibration, conditions, uncertainty, failure modes) are separate evidence classes; software rigor must never be mistaken for physical certification. The Merkle tree from an original state down to a tidbit is the same pattern whether the tidbit is a bash idiom or a ferrocement mix proportion — but the physical tidbit's verification is instrumentation and test, not hashing. **Decomposition-verification-recombination is a known pattern — rare in personal knowledge systems — that lets trust grow faster than the thing being trusted**, and it works identically at the scale of one person, one workshop, or one civilization rebuilding its fabrication commons from sealed, honest parts.

---

## Part VII — Limitations

1. **Hashes prove integrity, not truth.** A sealed wrong note is still wrong.
2. **Merkle roots prove a defined leaf set**, not automatically an unbounded corpus; completeness comes from the manifest.
3. **Zero-recompute applies only to deterministic, pinned computation** (code, inputs, environment, outputs all hash-matched).
4. **LLM outputs are sealed with evidence, not proven**; they remain auditable, not magically true.
5. **Preference, taste, and value remain human** or human-delegated decisions.
6. **Availability is not solved by anchoring**; a root does not make data downloadable — backups and replication remain operational obligations.
7. **Authorization and licensing require a layer above integrity** (signatures, namespaces).
8. **Energy accounting measures device energy**, not metaphysical usefulness; human effort is a separate term.
9. **Synergy search is not valid until outcomes are concretely defined**; the optimizer stays unbuilt until then.
10. **Small probe samples are evidence, not population statistics** (24/24 is a 24-route sample; the bench is the scale-up obligation — and it is not yet written).
11. **Chain verification is a point-in-time measurement** tied to a checker hash and date, not a permanent status.
12. **Physical systems are verified by instrumentation**, never by this system's cryptographic receipts.

## Part VIII — Threat Model

| Threat | Mitigation (built or planned) | Residual risk |
|---|---|---|
| Bit rot | BLAKE3/SHA-256 seals, pod audits, OTS anchoring | Requires data availability (backups remain obligatory) |
| Accidental overwrite | Hash comparison at harvest, receipts, auto-revert from backup | Human error before detection |
| Ledger tampering | Hash chains, per-row recipes, checker, OTS tip anchoring | Requires periodic re-verification; verifier integrity |
| Stale-copy confusion | Provenance Merkle, canonical manifests, dedupe Stage 0 | Manifest discipline |
| Superseded answers served as current | `supersedes_id` in tidbit schema; planned staleness check alongside `MATCHED_AT_REPLAY` | Requires replay to consult the correction/supersession layer, not just evidence hashes |
| Model hallucination | Evidence packet, citations, sealed answer, replay | Answer may still be semantically wrong — auditable, not true |
| Cache poisoning | Pinned resolver hash, chain check, evidence-hash match | Requires strict replay validation discipline |
| Sync conflict | Staged unpause, one-way folders, pause-all guard, conflict files never auto-merged | Operational discipline |
| Hash collision | SHA-256/BLAKE3 | Cryptographically negligible for this use |
| Timestamp spoofing | OpenTimestamps/Bitcoin anchoring | Dependence on Bitcoin/OTS infrastructure |
| Malicious code execution | Not addressed by hashing | Separate sandboxing/permission model needed |
| Key compromise (once authenticity ships) | Layered above integrity; out of scope of this version | Key management, revocation |
| Destructive tooling accidents (e.g. pod-deleting bench scripts) | Dry-run-first doctrine, backups, move-aside | Doctrine must be applied to *existing* scripts, not only new ones |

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
11. Every countable figure cites the artifact identity (sha, commit, build) it was measured on.
12. Every Landauer figure is quoted with its bit count **and temperature**; per-operation floors are never misquoted as per-bit constants.
13. Every Merkle construction states which digest feeds which parent; algorithm families are never intermixed without a recorded transcode.
14. Every chain claim carries the checker identity and date; "verified" always means "verified as of."
15. Every receipt pins model identity (name, digest, quantization, sampling params, prompt-template hash) alongside evidence hashes.
16. Claims about repo activity are scoped to the audited window and named repo; an unaudited blanket ("never", "always") is not made from PR-list evidence.

## Appendix B — Lineage table (September 2026 → present)

| Layer | Recovered ancestor | Current descendant |
|---|---|---|
| Grammar | 36 symbols × 3 positions, 31 seeded axioms | S/A/D dependency notation + controlled vocabulary plan |
| Cells | `optiplex_bin.db` (236 file-grain cells, real BLAKE3) | `cell_schema.py` pods (32k chunk cells) + `openroot.tidbit.v1` logical grain |
| Sealing | `commit()`, claims-merkle envelope | `seal_append`, query_pathways chain |
| Energy | `landauer_cost`, `measure`, cooperation η | RAPL + popw + OTS + modular energy receipts |
| Composition | `raise_order`, fractal levels, compounding ladder | tidbit stacking, required-dependency closure (Stage 3) |
| Cooperation | 6-nanobot pipeline, 1.88x mock synergy | generator/verifier autodossier (real models) |
| Mission | five pillars, fusion protocol | AeroCement Commons (instrumentation-verified, never hash-certified) |

## Appendix C — Correction log

**v1.1**
1. **Landauer constant** (hard error in v1.0): per-bit constant corrected; October figure reinterpreted as a per-operation floor. Rule A.12 added.
2. **Payoff #3 basis**: downgraded to `hypothesis_pending_bench`; bench named as the conversion experiment.
3. **PR-count and pod-count scope**: pinned to artifact identities; both pod builds cited; rule A.11 added.
4. **blake3-column fix** promoted to explicit Stage-1 housekeeping.

**v1.2** (from external review, 2026-11-29, basis `design_review`)
5. **Merkle completeness**: root claims scoped to the manifest-defined leaf set (§4); manifest schema made normative; rule A.13 added.
6. **Zero-recompute boundary**: rewritten to "verification replaces recomputation; proves identity, not semantics" (§6, Part V).
7. **Stage 3 narrowed** to required-dependency closure; optional selection deferred to Stage 4.
8. **BLAKE3 range proofs**: "free" corrected to "natural when tree material is retained or recomputable".
9. **Digest-flow rule** added (§3).
10. **Alias remediation corrected**: compatibility view exposes the legacy column under its true name; new pods rename properly.
11. **Sample sizes pinned** to probe claims; chain status converted to dated measurements; "AUDIT OK" converted to checker+date form.
12. **Integrity vs authenticity** boundary added to the cooperative vision.
13. **Energy metrics modularized** (§5).
14. **Supersession replay risk** added to the threat model and tidbit schema rationale.
15. **Added**: abstract, non-claims section, Limitations, Threat Model, Artifact Registry, TIDBIT_SPEC field list, bench protocol, glossary, stage exit criteria, formal Stage-4 score formula.
16. **Softened overclaims**: "standard remedies all fail" → "in their common forms, fail"; "reduces to" → "represented as"; "depth is free" → "relatively cheap"; "only known pattern" → "a known pattern, rare in personal knowledge systems".

**v1.3** (from second external review, 2026-11-29, basis `design_review`)
17. **Landauer temperature matched to the receipt** (hard error in v1.2): the receipt declares 298.15 K; the per-bit constant is now quoted as 2.8533×10⁻²¹ J at 298.15 K (was: 2.87×10⁻²¹ at 300 K, a temperature the receipt never used), and the per-operation floor recomputed as **4,648 bits (581 bytes)** (was: 4,620/578 — computed at the wrong temperature). Rule A.12 extended to require temperature.
18. **Merge record corrected by repo** (error in v1.2): OTS PR #4 is in `openroot-dossier`, not `openroot`. Now stated separately: dossier PRs #2–#5 (four, 2026-11-28) including OTS PR #4; openroot PRs #159–#168 (ten, 2026-11-27/28); PR #169 merged 2026-11-29 13:14 UTC; #170/#171 open.
19. **OTS PR head identifier flagged for verification**: PR #4's branch head was `a638c1c2`; `bc9a8add` is presumed to be the squash-merge commit. Both are listed in Appendix E with roles; the citation is marked OPEN until a paste confirms which `bc9a8add` is.
20. **Document date corrected**: v1.2/v1.3 revisions dated 2026-11-29 (v1.2 previously carried a 2026-11-28 draft date while citing a 2026-11-29 review).
21. **"No direct-to-main pushes" scoped**: the PR list cannot prove a repo-wide negative, and `PODBENCHv3.py` history shows `git push origin main` ran historically. Claim now scoped to the audited ledger/receipt work; rule A.16 added.
22. **Bench status corrected**: the Appendix-F ten-question bench is a specification, not an existing instrument; the repo's `PODBENCH` (100 questions, pod-deleting) is explicitly distinguished. Payoff #3 wording updated accordingly; Limitation 10 updated.
23. **AeroCement Commons named** (gap): the paper's goal now states explicitly that OpenRoot is the infrastructure layer of AeroCement Commons — open fabrication platform and permanent registry of open designs — after the Abstract, in §8, §9, Part VI, Appendix B, and the lineage.
24. **Repo state note**: local `main` behind post-#169 origin; overlap check required before pull (recorded here per reviewer instruction; execution pending).

## Appendix D — TIDBIT_SPEC v2 field list (target schema for Stage 1)

```yaml
tidbit:
  id: string            # t:<blake3_hex> — canonical-record digest
  version: integer
  kind: enum            # text | code | config | note | script | data | model | receipt
  content:
    path: string        # repo-relative
    sha256: string
    blake3: string
    size: integer
    mtime: timestamp
  provenance:
    repo: string
    commit: string
    snapshot_root: string
    file_blake3: string
  semantics:
    source: string      # S — controlled vocabulary (Stage 1 seeds it)
    action: string      # A
    destination: string # D
    tags: [string]
  dependencies:
    required: [tidbit_id]   # Stage 3 closure operates only on this list
    optional: [tidbit_id]   # consumed by Stage 4, never by Stage 3
  energy:
    rapl_joules: number
    landauer_bits: number
    landauer_J: number
  receipt:
    claims_merkle_root: string
    basis: enum         # measured | estimate_* | derived | hypothesis_pending_bench
```

*Implementation note:* the logical-grain helper already drafted (`openroot.tidbit.v1`) covers `id/kind/content/seceipt`; `provenance`, `semantics`, and `dependencies` fields land with the Stage-1 annotation pilot. The blake3-fallback flag lives in a dedicated non-hashed column (`blake3_mode`), never inside hashed metadata.

## Appendix E — Artifact Registry (rule A.11 home; entries marked OPEN need a paste to fill)

| Short ID | Full identifier | Artifact | Measured on | Date |
|---|---|---|---|---|
| `pod-b99811` | `b998114370bb90c8…` **OPEN: full sha needed** | `~/pods/cheatsheets-20261128-045116.pod.sqlite3` | OptiPlex | 2026-11-28 |
| `main-openroot-1ccebd` | `1ccebd53…` **OPEN: full commit; STALE — main has moved past PR #169** | openroot main (at audit) | GitHub | 2026-11-28 |
| `pr169-head` | **OPEN: PR #169 head/squash commits** | openroot PR #169 | GitHub | 2026-11-29 |
| `ots-pr4-head-a638c1` | `a638c1c2…` **OPEN: full commit** | OTS PR #4 branch head, openroot-dossier | GitHub | 2026-11-28 |
| `ots-pr4-squash-bc9a8` | `bc9a8add…` **OPEN: full commit; role to verify (presumed squash-merge)** | OTS PR #4 merge, openroot-dossier | GitHub | 2026-11-28 |
| `checker-v4` | **OPEN: checker file sha256** | `openroot_chain_check_v4.py` | OptiPlex | 2026-11-28 |
| `tip-pathways` | `786e986aab71906cd33d24b91f4fd35a50a55dc147b76a4aec0e751d1d17c1fc` | `ledger/query_pathways.jsonl` tip | OptiPlex | 2026-11-28 |
| `gate-correction` | `692bd1bb5d3c…` **OPEN: full sha** | pinned correction gate in query_pipeline.py | OptiPlex | 2026-11-28 |
| `agape-702d63` | `702d635440a6287b6c675e8b9c9b59e292c9b1fe` | recovered-agape-primitives HEAD | GitHub | 2026-11-28 |
| `tidbitdb-f73de0` | `f73de0673e2e7e9c…` **OPEN: full sha** | `data/tidbit/optiplex_bin.db` | OptiPlex | 2026-11-28 |
| `spec-tidbit-v2` | **OPEN: TIDBIT_SPEC.md sha256** | `docs/TIDBIT_SPEC.md` | OptiPlex | 2026-11-29 |
| `bench-qset` | **OPEN: nonexistent until Appendix-F bench is written** | Appendix-F ten-question bench set | OptiPlex | pending |

## Appendix F — Bench protocol (the Payoff #3 conversion experiment — specification only; not yet implemented)

**Status: this bench has not been written.** The repo's existing `PODBENCH` (100 questions, pod-deleting) is a different instrument and does not satisfy this obligation. The following is the fixed protocol to implement before running.

**Ten questions, stratified:** (1) literal-token routing to own code; (2) natural-language paraphrase recall; (3) cross-file question; (4) known-corpus-answer question; (5) no-good-answer-in-corpus question; (6) multi-step procedural; (7) configuration; (8) debugging; (9) preference/practice (human judgment territory); (10) adversarial/ambiguous.

**Baselines:** no-context model; FTS5 evidence only; FTS5 + local model; optional frontier-API comparison if cost permits.

**Metrics (per question):** correctness (fixed rubric: pass/partial/fail); citation precision and recall; provenance verification pass rate; replay integrity; latency; RAPL joules; retrieved-cell count; false positives; missed required cells.

**Per-question receipt:** `{question_id, question, evidence_root, answer_hash, model{name,digest,template_sha256}, resolver_sha256, rapl_joules, provenance_verified, correctness, basis}`.

**Non-destruction requirement:** the bench must never delete or mutate pods (the reason the existing `PODBENCH` is disqualified); all runs are read-only against sealed pods, with outputs to new timestamped run directories.

**Conversion rule:** Payoff #3 becomes `measured` only if the stratified set passes its floors with all receipts basis-clean. The question set is hashed and registered (Appendix E) before the first run.

## Appendix G — Glossary

**tidbit** — smallest self-contained sealed unit doing one thing, declaring its needs. **pod** — sealed read-only SQLite corpus of cells. **cell** — one chunk/file-grain hashed unit inside a pod. **seal** — mode-444 + hash-pinned state. **seal material** — the fields inside a record's identity digest; excludes the identity and operational mode columns (v1.4). **provenance Merkle** — the six-level chain from repo commit to composed set. **snapshot root** — manifest-defined Merkle root over a file listing. **ledger tip** — the last self-hash of an append-only chain. **receipt** — claims-merkle envelope with basis labels. **basis** — the honesty marker classifying a claim. **replay** — cached answer served after re-verification. **held-not-failed** — replay refusal pending investigation, never silent failure. **resolver identity** — the pinned scorer/pipeline hash trusted by replay. **evidence snapshot** — sealed retrieved context backing an answer. **synergy edge** — an S/A/D-derived connection between tidbits. **required/optional dependency** — closure classes; only `required` drives Stage 3. **marginal synergy** — new reachable outcomes per unit of pinned complexity. **zero-recompute** — verification replacing recomputation for pinned deterministic functions. **energy receipt** — RAPL-measured, Landauer-bounded, bit-and-temperature-quoted energy record. **registry closure** — resolving an OPEN registry entry by measured probe, receipt, and WORK_LOG entry (v1.4). **transport gate** — syntax/import/round-trip validation of delivered code after arrival over any transport channel (v1.4). **AeroCement Commons** — the open fabrication platform and permanent design registry that OpenRoot's infrastructure layer serves.
# Part IX — Proof of Provable Work (PoPW): Joules a Joule

*(Append to WHITEPAPER_v1.4.md as Part IX, after Part VIII Threat Model. Update the title-page revision line to v1.4.1 and add the Appendix C entry below.)*

---

## IX.1 The Problem: Work That Cannot Prove Itself

Bitcoin demonstrated that energy expenditure can anchor trust: burn Joules, get an immutable ledger. Its flaw is that the energy buys nothing but the lottery ticket — the computation is discarded by design. Proof-of-stake replaced energy with capital, trading a physical anchor for a financial one, inheriting the inequalities of the money system it replicates.

Both systems share an unstated premise: that provable work must be *purposeless* work, because purposeful computation resists verification. This paper rejects that premise. Purposeful computation can prove itself — if the proof travels with the result.

OpenRoot's position in one sentence: **energy spent on useful computation should yield proof of exactly that computation, Joule for Joule.** We call this *proof of provable work* (PoPW).

- basis: design_claim — PoPW is a framing of mechanisms this paper has already demonstrated; it is not yet a deployed consensus protocol.

## IX.2 The Mechanism Already Exists Here

Every stage of the OpenRoot pipeline already couples three measured quantities:

1. **Energy**: Intel RAPL counters sampled before and after each pipeline step, recorded as `joules_delta` in the sealed step record. basis: measured — e.g., 4114 J measured over one 90-second thermal-cycle computation.
2. **Work**: the inputs and outputs of the step, hashed canonically (BLAKE3 per cell, BLAKE2b-256 over canonical JSON for dossiers, sha256 for chain links) and sealed into a hash-chained ledger. basis: measured — cross-device zero-recompute verification succeeded on a separate node with no generator contact.
3. **Anchor**: periodic chain-heads timestamped into Bitcoin via OpenTimestamps. basis: measured — 412 tips anchored as of 2026-12-06; verification classifies each anchor Verified or Pending by block inclusion.

The trio is the unit of account we propose as fundamental: a **receipt** that binds (energy_in, work_hash, anchor_time). A PoPW-compatible record is one where an auditor can confirm — without re-executing the computation, and without trusting the operator — that this much energy was spent producing this artifact at this time.

- basis: measured for the three mechanisms; basis: design_claim for their composition into a proposed protocol.

## IX.3 Why Energy Is the Right Denominator

Permaculture principle P02 (Catch and Store Energy) treats energy as the primary wealth of a system. PoPW is the digital translation: computation is a transformation of stored energy into structured information, and the receipt is the conservation law made auditable.

Three consequences follow:

1. **Anti-plagiarism by physics.** A claimed result without a matching energy receipt is suspect; duplicating a receipt is detectable (chain links); inflating energy costs only the counterfeiter. Useful work cannot be faked cheaper than doing it, when the proof includes the doing.
2. **A common unit across unlike systems.** Thermal cycles, retrieval benchmarks, and dossier generation are incomparable in their native units. In Joules-per-verified-artifact they become comparable — a metabolism for computational organisms.
3. **Alignment with scarcity.** Stake protocols trust whoever holds tokens; PoPW trusts whoever demonstrably pays the thermodynamic cost of the public good. Contribution, not capital, accrues standing.

- basis: design_claim — these consequences are argued, not yet measured at scale.

## IX.4 Honest Limits

This paper will not overclaim. Known limits, stated plainly:

1. **RAPL measures the socket, not the truth.** A malicious operator can burn energy on useless busywork and seal it as "work." PoPW constrains, it does not eliminate, dishonesty; the ledger proves energy and hashing occurred, not that the work was wise. (See Part VIII, Threat Model — colluding-operator class.)
2. **Sensor locality.** Energy readings are local and root-mediated (`sudo` NOPASSWD wrapper). Remote auditors trust the reading's hash and timestamp chain, not the sensor. A multi-node heterogeneous-metering study is future work.
3. **No consensus protocol yet.** PoPW as stated is a *record architecture*, not a Nakamoto replacement. The open question — how receipts from many independent operators aggregate into a trust-minimized ordering — is deliberately out of scope for v1.4 and named here so its absence is visible.
4. **Tiny scale, single operator.** All measured figures (this section) come from a two-node tailnet. Generalization beyond that is design_claim until third parties run the loop.

## IX.5 Demonstration Path (QR Bootstrap)

The QR bootstrap (Part IV/F, artifact registry) is the first externally checkable instance of a PoPW receipt: a bundle of measured claims, sealed and anchored, that an unconnected third party verifies with no prior relationship and no recompute. Scanning the QR is the act of auditing the system's metabolism without installing it. Every PoPW idea in this section reduces, at the demonstration tier, to: *scan, fetch, hash, conclude*.

- basis: measured — bundle verification (`VERIFIED ... basis=measured`) reproduced locally in dry mode, 2026-12-06; the externally-hosted live URL is pending publication at time of writing (registry: OPEN).

## IX.6 Forward View: Mesh-Denominated Receipts

A sealed bundle small enough to ride a LoRa mesh (chain head, merkle root, expected hash) means a \$10 microcontroller with no internet can hold a verifiable summary of remote computation. If PoPW receipts become the gossip primitive of an offline-first network, the network's trust is priced in Joules at the edge — the closest computational analogue yet proposed to the permaculture doctrine that a system's health is measured by how it stores and reinvests its energy.

- basis: design_claim — mesh delivery of sealed-bundle summaries is architecturally specified; no over-air receipt has yet been delivered.

---

## Appendix C addition (Correction Log)

| date | change | basis |
|---|---|---|
| 2026-12-06 | Added Part IX (Proof of Provable Work). All measured figures (412 OTS tips, RAPL joules_delta, 187:1 action-success over 205 cycles, cross-device zero-recompute receipt) drawn from WORK_LOG/ledger receipts on 2026-12-06; aggregation-into-consensus explicitly deferred and named as out of scope. Live QR URL remains OPEN in the artifact registry. | measured |

## Title-page revision line

Rev. v1.4.1 — 2026-12-06 — adds Part IX (PoPW: Joules a Joule). All additions carry basis labels; no v1.4 text altered.

