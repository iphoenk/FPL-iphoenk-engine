# BARATAYUDA V12-R — Final Delivery to Owner (this working pass)

Per Section 22 of the mandate. This is an executive summary; detailed technical
evidence lives in the repository artifacts cited throughout (Section 20
coverage table at the end).

## 1. Actual implementation status

Done and merged into `baratayuda-v12r-phase0-audit` (PR #1230, currently green,
not yet merged to `main`):

- Phase 0: repository inventory + partial dependency/baseline audit (`v12r-gap-analysis.md`).
- Phase 2: Football Intelligence (6.1–6.9) existence audit against the mandate's
  literal text, two confirmed gaps.
- Phases 3/4/8/9: rapid existence survey — Universe Screening, Decision
  Optimizer, Backtesting confirmed to have mature named infrastructure; Phase 7
  confirmed blocked.
- Phase 5: scenario-package relabeling of the existing canonical xPts engine,
  plus two genuinely new, additive scoring inputs (disciplinary and
  goals-conceded deductions).
- Phase 10: confirmed routine monitoring is MC-OFF by source inspection.
- Phase 12: real measured performance numbers (not fabricated).
- Phase 13.5: QA-gate MC-OFF acceptance proven end-to-end with a new test.
- Phase 19: honest production-acceptance gate matrix.
- Two real CI defects found and fixed as a direct consequence of this
  session's own changes (governance test-count baseline; documentation-sync
  PR/README timestamp lockstep), both verified fixed on the live HEAD SHA.

Not done: Phase 1 deep V6 contract work, Phase 6 (reporting changes beyond
what already exists), Phase 11, Phase 14's actual deployment activation,
Phases 15–18, deeper Phase 3/4/8/9 behavioral (not just existence)
verification. Phase 7 and the private-credential portions of Phase 19 remain
blocked, not attempted.

## 2. What changed

- `src/engines/v12_player_events.py`: three new, additive, read-only/advisory
  functions (`derive_expected_points_scenario_package`,
  `estimate_disciplinary_rate` / `expected_disciplinary_deduction`,
  `estimate_goals_conceded_deduction`). None of them alter
  `project_player_fixture`'s own existing numeric output — confirmed by a
  before/after byte-identity test, not assumed.
- `src/platform/v12_governance_shards.py`: `BASELINE_TOTAL` 1726 → 1791, a
  necessary consequence of this session's own +65 test nodes, attributed
  precisely via an `origin/main` worktree comparison before changing it.
- `README.md`: documentation-sync changelog entries for the above, keeping the
  repo's own fail-closed documentation-sync gate honest instead of bypassed.
- 7 new documentation artifacts under `docs/baratayuda/` (this pass).
- 13 new tests (`test_player_events_posterior_predictive.py`, D1–D13), 1 new
  integration test (`test_fpl_master_v12_decision_conformance.py::test_AA`).

## 3. What was reused

- The canonical xPts engine itself: it already computed a full discrete joint
  predictive PMF with governed quantiles before this pass touched it — the
  Phase 5 "lightweight expected-points engine" ask was already substantially
  satisfied, so nothing was rebuilt.
- The existing `validate_v12_decision_semantics` QA gate's NOT_RUN/PARTIAL
  branches — Phase 13.5's "refactor QA so analytical path can pass without
  mandatory simulation" ask was already built; this pass proved it rather than
  re-implementing it.
- The existing 20-seed shadow-execution benchmark data for Phase 12 — no new
  synthetic benchmark was invented.
- Existing Universe Screening, Decision Optimizer and Backtesting modules
  (Phases 3/4/8/9) — confirmed present and named, not rebuilt.

## 4. What remains legacy

- `src/models/projection_components.py` / `historical_projection.py` remain in
  place as the legacy/migration-oracle path; they were not removed or
  deprecated this pass (that was never in scope here).
- The canonical MC500K benchmark evidence itself was read, not regenerated or
  altered.
