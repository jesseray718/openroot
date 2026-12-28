# Soul Studio — Full Advice Dump v1 (archival copy)
Canonical chat delivery 2026-12-28. Sections 1–13, numbered continuously.
Companion files: GROWTH_PLAYBOOK.md · TODO_CHECKLIST.md · POSTING_SCHEDULE.csv · ASSET_MANIFEST.md · AUDIT_CRITIQUE.md (bundle_v1)

## 1. Strategy & position
1. Compete against ABSENCE OF FEEDBACK, not against AI music tools. Your enemy is silence, flattery, and $60/hr lessons — not Suno/Udio/Yousician.
2. Own ONE wedge: timestamped notes on YOUR take. Everything else is supporting cast.
3. Narrow ICP until proven: home players ~25–45 stuck at plateau ("I've played 10 years, nobody tells me what's off"). "Serious musicians" is the brand promise, not the targeting spec.
4. vs free YouTube/TikTok comments: "an answer in 90 seconds, not in a comment thread."
5. Beta framing is an asset: build in public, ship roadmap votes, earn forgiveness for bugs.

## 2. Product
6. Latency is feature #1: async review via email/push beats a sync spinner. Queue + notify.
7. Failure handling: Gemini-busy → auto-retry + never consume a guest credit; say so on the page.
8. Score calibration: identical-quality takes must not swing ±20 points. Score drift destroys trust faster than any bug.
9. Drill quality gate: every drill must cite a timestamp from the take. Generic drills = churn driver.
10. Progress viz is the retention engine: take-bank diff view (first vs latest per skill). The arc IS the product.
11. Mobile-first uploads: camera-roll pick, built-in trim, PWA later.
12. Default instrument guess = guitar; minimize choice friction at step 3.
13. Backing-track isolation (Pro) is your strongest differentiator vs generic AI — headline it everywhere.
14. Log structured metadata per review (instrument, genre, skill tags): improves prompts AND builds the dataset nobody else has.
15. Keep guardrails: no voice-cloning real artists, no copyrighted-song generation. Terms already say this; enforce technically.

## 3. Pricing & packaging
16. Tier surgery: both paid tiers currently = unlimited reviews; make Pro's upgrade unmistakable (backing-track + chat), consider history-window cap on entry tier (test before shipping — don't anger users).
17. Yearly "two months free" is table stakes; consider deeper yearly-only discount during beta for cash flow.
18. Add a one-time 5-review pack (~$19) for never-subscribe casuals; watch cannibalization.
19. Don't raise prices until proof exists; $9.99→$12.99 usually works AFTER social proof lands.
20. Teacher/Team tier ($29–49/mo, seats + student codes) is the LTV unlock; indie teachers adopt fast, schools are procurement-slow.
21. Fair-use math: define human-unlimited vs abuse-throttled (rate limits, fingerprinting) BEFORE virality finds you.
22. Refund rate <5% ⇒ pricing roughly right; >10% ⇒ product/value problem wearing a pricing costume.

## 4. Conversion & copy
23. A/B the headline: keep "Can you beat 90?"; test "Your friend said it sounds great. The AI didn't." 
24. Real scorecard screenshot ABOVE THE FOLD on landing — show the output, not the promise.
25. Zero forms before first value; ask email AFTER the review completes (+1 credit incentive).
26. Testimonial placement: quotes beside CTAs, not buried on a wall.
27. Keep the honest "reviews may fail" FAQ; add exactly what happens then (auto-retry, credit refunded).
28. Pricing page: show BOTH monthly and yearly prices side by side by default; toggles hide revenue.
29. Archive paused features (tracks/lyrics/loops) out of the main story; one-product clarity converts.
30. One CTA per page. Three choices = zero choices.

## 5. Trust & legal
31. Founder page: real photo + years-playing bio + genres. Face = trust multiplier.
32. Form an LLC before scaling payments; your terms currently make YOU personally the counterparty.
33. Stripe alongside PayPal — card coverage alone measurably lifts conversion; PayPal-only suppresses it.
34. State data retention + deletion-on-request flow explicitly; cheap GDPR-ish insurance.
35. Keep naming Gemini honestly (already done); AI-disclosure norms only tighten.
36. Uploaded covers = user's rights responsibility (terms cover it); never host/generated covers you can't license.
37. NAME COLLISION RISK: search "Soul Studio" surfaces ≥4 unrelated businesses (shopsoulstudio, soulstudio.store, soulstudio.co, soulstudio.world). You don't own the SERP for your own name. Options: trademark early, or lean on getsoulstudio.com exact-match + distinct visual identity. Decide before ad spend.
38. 13+ policy is fine, but watch for under-13 usage patterns (COPPA-adjacent exposure); age-gate honesty matters.

