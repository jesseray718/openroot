# Erratum: sovereign action chain, 2026-12-06

`oscillator/sovereign_optiplex/proven_action_chain.jsonl` contains two known link defects. Every row's own
proof_hash verifies (SHA-256 over compact, key-sorted JSON); only the prev links are affected.

| Rows (0-based) | Defect |
|---|---|
| 0-256 | Valid chain, byte-identical to commit e64eba2f |
| 257 | Restart from genesis (cycle 1) 13 minutes after row 256; cause not established |
| 258 | Valid link to row 257 |
| 259-287 | 29 rows that all point to row 256 and repeat cycle 258 (old verify_chain stopped advancing after the first break) |
| 288+ | Valid chain; cycle numbers resume from total rows + 1 (jump from 258 to 289) |

Fixed in 0e41a2bd (chain from the ledger tip). Published commit f803cc76 contains rows 0-262, including the
first four fork rows. Rows are retained unmodified as evidence.