- No Phase 14 feature flags beyond the pre-existing
  `V12R_ADAPTIVE_MONTE_CARLO` were introduced. Reasoned decision, stated
  plainly rather than silently skipped: the mandate's Phase 14 flag list
  (`V12R_FOOTBALL_INTELLIGENCE`, `V12R_ANALYTICAL_DECISION_PATH`,
  `V12R_MINILEAGUE_INTELLIGENCE`, `V12R_SHADOW_MODE`,
  `V12R_PRODUCTION_MODE`) gates functionality that, per Phases 2–9's own
  audits, mostly *already exists* in the repo rather than being newly built
  this pass. Wiring in empty flags with no real gated behavior behind them —
  just to match a name on a list — is exactly the kind of cosmetic,
  non-functional change BARATAYUDA's own anti-fabrication discipline would
  reject. `V12R_ADAPTIVE_MONTE_CARLO` is the one flag in that list with real,
  tested gated behavior, and it predates this pass.

## 5. Measured runtime, before and after

From `docs/baratayuda/v12r-phase12-performance-engineering.md`, itself built
from the real 20-seed shadow-execution record (not a new benchmark):

| Mode | Mean wall time | vs MC-LEGACY | Convergence |
|---|---|---|---|
| MC-LEGACY | 2.074 s | baseline | — |
| MC-DEEP | 0.282 s | −86.4% | 20/20 PASS |
| MC-STANDARD | 0.075 s | −96.4% | 14/20 PASS |
| MC-LITE | 0.041 s | −98.0% | 4/20 PASS |

## 6. Measured compute reduction

Wall-clock time is the only dimension actually measured (above). CPU time,
memory, and cache-hit-rate were explicitly flagged as NOT captured back in
the Phase 0 gap analysis (GitHub-hosted runners don't expose them without
added instrumentation this pass did not build) — repeated here so it isn't
silently forgotten.

## 7. Decision-quality comparison

**Partially measured as of Part E (10 Dec 2026, 15:05 WIB).** The Monte Carlo
mode comparison above remains an unmeasured gap: the only quality-adjacent
signal available there is the convergence PASS rate (MC-DEEP 20/20 vs
MC-STANDARD 14/20 vs MC-LITE 4/20), a *numerical-convergence* proxy, not a
measurement of downstream decision accuracy. That specific comparison was
not attempted this pass. Separately, however, Part E did measure real
decision-quality evidence for this session's own BARATAYUDA V12-R additions:
a leakage-free, expanding-window walk-forward backtest (10 folds, GW5-14,
200 real team-fixture observations) of Part C's actual predictive claim
(recent-3-match goals-for/against vs a naive season baseline) found the new
signal, as currently specified, does **not** improve on the naive baseline
(MAE 1.0217 vs 0.9926) -- honestly reported as a negative result, consistent
with this signal shipping disabled by default / `NOT_CALIBRATED`. See the
audit doc's "Part E" section and
`docs/baratayuda/v12r-part-e-functional-acceptance-20261210.json` for the
full measurement, including a separate, real +6.63% runtime-overhead
measurement (legacy 52.52s vs enhanced 55.00s on the full 679-player
universe) and confirmation that the mechanism genuinely activates at real
full-universe scale (0/679 vs 156/679 players with fired interactions).

## 8. V6 data readiness

