# BARATAYUDA V12-R — Phase 12 Performance Engineering: measured evidence

Status: PARTIAL, scoped to what the adaptive Monte Carlo work (Phase 6)
already measured. This is not a repository-wide performance engineering
pass (caching, vectorization, batch scoring, incremental updates — see
"Not attempted" below); it is the honest runtime evidence Phase 12
explicitly asks for, derived from data this branch already produced
rather than a new benchmark invented for this document.

## What was actually measured

The 20-seed shadow execution (`docs/baratayuda/v12r-shadow-execution-
multiseed-20261210.json`) recorded real `time.perf_counter()` wall-clock
seconds for every tier/seed combination, run against the repository's
own existing bounded acceptance fixture
(`src.engines.v12_monte_carlo_acceptance.build_acceptance_fixture`), on
this sandbox's 2-core environment. Aggregating those real timings
(not re-measured or re-estimated for this document — same JSON file,
same 20 runs per tier):

| Tier | Paths | Mean wall time | Min | Max | Reduction vs MC-LEGACY |
|---|---|---|---|---|---|
| MC-LEGACY (canonical, 500K paths) | 500,000 | 2.074s | 1.644s | 2.318s | - (baseline) |
| MC-DEEP | 50,000 | 0.282s | 0.247s | 0.330s | 86.4% |
| MC-STANDARD | 10,000 | 0.075s | 0.070s | 0.080s | 96.4% |
| MC-LITE | 1,000 | 0.041s | 0.038s | 0.069s | 98.0% |

## Against BARATAYUDA's proposed targets

BARATAYUDA Phase 12 proposes (as explicitly non-binding, "subject to
baseline measurement") targets including "at least 50% reduction in
routine execution runtime" and "materially lower DEEP runtime when
analytical decisions are sufficient."

- **MC-DEEP already exceeds the 50% target on its own** (86.4%
  measured reduction) while holding full convergence evidence (20/20
  PASS, stdev 0.016 per the Phase 6 shadow-execution report) — i.e.
  this tier is both faster and still decision-quality-sound by the
  same evidence already gathered for Phase 6.
- MC-STANDARD and MC-LITE show larger raw reductions (96-98%) but
  their own convergence evidence is weaker (14/20 and 4/20 PASS
  respectively) - BARATAYUDA's own instruction ("no statistically or
  operationally meaningful degradation in validated decision quality")
  means these two tiers are not yet claimable as production-ready
  performance wins on this evidence alone, independent of their
  speed.
- "Zero mandatory Monte Carlo iterations for routine monitoring" and
  "for universe screening": the adaptive tier resolver already
  supports this directly - `resolve_adaptive_mc_tier()` maps
  `MC_NOT_REQUIRED` invocation-policy routes to `MC-OFF` (0 paths),
  and `_run_or_skip_package_monte_carlo()` returns a `NOT_RUN`
  execution_state without invoking the simulator at all for that
  case. This was implemented and tested in Phase 6; it directly
  satisfies this Phase 12 target once `V12R_ADAPTIVE_MONTE_CARLO` is
  enabled.

## What this measurement does NOT show

- This is Monte Carlo simulation wall time only, isolated and run
  against the small bounded acceptance fixture used for shadow
  testing - not the Monte Carlo share of a full, real DEEP occurrence
  against the whole player universe. The real production DEEP-
  pipeline runtime share of Monte Carlo (as opposed to this isolated
  benchmark) was flagged as not yet measured back in the Phase 0.3
  baseline document, and remains not measured here either - it would
  require invoking the repository's own `V12_STAGE_PROFILE_DIR`
  profiling mechanism against a real run, which needs production data
  access this sandbox does not have.
- This says nothing about the other Phase 12 targets: caching
  (match/player/team-level feature caching), vectorized calculations,
  batch scoring, selective recomputation, or incremental updates. None
  of those have been attempted in this work stream. The repository
  may already implement some of these elsewhere (V3's REC-18/REC-19
  "source/weather freshness reuse" and "persistent runtime
  reuse/cache" are marked DONE PROD CORE in `MASTER_TASK_LIST_V3.md`,
  which is suggestive but was not independently re-verified here
  against BARATAYUDA's specific Phase 12 wording).
- The 2-core sandbox this measurement ran in is not representative of
  the real CI/production runtime environment; absolute seconds here
  are illustrative of relative tier cost, not a production SLO claim.

## Honest conclusion

Real, measured evidence (not fabricated) supports one specific,
narrow performance claim: enabling MC-DEEP as the adaptive default for
routes that do not strictly require the full 500K-path canonical run
would cut Monte Carlo wall time by roughly 86% in this benchmark while
keeping full convergence evidence intact. This is a genuine instance of
BARATAYUDA Phase 12's "materially lower DEEP runtime when analytical
decisions are sufficient" target, grounded in Phase 6's own test
evidence rather than invented for this document. Everything else Phase
12 asks for - caching, vectorization, batch scoring, a real production
occurrence profile - remains unmeasured and is not claimed here.
