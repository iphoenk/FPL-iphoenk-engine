# BARATAYUDA V12-R — Phase 19 Production Acceptance Gates

Evaluated independently, per BARATAYUDA Section 19. Each gate below is marked:

- **VERIFIED (this session)** — checked directly in this pass, with the evidence cited.
- **EVIDENCED (prior repo record)** — supported by an existing, dated README/docs entry from earlier work, not re-verified by me in this session.
- **NOT VERIFIED** — genuinely unknown from this sandbox; no fabricated status.
- **BLOCKED** — explicitly cannot be checked here (private credentials, natural scheduler proof, etc.).

This document does not declare `FULL_GREEN_PROD`. See **Final status** at the end for why, and the required owner actions.

---

## CODE

| Requirement | Status | Evidence |
|---|---|---|
| Required CI passes on the exact deployed SHA | VERIFIED (this session) | Commit `08c2504` (HEAD of `baratayuda-v12r-phase0-audit`) — all 30 check-runs `success`/`skipped`, zero `failure`, confirmed via `gh api .../commits/08c25045.../check-runs`. This is the PR branch HEAD, not `main`; nothing in this branch has been merged. |
| Unit tests pass | VERIFIED (this session) | `tests/test_player_events_posterior_predictive.py`: 119/119 passing (13 new this session: D1–D13). |
| Integration tests pass | VERIFIED (this session) | `tests/test_fpl_master_v12_decision_conformance.py::test_AA_...` feeds the real `_run_or_skip_package_monte_carlo()` MC-OFF output into the real `validate_v12_decision_semantics` QA gate end-to-end — `PASS`, `canonical_v12_compliant=True`. |
| Regression tests pass | VERIFIED (this session) | 344/344 passing across every direct consumer of `v12_player_events.py` (the module touched this session); `v12-shard-core-08` (the CI shard that failed on the governance baseline mismatch) re-run clean at 156/156 after the fix. |
| Legacy evidence preserved | VERIFIED (this session) | D1 test asserts `project_player_fixture()`'s own output is byte-identical before/after the new scenario-package function exists (pure relabeling, not a rewire). Canonical MC500K benchmark evidence (`v12r-shadow-execution-multiseed-20261210.json`) was read, not altered or regenerated. |

A **full** unmodified-repo test suite run (`pytest tests/`) was attempted in the background this session and did not finish inside the sandbox's time budget (killed at the 300s timeout, no output). It was not treated as a pass or a fail — it is simply not evidence either way. The targeted runs above cover every file this session actually touched and their direct consumers; they do not cover modules nobody touched this session.

## DATA

| Requirement | Status | Evidence |
|---|---|---|
| Required factual data is fresh | EVIDENCED (prior record) | README documents dated, specific V6 acquisition work (ESPN range-error bound, ESPN current-day refresh, identity gap classification — all 9 Dec/4 Dec 2026) but I did not re-run or re-check freshness this session. |
| Full universe is accounted for | NOT VERIFIED | Not checked this session. |
| All 20 EPL clubs are accounted for | NOT VERIFIED | Not checked this session. |
| Relevant competition coverage is verified | EVIDENCED (prior record), partial | README's IMP-02 entry documents two of three RED providers (Understat, FotMob) as confirmed durable rejections, not transient — i.e., **known, bounded gaps**, not full coverage. Opta/The Analyst could not even be probed (network egress blocked). |
| Missing fields are explicitly classified | EVIDENCED (prior record) | README's identity-gap-classification entry (9 Dec 2026) — `PROVIDER_LIMITATION` / `NOT_PROVEN` classification exists and was merged. |
| Private owner-team baseline is valid for actionable recommendations | **BLOCKED** | Owner's private FPL team (3462711) and mini-league (9477) credentials are not available in this sandbox. Public `bootstrap-static` is reachable; private team/league endpoints are not. This is the same blocker already on record for Phase 7. |

## FOOTBALL INTELLIGENCE