**Updated 10 Dec 2026, 13:58 WIB, after an owner correction.** An earlier pass
this session wrongly reported that no real V6 data snapshot exists anywhere in
this sandbox; that was a code-branch-only search and was wrong. The owner
correctly pointed to a separate branch, `runtime-data-v6`, which was fetched
and checked out read-only (via a `git worktree`, never merged into this code
branch, nothing committed back to it), pinned at commit
`53940159ac8913d5806c3bc9a6b3ef239e9966fc`. Manifest: `overall: AMBER`,
`source_count: 13`, no `critical_failures`/`control_failures`; the canonical
identity spine (`official_fpl`) resolves all 679 players at coverage ratio
1.0. Running the same canonical public-universe functions `run_deep()` uses
directly against this real data confirmed: 679/679 real players, 20/20 real
clubs, 9,242 real historical match rows, 679 real projection rows; real
six-GW/20-club tactical-coverage scoping is structurally correct (20/20 clubs,
correct rolling window `[9..14]`) but evidentially empty
(`verified_team_fixture_observations: 0`), root-caused to the `fotmob` source
being genuinely `AMBER`/`STALE_CACHE` in this snapshot slot — a correct,
fail-closed rejection of stale evidence, not a code defect. GW15 is confirmed
the *next*, not-yet-played gameweek (14 finished) in this snapshot, so a
"GW15 shadow evaluation" is necessarily a forward projection, not a backtest
against finalized results. Two of three RED providers (Understat, FotMob) were
separately confirmed as durable rejections, not transient, in an earlier pass
— a known, bounded gap, not full coverage. The private owner-team baseline
(team 3462711) remains **BLOCKED**: real data confirms this branch publishes
no `data/v6/personal/` directory at all (consistent with the prefetch's own
`private_auth_reconciliation: PENDING_PROTECTED_PUBLISHER` status), so OUR15
resolution genuinely cannot succeed from this public branch alone — see the
new blocker item below for the resulting architecture finding.

## 9. Production acceptance gates

Full detail in `docs/baratayuda/v12r-phase19-production-acceptance-gates.md`.
Summary: CODE and the MC-OFF analytical MODEL path are solidly verified;
PERFORMANCE is measured and reported honestly, including its weaker modes;
DATA's private baseline and all of COMPETITIVE INTELLIGENCE are BLOCKED on
credentials; TRIGGER and NATURAL PRODUCTION cannot be satisfied from any
sandbox by construction. **Declared status: READY_WITH_LIMITATIONS at best,
NOT_READY for a full-system declaration. `FULL_GREEN_PROD` is explicitly not
claimed.**

## 10. Remaining concrete blockers

1. **Private FPL credentials** (team 3462711, mini-league 9477) — needed for
   Phase 7, the DATA gate's private baseline, and all of COMPETITIVE
   INTELLIGENCE. Owner action: either provide credentials to a session that
   can reach them, or run/verify this slice in an environment that already
   has them.
2. **TRIGGER / NATURAL PRODUCTION verification** — requires the owner's own
   observation of the live deployment over real elapsed time (at least three
   genuine due occurrences). No sandbox can substitute for this.
