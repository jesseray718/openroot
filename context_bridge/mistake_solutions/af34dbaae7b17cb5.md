---
id: af34dbaae7b17cb5
ts: 2026-12-14 05:27:35
type: mistake-solution
status: solved
agape_score: high
---
# Mistake af34dbaae7b17cb5

SHA256-shape key: af34dbaae7b17cb5

## Solution
benign exit-code shape: grep -qx openroot && REMOTE=openroot exits 1 on no-match; hook fires though command succeeded. Fix: always terminate remote-detect chains with a success branch: grep -qx openroot && REMOTE=openroot || REMOTE=origin. Pattern class: bare grep-test && assignment with no else.