Per the Phase 2 audit (`docs/baratayuda/v12r-phase2-football-intelligence-audit.md`), checked against the mandate's literal text:

| Requirement | Status | Evidence |
|---|---|---|
| Player intelligence works | PARTIAL — one confirmed gap | EXISTS, but BARATAYUDA's explicit requirement to separate "last three player appearances" from "last three team fixtures" has zero matches anywhere in `src/` (confirmed by direct grep, not inference). |
| Team intelligence works | EVIDENCED (prior record) | Not independently re-verified this session beyond the audit's existence mapping. |
| Opponent intelligence works | EVIDENCED (prior record) | Same. |
| Coach intelligence works | PARTIAL — pattern layer missing | Raw evidence exists (`fotmob_tactics.py::_coach()`, manager-appointment/formation-history flags), but no module turns it into the longitudinal per-club pattern layer BARATAYUDA asks for. "Recent official press-conference information" ingestion does not exist; the only codebase hit is a disclaimer that this is explicitly **not** modeled. |
| Set-piece intelligence works | NOT VERIFIED | Not covered by this session's audit pass. |
| Tactical matchup works | NOT VERIFIED | Not covered by this session's audit pass. |
| Fatigue and rotation intelligence works | PARTIAL | `v12_contextual_dynamics.py::data_capability_audit()` self-rates `"substitution_timing": "PARTIAL"` — this is the module's own declared status, not my inference. |
| Position-specific screening works | EVIDENCED (prior record) | `dss_watchlist.py` / `dss_watchlist_runtime.py` confirmed to exist with mature, named infrastructure (Phase 3 survey); behavior not re-verified by execution this session. |

## MODEL

| Requirement | Status | Evidence |
|---|---|---|
| Analytical decision path works without Monte Carlo | VERIFIED (this session) | `test_AA` (above): real MC-OFF output passes the real QA gate, `mc_execution_state=="NOT_RUN"`. |
| Expected-points model is evaluated | VERIFIED (this session) | `v12_player_events.py::project_player_fixture` already computes a full discrete joint predictive PMF with governed P10–P95 quantiles; confirmed canonical via its own test suite, not assumed. |
| Scoring is explainable | VERIFIED (this session) | New `derive_expected_points_scenario_package()` exposes ranked `main_supporting_factors` and `main_risks` derived from the model's own existing fields (components, PDNP, DEFCON sample quality, calibration status, blank-gameweek probability) — tests D5–D7 confirm this. |
| Anti one-hit bias works | NOT VERIFIED, existence only | `canonical_decision_methodology.py` has `robustness`/`expected_regret` machinery (a concentration/regret concept, the closest match to "anti one-hit bias" in this repo) — confirmed to exist via grep, but not traced end-to-end or exercised by a test this session. Do not read this as "works." |
| Simulation is optional | VERIFIED (this session) | Same `test_AA` evidence — simulation is skippable and the QA gate accepts the skip as a first-class, non-degraded state. |
| Model limitations are disclosed | VERIFIED (this session) | Scenario package's calibration caveat fires whenever `calibration_hook.status=="NO_SETTLED_SAMPLE"` or sample size is 0 (test D7); disciplinary rate explicitly tags itself `ZERO_PRIOR_NO_CALIBRATED_BASE_RATE_AVAILABLE_YET` rather than presenting an invented number as calibrated. |
| No unsupported probability claims | VERIFIED (this session), for the two new inputs | Disciplinary rate uses a declared zero prior, not a fabricated league-average. Goals-conceded deduction is explicitly labeled `LINEAR_APPROXIMATION_OF_FLOOR_DIVISION_EXPECTATION`, not presented as exact. This claim is scoped to the two functions added this session, not a full-repo audit of every probability statement. |

## COMPETITIVE INTELLIGENCE

**BLOCKED**, entirely — same root cause as the DATA gate's private-baseline item: no access to the owner's private team (3462711) or mini-league (9477) in this sandbox. Nothing under this gate (top-10 mini-league processing, rival exposure, evidence-based differentials, owner-objective-aware transfer/captaincy decisions) can be genuinely exercised or verified without that access, whatever named infrastructure exists in the repo.

