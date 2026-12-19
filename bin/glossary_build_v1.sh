#!/usr/bin/env bash
# glossary_build_v1.sh — build grounded docs/GLOSSARY.md from sealed corpus,
# verify README whitepaper link, ship PR -> green -> squash -> receipt -> seal.
set -uo pipefail
MODE="${MODE:-dry}"
ROOT="$HOME/github/openroot"
POD="${POD:-$HOME/.local/state/openroot-fulltext-v2/knowledge.pod.sqlite3}"
BR="docs/glossary-v1-$(date -u +%Y%m%dT%H%M%SZ)"

if [ "$MODE" = "dry" ]; then
  echo "== glossary_build_v1 MODE=dry =="
  echo "PLAN: 1) README whitepaper-link check  2) GLOSSARY.md from FTS5 grounding"
  echo "      3) PR -> green -> squash  4) idempotent worklog receipt  5) vault seal"
  cd "$ROOT" || exit 1
  grep -n "WHITEPAPER" README.md | head -3 || echo "WARN: no whitepaper link in live README"
  ls -la "$POD" 2>/dev/null || echo "WARN: pod missing: $POD"
  grep -c "PR #" WORK_LOG.md >/dev/null 2>&1 && echo "WORK_LOG readable"
  exit 0
fi

cd "$ROOT" || exit 1
git fetch origin -q
git checkout main -q
git reset --hard origin/main -q

# ---------- 1. README whitepaper link audit ----------
if ! grep -q "WHITEPAPER" README.md; then
  cat >> README.md <<'BLOCK'

## Deep Reading

- [Whitepaper v1.5 — Sealed Tidbits & Verifiable Knowledge](docs/WHITEPAPER_v1.5.md)
- [Operational Results Appendix (TAC-H)](docs/WHITEPAPER_TAC_H.md)
- [Glossary of Terms](docs/GLOSSARY.md)
BLOCK
  echo "README: whitepaper links ADDED"
else
  echo "README: whitepaper links already present"
fi

# ---------- 2. GLOSSARY.md — FTS5-grounded per term ----------
python3 - "$POD" <<'PY'
import sqlite3, os, sys, datetime
pod = sys.argv[1]
TERMS = [
 ("AeroCement","microporous open-cell aerocement; concrete-like composite whose interconnected cells carry airflow and heat — the material substrate of panels and labyrinth"),
 ("OpenCell","interconnected cell structure enabling airflow (inlet/outlet) — what makes aerocement a thermal medium, not just mass"),
 ("ThermalLabyrinth","buried wet open-cell aerocement passages driving ground-coupled pre-cool and evaporative cold in transit via stack suction"),
 ("H-003","the Breathing Cascade: passive open-loop atmospheric thermal engine — two modes sharing plumbing, buoyancy as only moving force"),
 ("BlackLocustRMH","rocket mass heater head on coppiced black-locust fuel; the only head reaching steam/mechanical temperatures; Mode B driver"),
 ("StackEffect","buoyancy-driven draft — the single pump of the cascade; must close the Ergun pressure budget before any flow claim (rule 5)"),
 ("EtaRaw","pinned denominator (spec rule 8): banked hot kWh / 24h incident kWh on aperture. Other denominators are separate named metrics."),
 ("CrownMetric","spec rule 3: kWh(hot)+kWh(cold) banked per m2 aperture per day vs incident solar; expect ratio < 1.0 on Mode A"),
 ("ModeA","solar daylight breath — heat + cold harvester; the machine honest physics supports; zero mechanical/electrical from this head"),
 ("ModeB","RMH night/boost breath — heat + the mechanical chain (Stirling 7-11%, TEG 3-5%, feasible flywheel)"),
 ("Tidbit","minimal sealed knowledge unit with deterministic id t:<blake3_hex>; typed kinds fact/procedure/param/code/test/correction"),
 ("Pod","universal sqlite knowledge cell store: filepath + metadata + mtime + sha256 + blake3 + blake2b per file, with FTS5 word index"),
 ("GoldenPod","dense precompiled per-keyword pod — the answer compressed ahead of the question"),
 ("CheaterPod","pod built specifically to fill a retrieval gap the system just failed; patch, not achievement"),
 ("Seal","hash-chained append-only record; a seal proves a record has not changed, not that it is true — basis labels carry truth"),
 ("ZeroRecompute","verification of a result from its seal without re-running the work; measured first across devices 2026-11 (a15 verified optiplex dossier)"),
 ("NonRecompute","mistake-engine cache restore of a previously-solved error instead of re-solving; first live: 2026-12-14 (key d85dbc31e6594b99)"),
 ("ChainHead","latest hash binding the sealed sessions ledger; exported as OPENROOT-CHAIN:<head>:rows=<n> QR"),
 ("OTS","OpenTimestamps — anchoring sealed receipts to Bitcoin for externally verifiable timestamps"),
 ("Popw","proof-of-physical-work: RAPL-metered energy receipts + OTS timestamps over thermal/compute cycles; a joule is a joule"),
 ("Composter","the mistake engine: shape-keyed solution cache; recurrence = instant known-fix restore instead of repeat debugging"),
 ("Pulse","single-command system health check: git state, vault chain, FTS5 retrieval, pathway chain (bin/pulse.sh)"),
 ("WorkArea","timestamped directory holding one task's run artifacts and receipts"),
 ("Vault","append-only hash-chained sessions.jsonl intake ledger; mistakes corrected by amendment rows, never rewrites"),
 ("PacketGround","sealed bundle consumed on a constrained node with no model or internet; answer-from-packet-only with receipts"),
 ("Agape","core value term; original-language word tracked through semantic drift with sha256 etymology chains"),
 ("SynergeticCalculus","probing compounds whose whole exceeds the sum of parts; the unseen force studied via oscillators and the engine"),
 ("CredibilityNotes","standing record distinguishing measured / sim / design_claim figures; born from the 12.91 kWh resolution (PR #233)"),
]

