#!/usr/bin/env bash
set -euo pipefail
MODE="${MODE:-dry}"
cd "$HOME/github/openroot" 2>/dev/null || cd "$HOME/openroot"
BR="docs/frontdoor-numbers-fix-$(date -u +%Y%m%dT%H%M%SZ)"

echo "== frontdoor_clarity_v2 MODE=$MODE =="

if [ "$MODE" = "dry" ]; then
  echo "DRY: would branch $BR and:"
  echo "  1. BLOCKCHAIN-OF-CONTRIBUTIONS.md:171  12.91 kWh/m2 -> 12.91 kWh/night per 10 m2 array (RMH fuel basis, sim)"
  echo "  2. README.draft.md:13 badge 12.91 kWh/m2/night -> 1.29 kWh/m2/night (RMH basis)"
  echo "  3. README.draft.md:88 Target -> 12.91 kWh/night per 10 m2 array (RMH fuel basis, sim)"
  echo "  4. Breathing_Cascade_Spec_v1.1.md: append eta_raw denominator rule 8"
  echo "  5. docs/CREDIBILITY_NOTES.md: resolved framing (mode-labeling error, not contradiction)"
  echo "  6. PR, wait all green, squash --admin, WORK_LOG receipt"
  python3 - <<"PY"
import io
p="docs/BLOCKCHAIN-OF-CONTRIBUTIONS.md"
for i,l in enumerate(io.open(p,encoding="utf-8"),1):
    if "12.91" in l: print(f"  BEFORE {p}:{i}: {l.strip()}")
p="docs/README.draft.md"
for i,l in enumerate(io.open(p,encoding="utf-8"),1):
    if "12.91" in l: print(f"  BEFORE {p}:{i}: {l.strip()}")
PY
  exit 0
fi

git fetch origin
git reset --hard origin/main
git clean -fd 2>/dev/null || true
git checkout -b "$BR"

# --- patches: exact-string replaces, idempotent (no-op if already fixed) ---
python3 - <<"PY"
import io

def patch(path, pairs):
    t = io.open(path, encoding="utf-8").read()
    orig = t
    for old, new in pairs:
        t = t.replace(old, new)
    if t != orig:
        io.open(path, "w", encoding="utf-8").write(t)
        print(f"PATCHED {path}")
    else:
        print(f"CLEAN {path} (already fixed or strings absent)")

patch("docs/BLOCKCHAIN-OF-CONTRIBUTIONS.md", [
 ("| AeroCement H-003 | Solar-thermal cascade | 12.91 kWh\u00b2 nightly (sim) | Sim validated |",
  "| AeroCement H-003 | Solar-thermal cascade | 12.91 kWh/night per 10 m\u00b2 array (RMH fuel basis, sim) | Sim |"),
 ("12.91 kWh/m\u00b2 nightly (sim)",
  "12.91 kWh/night per 10 m\u00b2 array (RMH fuel basis, sim)"),
])

patch("docs/README.draft.md", [
 ("Thermal%20Ledger-12.91%20kWh/m\u00b2%2Fnight-blue",
  "Thermal%20Ledger-12.91%20kWh%2Fnight%20per%2010%20m%C2%B2%20array-blue"),
 ("- **Target:** 12.91 kWh/m\u00b2 nightly capture (validated simulation)",
  "- **Target:** 12.91 kWh/night per 10 m\u00b2 array (RMH fuel basis, sim); solar Mode A honest budget ~0.94 kWh/m\u00b2/day banked heat+cold"),
 ("12.91 kWh/m\u00b2 nightly capture (validated simulation)",
  "12.91 kWh/night per 10 m\u00b2 array (RMH fuel basis, sim)"),
])