3. **6.1 last-three-appearances vs last-three-fixtures separation — traced
   end-to-end, not absent (corrected finding, twice).** First correction: the
   mechanism (`build_player_selection_evidence()`'s last-three-rows logic)
   already exists and is proven correct against the V6 official-history
   shadow bridge — the original "confirmed absent" was a literal keyword
   search that didn't survive a semantic read. Second correction, tracing one
   step further: the live production path (`v12_integrated_report_runner.py`
   → `historical_projection.build()` → `v12_analytics_foundation.py` →
   `source_native.py`'s `merged_gw`-sourced rows) feeds the same function the
   same `V6_NORMALIZED_PLAYER_MATCH_ROWS` contract, with no appearance-only
   filter visible in the row construction. Residual uncertainty: this rests
   partly on recognizing `vaastav_fpl`/`merged_gw` as a known public
   dataset's full-universe-per-gameweek export format, not a byte-level
   inspection of an actual CSV in this sandbox — a reasonable-confidence
   inference, not a certainty.
4. **6.6 coach pattern layer — corrected, then unfrozen, this session.**
   `v12_gw1_gw6_history_context.py::_manager_role_longitudinal()` and
   `_all_clubs_tactical_coverage()` are a real, substantial, all-20-club
   longitudinal pattern layer (manager-change events, formation-change
   events, per-player role-slot persistence) that runs on every live report.
   It was frozen to a one-time GW1-6 window (both the builder's hardcoded
   `gw_ids = list(range(1, 7))` and the acquisition config's static
   `historical_gws: [1,2,3,4,5,6]`), never extended as the season advanced.
   Per owner direction, this has now been generalized to a rolling window:
   `build_retrospective_context()` takes an optional `historical_gws`
   (derived from the already-dynamic season-to-date list the live report
   already computes) and `rolling_window_size` (default 6, preserving the
   existing 6-GW scope); the acquisition layer's `finalized_match_ids()`
   now derives its allowed-GW set from the provider feed's own
   most-recently-finished rounds when no static list is configured; the
   live production config was switched accordingly. Backward compatible —
   omitting the new parameter preserves the exact legacy GW1-6 behavior.
   Two new tests added, governance `BASELINE_TOTAL` updated 1791→1793 and
   reverified, full existing suite for touched modules re-run green (one
   unrelated pre-existing failure confirmed via `git stash`). Deliberately
   left out of scope: the Chelsea-specific `focus_team` narrative spotlight
   section (cosmetic, separate from the pattern layer itself, which was
   never actually restricted to one club). A separate frozen
   `historical_range == "GW1-GW6"` literal check found in passing in the
   *official full-season coverage gate* (a different subsystem) was flagged
   here for the owner's awareness at the time, and has since been fixed —
   see item 9 below.
   Press-conference ingestion remains genuinely, fully absent and BLOCKED
   per owner direction — no acquisition source exists, and none was
   fabricated.
5. **6.5 Opponent Intelligence — confirmed NOT wired into live scoring.**
   Updated after this document was first written: `tactical_context_service.py`
   has no caller anywhere in the live report-generation import graph (it only
   runs standalone), and `understat_tactical_context.py`'s own summary output
   explicitly states `direct_xpts_mutation: False` / `direct_xmins_mutation:
   False`. Combined with Understat's now-durable HTTP 405 rejection (see
   README's IMP-02 entry), this subsection's named data path is both unwired
   and currently unreachable. First subsection in this whole audit confirmed
   negative rather than positive or partial.
6. **6.8 All-Competition Intelligence — re-verified: live in the report, not
   in scoring.** Cross-competition (PL/UCL/UEL/Conference League/FA
   Cup/League Cup) schedule data genuinely reaches the live report via
   `collect_verified_non_pl_schedule()` → `calendar_context["player_workload"]`,
   but `_enrich_all15_rows()` attaches it as a display field onto rows whose
   `xmins`/`xPts` were already computed from `projections` — it decorates
   the report, it does not feed the scoring.
7. **6.9 Fatigue/Rotation Intelligence — re-verified: root cause of the
   self-reported PARTIAL is now specific.** Three paths traced: (a) a
   `rotation_risk` scalar that IS wired into the minutes-scaling math in
   `xmins_v2.py`/`v12_player_minutes.py`, but no caller anywhere sets it, so
   it is always 0.0 in production — mathematically present, operationally
   dead; (b) the structured rotation-news path
   (`v12_rotation_risk.py::validate_rotation_events()`/`build_minutes_scenarios()`)
   is explicitly evidentiary by its own code comment and writes only to
   diagnostic fields, never to the minutes actually used; (c) the one place
   this code runs live is a block hardcoded to element 411 (Haaland)
   producing a narrative display overlay, not a general per-player input.
   `competitive_load.py`'s output is independently self-labeled
   `"competitive_load_rewrites_xpts": False`.
8. **Decision-quality regression testing (MC-ON vs MC-OFF)** — not yet
   attempted.
9. **Part A (owner mandate, this session): remaining frozen historical
   dependencies removed — resolved.** The official full-season coverage
   gate's frozen `historical_range == "GW1-GW6"` literal, flagged above
   under item 4 as out of scope, was picked back up and fixed in both
   places it occurred: the live pipeline
   (`v12_integrated_report_runner.py::historical_coverage_status`, now
   reusing the already-dynamic `history.get("status")` computed one scope
   up) and the non-live `report_materializer.py::_analytics_acceptance()`
   (which had a deeper, independent bug — reading from a field,
   `historical_coverage`, that is never populated anywhere in the
   codebase — fixed by reusing `full_history`'s already-correct
   `historical_range_matches_target`). A third, previously unaudited
   frozen dependency was found and fixed in the same sweep:
   `v12_espn_native_tactics.py::verify_espn_native_lineup_coverage()`'s
   fixture-round filter (hardcoded `range(1, 7)`), which silently excluded
   every post-GW6 fixture from its tactical-coverage denominator; given an
   optional `historical_gws` parameter, backward-compatible by default.
   All 20 Premier League clubs explicitly re-verified against a genuinely
   rolled-forward GW1-GW15 window (not just the legacy GW1-GW6 case
   already covered), confirming no club is silently dropped at any window
   size. Governance `BASELINE_TOTAL` re-verified 1795/1795 against an
   actual `collect()` run. See the audit doc's "Part A" section for full
   detail, including the two references confirmed legitimate and left
   untouched (a contract/version-name string and the dynamic-window
   fallback label, neither of which is a frozen GW check).
10. **Part B (owner mandate, this session): universe-wide workload/
    rotation intelligence — implemented, shadow-only, partially blocked
    on data.** Built as a thin integration layer
    (`v12_universe_workload_rotation_intelligence.py`) over three already-
    live, already-universe-wide modules (`competitive_load.py`,
    `v12_rotation_risk.py`, `v12_player_minutes.py::build_player_selection_evidence()`)
    rather than a new competing engine, explicitly naming
    `v12_stageb_evidence.py` as the sole congestion-factor owner to
    prevent double counting. The five owner-required dimensions (physical
    workload, tactical rotation, fitness/injury risk, starting security,
    importance/replacement) are each separated by their own time horizon;
    missing evidence returns explicit `UNKNOWN`, never a fabricated
    value. The Haaland-only (`player_id=411`) rotation-risk hardcoding is
    now generalized across the full canonical universe for the fitness/
    injury-risk dimension specifically; the separate captaincy/OUR15-
    rivals narrative overlay (`build_competitive_window`) was deliberately
    left as-is, since it is inherently rivals-scoped and does not
    generalize without becoming a different function. Disabled by default
    behind `config/intelligence/v12r_workload_rotation_intelligence.json`
    (`enabled: false`, `calibration_status: "NOT_CALIBRATED"`), proven an
    exact no-op when disabled and proven to genuinely populate full
    15-player coverage end-to-end through the live `run_deep()` path when
    enabled (new test,
    `test_integrated_deep_runner_attaches_universe_workload_rotation_intelligence_when_enabled`).
    Governance `BASELINE_TOTAL` re-verified 1795 -> 1796 against an actual
    `collect()` run (the one new required-file test node). **Honestly
    BLOCKED, not fabricated**: no real V6 data snapshot exists anywhere in
    this sandbox (`data/v6/normalized/` does not exist in the repo
    checkout; only policy config under `config/v6/` does), so the owner's
    requested real-data GW15 shadow evaluation, the real (non-synthetic)
    six-GW/20-club tactical-coverage validation, and the leakage-free
    historical backtest for prediction-quality improvement were **not**
    performed this session and remain open Part E items — see the audit
    doc's "Part B" section for the full, itemized list of what is BLOCKED
    versus NOT_VERIFIED versus done.
11. **Part B strengthened against real V6 data (owner correction accepted,
    10 Dec 2026, 13:58 WIB) — superseding item 10's "no real V6 data" claim.**
    See Section 8 above for the real-data findings (679/679 players, 20/20
    clubs, real six-GW/20-club coverage scoping with an honest zero-verified-
    observation count root-caused to fotmob's real stale-cache health,
    `competitive_load.py` confirmed structurally disjoint from V6, no
    remaining real-player scoring hardcoding). Per an explicit owner audit
    instruction, `tests/test_competitive_load.py` (8 nodes) and
    `tests/test_universe_workload_rotation_intelligence.py` (9 nodes) are now
    admitted into `REQUIRED_FILES`; `BASELINE_TOTAL` re-verified 1796 -> 1813
    against an actual `collect()`/`manifest()` run (no missing, duplicate or
    empty shard). **New, confirmed, not-yet-patched architecture finding:**
    `run_deep()`'s `OUR15_IDENTITY` stage hard-fails the *entire* report,
    including every public-universe stage (team strength, foundation,
    projections, Part B intelligence) that has no actual code dependency on
    the owner's personal squad, whenever OUR15 cannot be resolved to exactly
    15 rows. Real data confirms this is not a hypothetical: this branch
    publishes no `data/v6/personal/` directory at all, so OUR15 resolution
    genuinely fails here, meaning the live pipeline currently violates the
    explicit requirement that missing private credentials must not block
    public-universe evaluation. Fixing this safely means auditing roughly 20
    downstream references to `owned`/`private_current_team` inside a single
    >10,000-line function — judged too large and risky to attempt in this
    pass without dedicated review. Instead, a standalone, read-only,
    additive harness (`scripts/v12r_real_v6_gw15_shadow_evaluation.py`) calls
    the same canonical building blocks directly, proving the public-universe
    path works end-to-end on real data without that fix, with results
    captured in `docs/baratayuda/v12r-part-b-real-data-evaluation-20261210.json`
    (aggregate counts only; no private/personal data). **Recommended next
    step, not yet done:** make the OUR15 stage non-fatal inside `run_deep()`
    itself, with each downstream `owned`-dependent section degrading
    explicitly instead of aborting the whole report.
12. **Part C: opponent intelligence (owner mandate, this session) --
    activates a previously dormant 6.7 mechanism, does not build a
    parallel engine.** Confirmed by direct execution (not inspection
    alone) that `build_dynamic_matchup_vector()`'s position/role x
    opponent-vulnerability residual layer (`football_mechanism_interactions`)
    has always returned an empty list in production: `historical_projection.py`
    never populated the exact `opponent_*` context keys that function's
    `_context_strength()` helper reads. `src/engines/v12_opponent_intelligence.py`
    reuses `team_strength.py`'s own existing last-N-finished-matches
    aggregator (via a new pure export, `recent_team_form()`, verified
    byte-identical to the function it wraps) to derive two bounded, real
    signals from official fixture results -- `opponent_pressure` and
    `opponent_shot_volume` (explicitly a goal-rate proxy, not a shot
    count) -- plus `opponent_transition_weakness`. The seven remaining
    zone/personnel-specific keys are explicitly `None` with a stated
    reason (need a GREEN zone-level source such as fotmob's shotmap;
    this session's own real V6 snapshot confirmed fotmob is
    AMBER/STALE_CACHE) -- not fabricated. Wired additively into
    `historical_projection.py::build()` via a new optional
    `official_fixtures` parameter (default `None`); confirmed by direct
    regression test to be fully backward compatible (byte-identical
    output when omitted or when the new, disabled-by-default feature
    flag is off) and, once enabled, to genuinely activate the mechanism
    end-to-end through the real function, not a reimplementation. Never
    duplicates `team_strength.py`'s base attack/defence strength, and
    deliberately does not resurrect the separate, non-live
    `tactical_context_service.py`/`tactical_matchup.py`/`prediction_service.py`
    chain. 13 new tests (9 + 4, two new files), both admitted to
    `REQUIRED_FILES` from creation; `BASELINE_TOTAL` 1813 -> 1826,
    reverified. Full targeted suite (232 tests) green; one unrelated
    pre-existing failure confirmed via `git stash`. Still open: the
    seven zone-level signals (blocked on a GREEN zone-level source) and
    a quantitative before/after scoring-impact measurement (a Part E
    task).
13. **Part D: set-piece intelligence (owner mandate, this session) --
    confirms `build_role_duty_evidence()` is already live and already
    implements the mandate's FACT/DERIVED/INFERRED separation; adds one
    small, additive, non-numeric fact rather than rebuilding it.**
    Tracing the call chain confirmed `build_role_duty_evidence()` runs
    inside the live `run_deep()` path every time (`v12_stagec_universe_scanner.py`'s
    scanner ships `feature_default_enabled: true`), but strictly on a
    `deepcopy()` of the projections with its own governance flags
    (`internal_material_score_is_candidate_generation_only`,
    `final_v12_ranking_unchanged`) asserting it never mutates canonical
    scoring -- a confirmation finding, not new work. Separately
    confirmed `_set_piece_process()`'s fully probabilistic chain remains
    permanently `PARTIAL_OR_UNAVAILABLE_FACTUAL_COMPONENTS` in
    production: none of its five required granular inputs are populated
    anywhere in the codebase (a second "dormant, not absent" finding,
    distinct from the function's separate, already-live, backward-looking
    `lambda_set_piece90` component). Rather than convert the official
    bootstrap's verified ordinal duty order into a fabricated
    probability -- which would itself violate "do not assign numerical
    advantages from unverified taker information" -- this session added
    a categorical-only `current_verified_taker_duty` fact
    (`FIRST_CHOICE`/`SECOND_CHOICE`/`RESERVE_OPTION`/`NOT_LISTED`,
    explicitly flagged `is_probability: False`,
    `numerically_applied_to_lambda: False`), surfaced additively from
    `_set_piece_process()` and wired through the real, live
    `enhance_fixture_projection()` call site using the official player
    row that function already receives on every call. A direct
    regression test confirms the new fact never changes the existing
    probabilistic chain's output (byte-identical
    `posterior_set_piece_goal_rate90`/`P_goal_chain` with and without
    it). 5 new tests added to the existing `REQUIRED_FILES` member
    `tests/test_player_events_posterior_predictive.py`; `BASELINE_TOTAL`
    1826 -> 1831, reverified. 241 targeted tests green. Still open: the
    five granular inputs the probabilistic chain needs remain
    unpopulated codebase-wide (a data-availability gap, not closed here
    to avoid the same unverified-information risk the mandate warns
    against).
14. **Part E: functional acceptance (owner mandate, this session) --
    confirms the projection engine is forward-only by design, scopes
    around that honestly instead of hacking it, and reports a real,
    not-favorable calibration result rather than a fabricated win.**
    Direct execution confirmed `historical_projection.build()` called
    with an already-finished historical `planning_gw` returns
    `NO_FIXTURE` for every one of 679 real players -- the engine
    projects forward from the real next gameweek only; it is not a
    general historical re-projection engine. Spoofing `finished=False`
    on real played fixtures to force a full historical xPts walk-forward
    backtest was judged too risky to attempt safely this pass (a flawed
    spoof could produce a confidently-reported but misleading number) --
    flagged as a genuine open item, same category as the OUR15 finding.
    Instead measured two real things: (1) legacy vs enhanced V12-R on
    the real, forward GW15 universe -- +6.63% runtime overhead (52.52s
    vs 55.00s, full 679-player universe), and genuine mechanism
    activation confirmed at real full-universe scale (0/679 vs 156/679
    players with fired `football_mechanism_interactions`); and (2) a
    leakage-free, expanding-window walk-forward backtest (10 folds,
    GW5-14, 200 real team-fixture observations, `future_leakage: False`)
    of Part C's actual predictive claim -- recent-3-match goals-for/
    against vs naive season baseline. Result: naive MAE 0.9926 vs
    recency MAE 1.0217 -- the new signal, as currently specified, does
    **not** beat the naive baseline. Reported honestly as a negative
    calibration result, not reframed or suppressed, consistent with the
    signal already shipping disabled by default /
    `calibration_status: NOT_CALIBRATED`; this is the first real
    calibration evidence for it, and says it needs refinement (e.g. a
    shrinkage/Bayesian blend toward season baseline, or a larger window)
    before any case exists to enable it. Part B was not backtested
    (dimensions overwhelmingly `UNKNOWN` on real data, no predictive
    claim yet to validate); Part D needs no backtest by design (its new
    fact is explicitly non-probabilistic). No new tests or
    governance-tracked files added (standalone evaluation instrument,
    same category as the Part B/C harness scripts); `BASELINE_TOTAL`
    unchanged at 1831.

## 13. Deployment and rollback references

Nothing deployed or activated this pass. The two code changes are:

- The three new `v12_player_events.py` functions: inert until something calls
  them — nothing in the canonical mean or any live report currently does.
  Rollback, if ever needed, is deleting the functions and their tests; no
  config or flag flip is required because nothing consumes them yet.
- The `v12_governance_shards.py` baseline bump and the README documentation-
  sync entries: process/governance-only, reversible by reverting the two
  respective commits (`bc93ae5`, `08c2504`/`2ac8b2a`) — doing so would simply
  restore the prior (now-incorrect) baseline and a stale changelog, so there
  is no operational reason to roll either back.

Part B introduces one new feature flag,
`config/intelligence/v12r_workload_rotation_intelligence.json`
(`V12R_WORKLOAD_ROTATION_INTELLIGENCE`), shipped disabled
(`enabled: false`) and gated a second time by `calibration_status:
"NOT_CALIBRATED"`. Nothing in the live scoring path changes with this flag
either on or off — the new module is shadow-only
(`wired_into_canonical_mean: False`) and only attaches a read-only
evidence section (`S19.content.universe_workload_rotation_intelligence`).
Rollback, if ever needed, is flipping `enabled` back to `false` (already
the shipped default) or deleting the new module, its config, and its call
site in `v12_integrated_report_runner.py`; no other file depends on it.

---

## Section 20 artifact coverage (for reference, not duplicated elsewhere)

| # | Required artifact | Status | Where |
|---|---|---|---|
| 1 | V12-R architecture specification | PARTIAL (pre-existing, not BARATAYUDA-specific) | `docs/v12/FPL_V12_DELIVERY_ARCHITECTURE_PLAN_REV6.md` |
| 2 | Repository gap analysis | DONE (Phase 0 only) | `docs/baratayuda/v12r-gap-analysis.md` |
| 3 | V6 factual data contract assessment | NOT DONE this pass | — |
| 4 | Module dependency map | PARTIAL (pre-existing + Phase 0 Monte Carlo coupling) | `docs/v12/FPL_V12_CACHE_DEPENDENCY_MATRIX.md`, `v12r-gap-analysis.md` |
| 5 | Football Intelligence implementation | AUDITED, 2 gaps confirmed, not newly built | `v12r-phase2-football-intelligence-audit.md` |
| 6 | Position-specific universe screening | EXISTENCE CONFIRMED, not newly built | `v12r-phase3-9-rapid-existence-survey.md` |
| 7 | Lightweight expected-points engine | EXTENDED (additive) | `v12_player_events.py`, this pass |
| 8 | Adaptive Monte Carlo interface | EXISTS (predates this pass) | `test_monte_carlo_engine.py`, `test_integrated_report_runner.py` |
| 9 | Mini-league Competitive Intelligence | BLOCKED | Phase 19 |
| 10 | Decision optimizer | EXISTENCE CONFIRMED | `v12r-phase3-9-rapid-existence-survey.md` |
| 11 | Decision journal | NOT DONE this pass | — |
| 12 | Backtesting report | EXISTENCE CONFIRMED, not executed | `v12r-phase3-9-rapid-existence-survey.md` |
| 13 | Performance benchmark | DONE (measured, not invented) | `v12r-phase12-performance-engineering.md` |
| 14 | Test coverage report | DONE (via governance shard manifest) | `v12_governance_shards.py` coverage output |
| 15 | Deployment evidence | N/A — nothing deployed this pass | Section 11 above |
| 16 | Production acceptance matrix | DONE | `v12r-phase19-production-acceptance-gates.md` |
| 17 | Rollback procedure | DONE (inline, Section 11) | this document |
| 18 | Updated native reporting contract | NOT DONE this pass | — |

**FOOTBALL FIRST. EVIDENCE DRIVEN. SIMULATION ASSISTED.**
