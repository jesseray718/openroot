# Fair-Use Clause Draft v1 — for Terms of Service ("Plans and payments" section)
Placement: new subsection under Terms §"Plans and payments", plus one FAQ line
on /pricing. Tone matches existing plain-English terms. This protects the
unit economics of "unlimited" plans WITHOUT breaking the promise to humans.

--- DRAFT CLAUSE TEXT ---
## Fair use of unlimited reviews

"Unlimited" means unlimited for you as a person practicing music. To keep the
service fast and affordable for everyone, paid plans include reasonable-use
limits designed never to bind a real musician:

- Review pace: we may temporarily pause new review submissions if your account
  submits an unusual burst (for example, hundreds of uploads in a short window)
  so shared infrastructure stays available for everyone. Paused submissions
  queue automatically; nothing you paid for is lost.
- File limits already published on the upload page apply (prepared uploads
  under 250 MB; audio trimmed to the first 3 minutes; video reviewed for the
  first 60 seconds).
- Automated access: scraping, bulk-account scripting, reselling review credits,
  or using Soul Studio inside an automated pipeline is not permitted and can
  end your plan. A musician uploading their own takes is always welcome,
  at any volume a human can produce.
- If we ever change these limits materially, we will email paid subscribers
  at least 14 days ahead and honor your current period.

Failed reviews never consume a free credit or count toward your plan usage.

--- COMPANION FAQ LINE (for /pricing FAQ block) ---
Q: What does "unlimited" really mean?
A: Unlimited for a human practicing music — upload as many of your own takes
   as you like. We only throttle automated bursts so the service stays fast
   for everyone. Failed reviews never count against you.

--- IMPLEMENTATION NOTES (product side, not legal text) ---
[ ] Rate-limit middleware: e.g., >N submissions/hour or >M/day per account →
    soft-queue + email notice (never silent failure; silent failures generate
    support tickets and chargebacks).
[ ] Abuse signals to watch: same-file re-uploads, API-pattern timing, many
    accounts per payment fingerprint.
[ ] Cost telemetry per review (Gemini tokens × price) logged weekly; if
    median cost/review rises above the $0.50 guardrail, revisit caps BEFORE
    raising prices on users.
[ ] Keep clause language revocable-with-notice (last bullet) — unilateral
    mid-period changes are refund-magnet territory and PayPal dispute bait.

--- LEGAL HYGIENE NOTES ---
- This draft is plain-English operational policy, not legal advice; have it
  reviewed once you form the entity (LLC step in advice dump §5).
- Consistency check: refund policy already says failed studio-track generation
  auto-refunds credits — mirror that honesty here (failed reviews cost nothing).
- Consumer-protection note: "unlimited" claims are scrutinized by FTC/BBB-type
  bodies when hidden caps exist; a PUBLISHED reasonable-use policy like this
  one is the compliant shape. Never ship unlimited marketing + secret throttling.
