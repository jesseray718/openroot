# OpenRoot — Running Worklog (narrative)

Format: newest first. One entry per work session: what was attempted, what
actually happened, what it unblocked. Evidence receipts stay in
state/heart/WORKLOG.md and the vault chain; this file is the human-readable story.

## 2026-12-15 (evening)
- Shipped the front door: research brief, claims table, README hero, review-request
  issues #249-251. All green, all sealed (chain rows 88-90).
- Built self-repair: autohealer v1->v2, */5 cron, 4 failure classes, 12s measured heal.
- Built the crew substrate: task queue (sqlite, 4 classes, smoke PASS), intake
  adapter from healer receipts, dispatcher (pinned-roster-gated), crew fetch
  (synthesizer pinned; coder/verifier/analyst downloading in tmux).
- a15 inheritance: keeper loop (chain verify-before-adopt, hash-diff pods, fts
  proof, boot persistence) staged; Qwen3-1.7B download blocked on missing hf CLI
  in Termux - install pip huggingface_hub[cli] and rerun.
- Bot-harvest v1 written: recurrence detector over queue+worklog shapes.
- 2026-12-16T05:05Z dispatch: FIRST FULL CREW TRAVERSAL completed mechanically (enqueue-claim-generate-score-verdict) but with impostor on seat: healer relaunch put workhorse-4B on 8010, dispatcher's health-check adopted it, 2 tasks BOUNCED (verifier score=none), 1 orphaned by trace timeout. FIX: identity gate installed in launch_seat (curl /props must match roster pin file, else kill+relaunch). basis=measured. Healer cron paused until healer v3 learns the roster.
