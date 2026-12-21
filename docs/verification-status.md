## Verification Status (Epoch `20261221T004432Z`)

* **Repository baseline:** `main` at `746c660` after squashing and merging PR #274 (`docs: point Quick Verify sha256sum at ~/openroot-ots-archive`), with no open pull requests at the time of check.
* **Snapshot digests (`SHA256SUMS.20261221T004432Z.txt`):** Verified `OK` against the `20261221T004432Z` payloads on both `optiplex3060` and the Termux edge node (`~/openroot-showcase/ots-snapshots`):
  * `newton_chain.20261221T004432Z.jsonl`: `7ad09ffba67d6a8313005fe20be6eeb75ac00bf781ed09446d4ce371a90ffcf8`
  * `popw_thermal.20261221T004432Z.jsonl`: `dd3fe7266d8a345d737cf203683e5c334e9cb3fe6618040d4a5a901332893f65`
  * `query_pathways.20261221T004432Z.jsonl`: `c77ae004309478f5fdb6b807932a7bc8bbe5f19b10c8fbe6e8ba8d18077453bd`
* **Chain & verifier checks:** `scripts/check_tracked_chains.py` checked 5 tracked JSONL chains (`ledger/newton_chain.jsonl`: 2,567 entries), and `test_pathway_verifier.py` passed (`OK`).
* **OpenTimestamps state:** Pending (`0/3` Bitcoin-confirmed, `0` changed as of the `2026-12-20 19:05:08 CST` run of `openroot-ots-upgrade-pr.sh`). Companion `.ots` proofs (`newton_chain`: 1,015 B, `popw_thermal`: 1,015 B, `query_pathways`: 980 B) carry OpenTimestamps headers anchored to `https://finney.calendar.eternitywall.com` without an embedded Bitcoin block attestation yet. `openroot-ots-upgrade.timer` remains active.
* **Scope boundary:** These checks verify digest integrity, local chain/fixture invariants, and cross-node file sync between operator-controlled hosts (`optiplex3060` and Termux). They do not establish factual accuracy of ledger contents, retrieval quality, or independent third-party reproduction.