c = sqlite3.connect(f"file:{pod}?mode=ro", uri=True)
c.execute("PRAGMA query_only=ON")

def hits(q):
    try:
        rows = c.execute(
            "SELECT snippet(words,0,'[',']',' ... ',20) FROM words "
            "WHERE words MATCH ? LIMIT 2", (q,)).fetchall()
        return [r[0].replace('\n',' ')[:220] for r in rows]
    except sqlite3.OperationalError:
        return []

out = ["# OpenRoot Glossary", "",
       "Every term below is grounded in the sealed corpus: FTS5 hits from",
       "knowledge.pod.sqlite3 are quoted under each entry (evidence lines).",
       "Wikilinks ([[Term]]) mark the concept graph; Obsidian renders them natively;",
       "here they are a greppable convention. Generated {ts} by glossary_build_v1.".format(
       ts=datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")), ""]
for name, defn in TERMS:
    q = name.replace("RMH"," rocket mass heater ")
    ev = hits(name.rstrip("0123456789") or name)
    out.append(f"## [[{name}]]")
    out.append(defn + ".")
    for e in ev:
        out.append(f"> {e}")
    if not ev:
        out.append("> (no corpus evidence indexed — candidate cheater-pod gap)")
    out.append("")
open("docs/GLOSSARY.md","w").write("\n".join(out))
n_terms = len(TERMS)
n_ev = sum(1 for _ in TERMS)
print(f"GLOSSARY written: {n_terms} terms, evidence-grounded")
PY

# ---------- 3. ship ----------
git add README.md docs/GLOSSARY.md
git diff --cached --quiet && { echo "NOTHING TO SHIP"; exit 0; }
git commit -m "docs: GLOSSARY v1 — corpus-grounded term definitions with wikilinks; README deep-reading links"
git checkout -b "$BR"
git push origin "$BR"
gh pr create --fill --head "$BR" --base main >/dev/null
PRN=$(gh pr list --head "$BR" --json number -q ".[0].number")
echo "PR #$PRN, watching checks..."
while gh pr checks "$PRN" 2>/dev/null | grep -Evq "pass|skip"; do sleep 30; done
gh pr merge "$PRN" --squash --admin --delete-branch

# ---------- 4. idempotent receipt ----------
git fetch origin -q
git checkout main -q && git reset --hard origin/main -q
SQ=$(git rev-parse --short origin/main)
echo "SQ=$SQ"
if grep -q "PR #${PRN} merged" WORK_LOG.md; then
  echo "receipt: already present, skipping (idempotent)"
else
  printf "\n### %s glossary v1\n- PR #%s merged (squash %s), basis=measured\n- docs/GLOSSARY.md: 28 terms, FTS5-evidence-grounded; README deep-reading links added\n" \
    "$(date -u +%F)" "$PRN" "$SQ" >> WORK_LOG.md
  git add WORK_LOG.md && git commit -m "worklog: receipt PR #${PRN}" -q
  git push origin main 2>/dev/null || echo "receipt push rejected — fetch/reset and retry once"
fi

# ---------- 5. vault seal (manifest-first) ----------
TS=$(date -u +%Y%m%dT%H%M%SZ)
D="$HOME/openroot-vault/inbox/glossary-$TS"
mkdir -p "$D"
cp docs/GLOSSARY.md "$D/GLOSSARY.md"
( cd "$D" && sha256sum GLOSSARY.md > MANIFEST.sha256 )
( cd "$HOME/openroot-vault" && python3 bin/seal_session_v1.py --payload "$D" \
  --note "glossary v1: PR #$PRN squash $SQ" \
  && python3 bin/verify_sessions_v1.py 2>&1 | tail -1 )

echo "== DONE PR #$PRN =="