## 6. Retention & loops
39. Habit mechanics: practice is a habit product — weekly challenge emails + streaks (opt-in).
40. "Beat your last score" nudge loop; improvement-based leaderboards (kinder + more shareable than absolute-score boards).
41. Monthly community jam-off bracket; votes bring groups back.
42. Win-back at day-45: "your last take scored 71 — here's today's version of you." Personal delta beats generic reminders.
43. Annual "Wrapped" recap: "12 takes since March, here's your arc" — the most shareable artifact you'll ever ship.

## 7. Competition
44. Map: Yousician/Simply Piano (structured lessons ≠ feedback on YOUR playing), AI transcription apps, and the real competitor: ChatGPT-with-video rising free.
45. Your durable moats, in order: (a) progress-data bank per user, (b) teacher channel relationships, (c) community identity. Model capability itself is rentable by anyone.
46. If Google/OpenAI ships native video-music-feedback, moats (a)+(b) are why you survive. Build them early, not after.

## 8. Ops & finance
47. One weekly spreadsheet: MRR, refunds, churn%, Gemini cost/review, CAC by src=. Know contribution margin PER REVIEW.
48. Contribution-margin rule: Gemini+hosting ≤ $0.50/review or re-price/re-model. Unlimited plans die from this.
49. Cash gates: costs covered ~$500 MRR; contractors/tooling ~$2k; business-decision meeting ~$5k.
50. Automate repeats: posting queue, testimonial collection, UTM link builder, support templates.
51. Support triage: 30 min/day inbox max with canned answers; burnout is a solo-founder exit vector.
52. Primary KPI = completed guest reviews/week (value delivered). Views are vanity; signups and paid are honest.

## 9. Founder brand
53. Unify handles eventually (mikeasy420 across platforms → one recognizable identity).
54. Build in public wins on TikTok: MRR milestones, fails, lessons — founder-journey content outperforms product content.
55. Play on camera yourself: "my own take got scored" weekly = authenticity you cannot buy.
56. First 6 months: reply to EVERY comment and DM. DMs are a growth channel at your stage, not overhead.

## 10. Risk register
57. Platform risk: algorithm shifts/bans → own the email list from day one; it's the only audience you rent-free.
58. API risk: Gemini price/deprecation → abstract the provider; keep an eval set of ~20 known-good takes to regression-test any model swap.
59. Reputation risk: one viral "AI gave me 40/100" thread can sting → scorecards lead with WHAT'S WORKING before fixes; every critique carries a path.
60. Deal-site trap: AppSumo-style lifetime deals early = revenue burn + unlimited-support expectations. Decline until scale justifies.
61. Feature sprawl already bitten (three paused features). Rule: one ship-per-quarter unless a paying-user majority requests otherwise.

## 11. Metrics & decision rules
62. North star: completed guest reviews/week. Secondary: guest→signup %, signup→paid %.
63. Churn >10%/mo at $9.99 = fix product/pricing BEFORE buying traffic; traffic onto a leak bucket is donation.
64. LTV sanity: ~$10 ARPU × ~6-month life ≈ $60 gross; CAC ceiling ≈ $15–20 all-in. Paid ads only inside that envelope.
65. Quarterly: aggregate ALL cancellation reasons; fix the #1; repeat. The cancellation email field is your best free consultant.

## 12. The 30-day sprint
Week 1: trust repairs (stars/examples/fair-use) + analytics + UTM live. Gate: zero unverifiable claims.
Week 2: posting cadence starts (3/wk) + 30 tester seeds + email capture live.
Week 3: communities (2 weeks useful-before-linking) + first 3 YouTube/partnership pitches + giveaway designed.
Week 4: read the data; double the top channel; prep Product Hunt; teacher pilot list of 10.
Gate to Phase 2: guest→paid ≥3% organic. Below that: funnel work, not marketing.

## 13. The one-paragraph honest opinion
The product concept is sound and the copy voice is better than 90% of AI-wrapper launches. But you are pre-trust, pre-distribution, and pre-entity: an unverifiable star rating, no visible output examples, PayPal-as-sole-rail, and DR 0 mean every marketing dollar currently buys leakage. Sequence strictly: prove it publicly (week 1) → deliver value at scale to a seed community (weeks 2–8) → multiply the one channel that shows up in the data (months 2–4) → raise ARPU through teachers instead of squeezing consumers (months 4–8). The moat is not the model; it's the progress bank, the teacher relationships, and the community identity you build while the model race stays someone else's problem.