## PERFORMANCE

| Requirement | Status | Evidence |
|---|---|---|
| Runtime measured | VERIFIED (this session) | `docs/baratayuda/v12r-phase12-performance-engineering.md`, built from the real 20-seed shadow-execution JSON (not a new synthetic benchmark). |
| Compute reduction measured | VERIFIED (this session) | MC-DEEP: 86.4% mean wall-time reduction vs MC-LEGACY, 20/20 convergence PASS. MC-STANDARD/LITE show larger raw reductions (96.4%/98.0%) but weaker convergence evidence (14/20, 4/20 PASS) — reported honestly, not cherry-picked. |
| No unnecessary MC500K dependency | VERIFIED (this session) | Phase 10 doc: routine hourly monitoring path (`v12_p6_selective_refresh.py`) only reads an already-computed `monte_carlo` dict, never invokes simulation. |
| No material validated decision-quality regression | NOT VERIFIED | This session measured runtime and QA-gate compatibility, not decision-quality (e.g., calibration/accuracy) delta between MC-ON and MC-OFF paths. Not claimed either way. |

## TRIGGER

**NOT VERIFIED.** Genuine GPT scheduled execution, by definition, requires observing a real external scheduler firing against this repository over time — not something checkable from a single sandboxed session. I did not fabricate a check for this. External clock is documented elsewhere in README as implemented but explicitly INACTIVE (`FPL_EXTERNAL_CLOCK` unset) — consistent with "external clock is not a mandatory gate," but that is a different claim from verifying genuine scheduled execution occurred.

## DELIVERY

**NOT VERIFIED this session.** README has prior dated entries describing a verified-pointer mechanism, presentation-contract validation, and readback checks (e.g., the 25 Oct 2026 entries), but none of these were re-exercised or re-checked by me in this pass — I am not re-asserting them as current without having looked, and I am not claiming they are broken either. This is a genuine gap in this pass's coverage, not a finding.

## NATURAL PRODUCTION

**BLOCKED / NOT VERIFIED.** BARATAYUDA explicitly requires at least three consecutive genuine due production occurrences, observed in the wild, and explicitly forbids substituting routine monitoring runs for untested report modes. Nothing in this sandboxed session can produce or observe that — it requires real elapsed time against a live scheduler and real owner-visible delivery. This is not something any amount of work in this environment can satisfy; it requires the owner's own observation over multiple real occurrences after deployment.

---

## Final status

**READY_WITH_LIMITATIONS at best for the code/model surface actually touched this session; NOT_READY for a full-system declaration.**

I am not declaring `FULL_GREEN_PROD`. Per the mandate's own instruction, that status requires all required gates to be **genuinely** satisfied, and several here are not:

- **BLOCKED, requiring owner action:** private owner-team/mini-league credentials (DATA, COMPETITIVE INTELLIGENCE) — the owner would need to either provide session credentials for this sandbox, or run/verify this slice in an environment that already has them.
- **Cannot be satisfied from any sandbox, by construction:** TRIGGER's genuine-scheduled-execution verification and NATURAL PRODUCTION's three-consecutive-occurrence requirement — these need real elapsed time on the owner's live deployment, observed by the owner.
- **Not verified, not blocked — just not yet done this session:** DELIVERY re-verification, DATA universe/20-club accounting, several FOOTBALL INTELLIGENCE subsections (set-piece, tactical matchup, team/opponent intelligence), MODEL's anti-one-hit-bias end-to-end trace, PERFORMANCE's decision-quality-regression check.

What genuinely is solid, with direct evidence from this pass: CI is green on the exact HEAD SHA; the canonical xPts engine and its two new Phase 5 scoring inputs are tested and additive (legacy output unchanged); the QA gate's MC-OFF acceptance path is proven end-to-end, not just read in source; and the measured performance numbers come from a real prior benchmark, not an invented one.
