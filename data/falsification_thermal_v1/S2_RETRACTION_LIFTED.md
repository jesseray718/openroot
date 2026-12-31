# S2 Retraction Lifted + Lineage Decision — pytest receipt summary

Date: 2026-12-31 · Environment: /tmp/pytestenv venv (pytest 9.2.0, system python 3.12;
the product venv at ~/.hermes has no pytest — noted so future reruns reproduce)

## Retraction lift (closes S2_FALSIFICATION_RESULTS.md open item)

The r32 handoff claim "Tests prove inequality drops + cap holds" was RETRACTED for the
product copy while test_uplift_lifts_bottom_first could not pass (poor got 55.57 < 90).
After the F-B/F-C fixes AND repair of three pre-existing test-file defects, the suite
runs GREEN under real pytest: 7 passed (s2_pytest_green.txt, banked).

Test-side defects found and repaired during this pass (tests/test_core.py):
  T1 typo `core.carnet_from_c` (never existed; AttributeError since creation) ->
     module API is carnot_from_c/carnot_efficiency. Fixed both references.
  T2 second-layer conflation: old assert demanded carnot_from_c(127,27)==0.25 exact,
     but the VERIFIED anchor (lumo handoff 2026-09-13) is Carnot(400K/300K)=0.25 at
     the KELVIN level; the Celsius route adds 273.15 giving 0.249906... (correct
     physics). Test now asserts the Kelvin identity exactly + Celsius route approx.
  T3 mathematically impossible bound: gini([0,100]) > 0.9 asserted, but the Gini
     upper bound for n=2 is (n-1)/n = 0.5 and the implementation's 0.5 is CORRECT
     (hand-verified: 2*200/(2*100) - 3/2 = 0.5). Intent preserved with an n=100
     concentration vector (bound 0.99); the [0,100] case now asserts 0.5.
  No production code touched in these repairs — core.py/agape_distribution.py were
  already correct on these axes; the TESTS were wrong. This is why the suite had
  never been green and the handoff claim could not be trusted as written.

Green-run facts: 7 passed / 0 failed, 0.02s, exit 0. Includes the two agape tests
that the retraction hinged on: test_uplift_lifts_bottom_first (poor>=90 via uplift)
and test_contributor_reward_capped (brake holds).

## Lineage decision (F-D) — product tree canonical

Decision record, basis in corpus:
  - lumo handoff 2026-09-14 night (pod.db artifact_fts rowid:32): "openroot-product
    built at /home/jesse/src/openroot-product: FastAPI thermal API :8790 ... keys db"
    — the product tree is the deployment lineage.
  - Grok delivery (same handoff): openroot-product-grok built BY THE UNTRUSTED-NODE
    PROTOCOL ("GROK DELIVERY (untrusted-node protocol — first exercise)"), its own
    audit flagged layer-1 identities held verbatim. It is a parallel experiment,
    NOT the deploy target.
  - The grok variant's distribute() differs in surface behavior (gini_before 0.98 vs
    0.489 on identical inputs — different metric construction), confirming divergence.
DECISION: /home/jesse/src/openroot-product is canonical. The grok copy is retained
read-only as reference implementation; any future port must re-run this falsification
harness against it before adoption. The F-B/F-C class bugs existed ONLY in the product
lineage; grok independently passed both repros, which corroborates the fix direction
rather than competing with it.

## Push status

See session report: openroot main pushed to origin (github.com/jesseray718/openroot);
openroot-product chore branch + master fast-forward state recorded per operator push
authorization of 2026-12-31.
