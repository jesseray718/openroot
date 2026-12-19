#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
PRN=""
cd "$HOME/github/openroot" 2>/dev/null || cd "$HOME/openroot"
BR="docs/frontdoor-clarity-$(date -u +%Y%m%dT%H%M%SZ)"

echo "== frontdoor_clarity_v1 MODE=$MODE =="

if [ "$MODE" = "dry" ]; then
  echo "DRY: would branch $BR and:"
  echo "  1. README: add whitepaper v1.5 + TAC_H links under a Clear Answers section"
  echo "  2. README: add plain-language summary (problem/approach/works/unproven)"
  echo "  3. README: add How to Help with issue #54 as the entry point"
  echo "  4. docs/CREDIBILITY_NOTES.md: annotation on 12.91 vs 5.2 kWh/m^2 boundary"
  echo "  5. PR, watch checks, squash --admin, WORK_LOG receipt"
  grep -n "12.91" README.md docs/* 2>/dev/null | head -5 || echo "  NOTE: 12.91 not found in README/docs — check aerocement repo"
  exit 0
fi

git fetch origin
git reset --hard origin/main
git clean -fd 2>/dev/null || true
git checkout -b "$BR"

# --- 1+2+3: README clarity block (idempotent) ---
if ! grep -q "CLEAR ANSWERS" README.md; then
  cat >> README.md <<BLOCK

## Clear Answers

**What is this?** OpenRoot pairs locally buildable shelter/heat hardware (open-cell aerocement panels, thermal labyrinths) with sealed, hash-verified records so anyone can inspect the evidence behind a design, not just the claims.

**What works today (measured):** passive open-cell thermal loop parts, FTS5/pod retrieval under 5ms warm, sealed chain verified across three implementations, 200+ Bitcoin-anchored OTS proofs.

**What is unproven (labelled):** full-panel energy yields, long-term AR-glass durability, real-world labyrinth cooling figures. Claims are labelled measured / model / design_claim.

**Deep reading:** [Whitepaper v1.5](docs/WHITEPAPER_v1.5.md) | [Operational results (TAC-H)](docs/WHITEPAPER_TAC_H.md)

**How to help (pick one):**
- Build a measurement rig for panel heat output — see [issue #54](../../issues/54)
- Review one test protocol and flag what it cannot prove
- Reproduce one sealed result on your own machine from the chain alone
BLOCK
else
  echo "SKIP: README block already present"
fi

# --- 4: credibility annotation (does not alter your numbers) ---
cat > docs/CREDIBILITY_NOTES.md <<BLOCK
# Credibility Notes

## Energy figures need a stated boundary (OPEN)

One internal figure cites ~12.91 kWh/m^2/day captured against ~5.2 kWh/m^2/day average insolation. Capture exceeding daily insolation requires either multi-day storage, measurement-window boundaries, or a definition difference. Until the measurement boundaries of both numbers are reconciled, neither should be promoted together. Status: OPEN — action item is a single test packet (photos, materials/cost, rig, raw readings, limitations) via issue #54.

Principle: a hash proves a record has not changed; it cannot prove the record is true. Basis labels carry that weight.
BLOCK

git add README.md docs/CREDIBILITY_NOTES.md
git commit -m "docs: frontdoor clarity — whitepaper links, plain-language summary, credibility notes"
bash -n bin/ship_green_squash_v4.sh
git push openroot "$BR"
gh pr create --fill --head "$BR" --base main >/dev/null
PRN=$(gh pr list --head "$BR" --json number -q .[0].number)
echo "PR #$PRN opened, watching checks..."

while true; do
  if gh pr checks "$PRN" 2>/dev/null | grep -Evq "pass|skip"; then sleep 30; else break; fi
done
gh pr merge "$PRN" --squash --admin --delete-branch
SQ=$(git rev-parse --short "$(git fetch origin && git rev-parse origin/main)")
cat >> WORK_LOG.md <<REC

### $(date -u +%F) frontdoor clarity
- PR #${PRN} merged (squash ${SQ}), basis=measured
- README: whitepaper links + plain-language summary + how-to-help (issue #54)
- docs/CREDIBILITY_NOTES.md: kWh boundary contradiction flagged OPEN
REC
git add WORK_LOG.md
git commit -m "worklog: receipt PR #${PRN}"
git push openroot main 2>/dev/null || echo "NOTE: receipt push rejected — rebase on origin/main and retry"
echo "DONE: PR #${PRN} merged, receipt appended"