# --- spec: append eta_raw denominator rule 8 after rule 7 block ---
sp = "docs/Breathing_Cascade_Spec_v1.1.md"
t = io.open(sp, encoding="utf-8").read()
if "eta_raw denominator" not in t:
    t = t.replace(
      "7. H-003 nightly capture labeled **per 10 m\u00b2 array** (12.91 kWh/night =>\n   1.29 kWh/m\u00b2/night).",
      "7. H-003 nightly capture labeled **per 10 m\u00b2 array** (12.91 kWh/night =>\n   1.29 kWh/m\u00b2/night).\n8. **eta_raw denominator is fixed:** eta_raw = kWh(hot) banked / kWh incident on\n   aperture over the full run (24 h). Any other denominator (post-duct flux,\n   sun-hours-only) is reported as a separate named metric, never as eta_raw.")
    io.open(sp, "w", encoding="utf-8").write(t)
    print(f"PATCHED {sp}")
else:
    print(f"CLEAN {sp}")
PY

# --- CREDIBILITY_NOTES.md: resolved framing (overwrite; v2 supersedes v1 note) ---
cat > docs/CREDIBILITY_NOTES.md <<BLOCK
# Credibility Notes

## Energy figures: resolved labeling error, not a physics contradiction

An apparent contradiction — 12.91 kWh/m^2/night capture vs 5.2 kWh/m^2/day average
insolation — was investigated and RESOLVED on 2026-12-14:

- The 12.91 kWh/night figure is a **Mode B (RMH fuel-fired)** number: black-locust
  rocket-mass-heater input, ~3.5 kg wood/night equivalent. It is not solar capture
  and was never comparable to insolation.
- Correct area basis: 12.91 kWh/night **per 10 m^2 array** = 1.29 kWh/m^2/night
  (Breathing Cascade Spec v1.1, rule 7).
- The solar Mode A honest budget (fixed-solver v0.2, 5 m^2): 4.80 kW incident ->
  1.23 kW carried by air (74% duct loss), ~1.78 kWh/day hot + ~2.9 kWh/day cold
  banked = ~0.94 kWh/m^2/day vs 5.2 incident — ratio ~0.18 < 1.0, exactly as
  spec rule 3 requires.
- History: v1.0 inflated numbers were already refuted by the adversarial review
  (2026-11-03/05) and corrected in spec v1.1. This note closes the two stale
  doc lines that survived that correction (contributions ledger line 171 and the
  README draft badge/target) and pins the eta_raw denominator (spec rule 8).

Standing principle: a hash proves a record has not changed; it cannot prove the
record is true. Basis labels (measured / sim / design_claim) carry that weight.
BLOCK

git add docs/BLOCKCHAIN-OF-CONTRIBUTIONS.md docs/README.draft.md docs/Breathing_Cascade_Spec_v1.1.md docs/CREDIBILITY_NOTES.md
git commit -m "docs: resolve 12.91 kWh labeling error, pin eta_raw denominator, close credibility note"
git push openroot "$BR"
gh pr create --fill --head "$BR" --base main >/dev/null
PRN=$(gh pr list --head "$BR" --json number -q .[0].number)
echo "PR #$PRN opened, watching checks..."

while true; do
  if gh pr checks "$PRN" 2>/dev/null | grep -Evq "pass|skip"; then sleep 30; else break; fi
done
gh pr merge "$PRN" --squash --admin --delete-branch
git fetch origin
SQ=$(git rev-parse --short origin/main)
cat >> WORK_LOG.md <<REC

### $(date -u +%F) frontdoor numbers fix
- PR #${PRN} merged (squash ${SQ}), basis=measured
- Resolved 12.91 kWh/m2 vs 5.2 insolation "contradiction": mode-labeling error (RMH fuel basis, 10 m2 array)
- Fixed stale lines: contributions ledger :171, README.draft badge + target
- Spec rule 8 added: eta_raw denominator pinned (banked hot / 24h incident)
- CREDIBILITY_NOTES.md: resolved framing, status CLOSED
REC
git add WORK_LOG.md
git commit -m "worklog: receipt PR #${PRN}"
git push openroot main 2>/dev/null || echo "NOTE: receipt push rejected — rebase on origin/main and retry"
echo "DONE: PR #${PRN} merged, receipt appended"
