#!/usr/bin/env bash
set -uo pipefail
cd /home/jesse/openroot

echo "=== [1/6] diagnose correction-cell routing ==="
for w in correction CORRECTION v1 models pricing; do
    echo "-- probe: $w"; CELL_WORD="$w" python3 bin/cell_schema.py fts-probe 2>/dev/null | tail -n 1
done

echo "=== [2/6] GITHUB-HISTORY POD from gitlog ==="
PODS=/home/jesse/pods; mkdir -p "$PODS/github_history"
git log --pretty=format:"%h %ad %s" --date=short -n 200 > "$PODS/github_history/gitlog_last200.txt"
for shard in 1 2 3 4; do
    BODY=$(sed -n "$(( (shard-1)*50+1 )),$(( shard*50 ))p" "$PODS/github_history/gitlog_last200.txt")
    [ -n "$BODY" ] && CELL_BODY="GitHist shard $shard of repo openroot-dossier (jesseray718) most recent 200 commit subjects+dates: $BODY" python3 bin/corpus_expand_v1.py learn >/dev/null
done
TOPS=$(git log --pretty=format: --name-only | sort | uniq -c | sort -rn | head -n 20 | tr "\n" ";")
CELL_BODY="GitHist churn analysis: most-modified paths across all history: $TOPS" python3 bin/corpus_expand_v1.py learn >/dev/null
STATS=$(git log --oneline | wc -l)
CELL_BODY="GitHist stats: openroot-dossier has $STATS total commits on main, authored by Jesse McMillen jrm8908@proton.me UTC-6, working doctrine gate-first no-pushed-history-rewrites payload-never-in-git." python3 bin/corpus_expand_v1.py learn >/dev/null
echo "[ok] github_history pod: $STATS commits mapped, 3 shards + churn + stats cells learned"

echo "=== [3/6] OPTIPLEX ENVIRONMENT POD ==="
mkdir -p "$PODS/env_optiplex"
OB="Optiplex3060 environment: Ubuntu 24.04 kernel $(uname -r) arch $(uname -m). CPU $(nproc) cores. Disk: $(df -h /home | tail -n 1 | awk "{print \$3\" used of \"\$2\", \"\$4\" free\"}"). Memory: $(free -h | awk "/Mem:/{print \$2}"). Python $(python3 --version 2>&1)."
OB="$OB Installed key tools: ollama systemd service on 11434, sqlite3, git $(git --version | cut -d\" \" -f3), tailscaled, syncthing, openssh. Sudo: NOPASSWD whitelists rapl_read.sh. Cron: hourly producer via safe gates. Models: $(curl -s --max-time 4 localhost:11434/api/tags 2>/dev/null | python3 -c "import sys,json; print(\", \".join(m[\"name\"] for m in json.load(sys.stdin).get(\"models\",[])))" 2>/dev/null || echo probe-skipped)."
OB="$OB Ledgers: popw_thermal 8+ blocks OTS-sealed, query_pathways 30+ chained. State: cell store pods/cells.pod.sqlite3 ~17k cells."
echo "$OB" > "$PODS/env_optiplex/env_snapshot.txt"
CELL_BODY="$OB" python3 bin/corpus_expand_v1.py learn >/dev/null
echo "[ok] env_optiplex pod snapshotted + learned"

echo "=== [4/6] A15 ENVIRONMENT POD (from a15 self-report file) ==="
A15F=/tmp/a15_env_report.txt
if [ -f "$A15F" ]; then
    mkdir -p "$PODS/env_a15"
    cp "$A15F" "$PODS/env_a15/env_snapshot.txt"
    CELL_BODY="A15 phone environment report: $(cat "$A15F")" python3 bin/corpus_expand_v1.py learn >/dev/null
    echo "[ok] env_a15 pod learned from report"
else
    echo "[pending] run the a15 self-report script (delivered below) and re-run this section"
fi

echo "=== [5/6] BATTERY ROUND 1: 25 escalating questions (permaculture-threaded) ==="
cat > /tmp/battery_q1.txt <<'Q_EOF'
What is a knowledge pod in OpenRoot and how does it differ from a cell?
What is the difference between the cell store schema (tid, blake3, sha256, prev) and a file pod schema (annotations, blobs, files, keywords)?
How does the FTS5 rank stage select route cells for a question, and why might a correction cell lose to cookbook cells?
Why must the query_pathways ledger be append-only, and what breaks if a pathway row is edited?
What does safe_metered_cycle gate, why 50 minutes, and what unit-error taught us the value of receipts?
Gap question: why did the sealed correction cell about OpenRouter api v1 models pricing fail to flip the retried answer? Name the two possible failure points.
Capability question: how should correction cells and rule cells be boosted in ranking so sealed truths outrank incidental keyword matches?
What is total lexical incidence and why is per-word incidence upstream of ranking and composition?
Permaculture principle 1 Observe and Interact: how does RAPL joule metering embody observing before interacting?
Permaculture principle 2 Catch and Store Energy: where does OpenRoot literally catch energy, and where does it figuratively cache it in pods and pathways?
Permaculture principle 3 Obtain a Yield: what exactly is the yield of a 138 joule sealed cycle, and of the whole popw loop?
Permaculture principle 4 Apply Self-Regulation and Accept Feedback: how does the generator-verifier tier pair implement self-regulation, and what feedback failed in the correction-cell flip?
Permaculture principle 5 Use and Value Renewable Resources: which OpenRoot resources are renewable joules versus consumed dollars, and how should routing prefer renewable?
Permaculture principle 6 Produce No Waste: name three waste streams in the current pipeline (negative joules, duplicate blobs, stale probes) and one fix each.
Permaculture principle 7 Design From Patterns to Details: what self-similar pattern do all pods share, and why is the cell schema the pattern kernel?
Permaculture principle 8 Integrate Rather Than Segregate: how do optiplex and a15 integrate as one system rather than client and server?
Permaculture principle 9 Use Small and Slow Solutions: defend 3b models, 50-minute gates, and 1-question-at-a-time learning against the objection that bigger is faster.
Permaculture principle 10 Use and Value Diversity: why multiple models per tier (0.5b, 3b, 0.8b verifier, coder) instead of one model tuned?
Permaculture principle 11 Use Edges and Value the Marginal: what is the edge zone of the two-node mesh, and what marginal value does the offline replay on weak hardware represent?
Permaculture principle 12 Creatively Use and Respond to Change: how does the correction-cell-plus-learn mechanism respond to being wrong, and what would make it respond faster?
Capability question: what is the latency between a cell being learned and it being answerable in a grounded query? What does tonights flip-failure suggest that latency really is?
