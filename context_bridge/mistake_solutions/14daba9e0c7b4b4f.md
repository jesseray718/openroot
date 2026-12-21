---
id: 14daba9e0c7b4b4f
ts: 2026-12-15 13:38:59
type: mistake-solution
status: solved
agape_score: high
---
# Mistake 14daba9e0c7b4b4f

SHA256-shape key: 14daba9e0c7b4b4f

## Solution
informational greps with no match trigger the COMPOST hook on pipelines; use "cmd || true" or pgrep -a / ps -p; empty result is an answer, not an error
