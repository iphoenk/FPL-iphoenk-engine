# BARATAYUDA V12-R — Phase 2 Football Intelligence: existence audit

Status: PARTIAL. This maps BARATAYUDA Phase 2 subsections (6.1-6.9) to
actual files found in the repository by name/signature, confirming
presence or absence. It is NOT a correctness or completeness review of
each module's logic (that would require reading every function body and
is out of scope for this pass) — it answers "does something for this
already exist" per BARATAYUDA's own mandate ("Audit existing
functionality before creating new modules"), not "is it good."

A later pass in this same work stream re-read BARATAYUDA's literal
Phase 2 text (not a summary of it) and ran two sharp, specific checks
against it directly: the 6.1 "last three appearances vs last three team
fixtures" separation, and the 6.6 "recent official press-conference
information" input. 6.6's press-conference ingestion is confirmed absent.
6.1 was *also* initially recorded as confirmed absent by a literal
keyword search, but a still-later pass in this same work stream traced
the actual code semantically and found this was wrong — see the
correction section below the table.

**A third correction, same pattern, found this session**: 6.6's "pattern
layer" was also recorded as confirmed absent in the original pass. Tracing
`v12_gw1_gw6_history_context.py` end-to-end this session found a real,
substantial, all-20-club longitudinal pattern layer that genuinely exists
and genuinely runs in every live report — but it is architecturally frozen
to a one-time GW1-6 window and was never extended as the season advanced.
See the dedicated correction section below. Press-conference ingestion
remains the one genuinely, fully absent piece of 6.6.

| BARATAYUDA 6.x | Subject | Status | Evidence |
|---|---|---|---|
| 6.1 | Player Intelligence | EXISTS; mechanism for the appearances-vs-fixtures separation found and traced end-to-end through the live production path (see corrections below, including one residual dataset-format confidence caveat) | `gameweek_lifecycle_intelligence.py`, `historical_prior_service.py`/`historical_prior_runtime.py`, `personal_gameweek_context.py`, `config/intelligence/xmins_v2.json`, `config/intelligence/historical_priors.json`, `v12_player_minutes.py::build_player_selection_evidence()`, `v12_v6_official_selection_bridge.py`, `official_gw_history.py`, `v12_analytics_foundation.py`, `source_native.py`. A literal keyword grep for `last_three_appearances`/`last_three_fixtures`/etc. still returns zero matches under those exact names, but a semantic trace (below) found the actual requirement implemented under different names and proved it correct against both the V6 official-history shadow bridge and the live production report path — the literal-absence framing from the first pass did not survive that trace |
| 6.2 | Position and Role Intelligence | RE-VERIFIED: role profile confirmed to feed the live scoring pipeline, one open nuance flagged | `v12_tactical_role.py` (2256 lines — not fully read this pass), wired via `historical_projection.py` into `build_dynamic_matchup_vector()`'s `role=` parameter; see note below |
| 6.3 | Set-Piece Intelligence | EXISTS, re-verified: two distinct layers, one wired into scoring, one explicitly not (see correction below) | `official_role_evidence.py`'s `_set_piece_role()`/`_penalty_role()`; `v12_position_probability_components.py`'s `_set_piece_process()` and `_position_goal_process()`'s `lambda_set_piece90` |
| 6.4 | Team Intelligence | RE-VERIFIED: confirmed required, fail-closed input to live production | `src/models/team_strength.py::build_team_strength()`, called as a `required=True` stage in `v12_integrated_report_runner.py`; see note below |
| 6.5 | Opponent Intelligence | RE-VERIFIED: exists in code, confirmed NOT wired into live xPts scoring (its own code says so explicitly) | `tactical_context_service.py`, `understat_tactical_context.py`; see note below |
| 6.6 | Coach Intelligence | CORRECTED (second correction, this work stream): the pattern layer is NOT absent — it exists, is substantial, and runs in every live report, but it is architecturally frozen to a one-time GW1-6 window and never extended as the season progressed. Press-conference ingestion remains genuinely absent. See correction below | `v12_gw1_gw6_history_context.py::_manager_role_longitudinal()` and `_all_clubs_tactical_coverage()`; `config/v6/source_registry.json`'s `match_details_history.historical_gws: [1,2,3,4,5,6]`; see note below |
| 6.7 | Tactical Matchup Intelligence | RE-VERIFIED: confirmed wired into live scoring, two-layer model | `v12_position_probability_components.py::build_dynamic_matchup_vector()`, called from the live production path in `historical_projection.py`; see correction below |
| 6.8 | All-Competition Intelligence | RE-VERIFIED: cross-competition schedule data reaches the live report, but only as post-hoc display enrichment, not as a scoring input | `src/sources/report_time_competition_schedule.py::collect_verified_non_pl_schedule()`, `src/runtime_v6/domains/acquisition/espn_recent.py` (PL + UCL + UEL + Conference League + FA Cup + League Cup), wired through `v12_s05_binding.py::build_report_time_s05_inputs()` into `calendar_context`; see note below |
| 6.9 | Fatigue and Rotation Intelligence | RE-VERIFIED: sharpened from "PARTIAL" to a specific root cause — the wired mechanism exists but its live input is never populated, and the one path that IS populated explicitly declines to mutate the score | `src/engines/v12_rotation_risk.py`, `src/engines/competitive_load.py`, `src/models/xmins_v2.py`, `src/engines/v12_player_minutes.py::estimate_player_minutes()`; see note below |

## What "NOT RE-VERIFIED" means here

For 6.1, 6.2, 6.3, 6.4, 6.5, 6.7, 6.9: a file/config matching the right
name and domain exists. This pass did not open and verify that each one
actually implements the specific sub-requirements BARATAYUDA lists (e.g.,
whether 6.1's "last three player appearances" window is kept separate
from "last three team fixtures" as BARATAYUDA 6.1 requires) — doing that
properly for all seven areas is its own multi-hour read, one area at a
time, and is the honest next step before claiming any of them
`DONE PROD` against the BARATAYUDA mandate specifically (as opposed to
however `MASTER_TASK_LIST_V3.md` already scores them for V3/V12 purposes).

## Correction to the 6.1 finding (later pass, same work stream)

The "zero matches" conclusion above was a **literal keyword search**, not a
semantic read of the code — and it materially understated what exists.
`src/engines/v12_player_minutes.py::build_player_selection_evidence()` takes
`rows = sorted(deduped.values(), ...)` and computes
`recent = rows[-min(3, len(rows)):]` — i.e. **the last three rows**, from
which it derives `recent_start_rate`. Whether this genuinely separates "last
three appearances" from "last three team fixtures" the way BARATAYUDA 6.1
requires depends entirely on what populates those rows:

- **Confirmed, by tracing one real caller to source:**
  `src/engines/v12_v6_official_selection_bridge.py::evaluate_v6_official_history_shadow()`
  feeds this function rows built from Official FPL per-player-per-GW history
  records whose `status` is explicitly `"FINAL"` or `"DNP"` — and
  `src/runtime_v6/domains/report_plane/official_gw_history.py`'s own
  `retrospective_gw_partition()` only certifies a gameweek as `complete` when
  `len(players) == expected` (the **full** player universe, not just those who
  appeared) and every one of those players has a `status` in
  `{FINAL, DNP, BLANK}`. That means a player who was fully out of the squad
  for a team fixture — not just an unused substitute — still gets a `DNP` row
  for that gameweek, not a missing row. Fed through this path,
  `recent_start_rate` over the last three **rows** already is the last three
  **team fixtures**, DNP-for-absence included, which is exactly the
  separation BARATAYUDA 6.1 asks for — confirmed by reading the actual
  gate logic, not inferred.
- **Not confirmed:** whether the live production DEEP/PRICE report path (as
  opposed to this retrospective V6 shadow bridge, and a similar
  backtesting/calibration caller in `v12_stage1_analytics.py`) feeds
  `build_player_selection_evidence` with this same DNP-inclusive row source
  end-to-end, or with an appearance-only row source somewhere further
  upstream. Tracing that fully requires following `minutes_projection`'s
  actual construction into the live report runner, which this pass did not
  complete within a reasonable effort budget — it is a genuinely open
  question, not a confirmed gap and not a confirmed fix.

**Revised status for 6.1: the mechanism to do this correctly exists and is
proven correct against at least one real, non-trivial caller (the V6
official-history shadow bridge). Whether the live production path actually
uses it this way is unverified, not absent.** This replaces the earlier
"confirmed absent" framing for 6.1, which was true only at the level of
literal phrase-matching and did not hold up under a semantic trace.

### Further trace: the live production path, specifically

Followed the call chain one step further, from the real report-generation
entrypoint down to raw source data:

`v12_integrated_report_runner.py` calls
`historical_projection.build(player_match_rows=foundation["player_match_rows"])`
→ `foundation` comes from `v12_analytics_foundation.py::load_v6_analytics_foundation()`,
whose `player_match_rows` is read straight from
`data/v6/normalized/sources/{source_id}.json`'s `record_groups.player_matches`
→ which, per `src/runtime_v6/domains/acquisition/source_native.py`, is built
by iterating **every row** of the `merged_gw` dataset (one of two named
candidate sources: `official_fpl` and `vaastav_fpl`, the latter literally
named for the well-known public `vaastav/Fantasy-Premier-League` community
dataset whose per-gameweek `merged_gw` export is a full-universe cross join —
one row per player per gameweek regardless of involvement, minutes=0 for
anyone not involved) with no minutes- or involvement-based filter visible in
the row-construction loop itself.

This is the same `V6_NORMALIZED_PLAYER_MATCH_ROWS` contract
`build_player_selection_evidence()` is labeled for, confirming the live
production path and the already-verified V6 official-history bridge draw on
the same shape of data, not two different (one DNP-inclusive, one
appearance-only) sources.

**Confidence caveat, stated plainly:** this conclusion rests on (a) directly
reading the row-construction code with no appearance-only filter observed,
(b) the test suite's own naming confirming the `vaastav_fpl`/`merged_gw`
dataset identity, and (c) general background knowledge of that specific
public dataset's known full-universe-per-gameweek format — not a literal
byte-level inspection of a real `merged_gw` CSV file in this sandbox (none is
present in the repo to inspect directly). **Updated 6.1 status: the
mechanism is now traced end-to-end through the live production path and
found consistent with BARATAYUDA's required separation, with the residual
uncertainty being a reasonable-confidence inference about an external
dataset's format rather than an unresolved code-path question.**

## 6.3 Set-Piece Intelligence, re-verified (two distinct layers)

A deeper read found two genuinely separate mechanisms under this one
subsection, with different, specific statuses — not a single "exists/doesn't"
answer:

1. **Historical goal-type share, wired into scoring.**
   `_position_goal_process()` computes
   `lambda_set_piece90 = goal_rate90 * shares["set_piece"]` — the player's
   own historical goals-per-90 rate, decomposed by what share of their past
   goals came from set pieces. This number genuinely feeds the player's
   expected-goals lambda, so a player with a strong set-piece scoring history
   does get more expected goals from this path. It is backward-looking: it
   reflects the player's own past goal-type mix, not a current, real-time
   taker assignment.
2. **Current official taker-order evidence, explicitly NOT wired into
   scoring.** `official_role_evidence.py`'s `_set_piece_role()` /
   `_penalty_role()` attach the official bootstrap's current
   `penalties_order` / `corners_and_indirect_freekicks_order` /
   `direct_freekicks_order` ranks and text to each player's projection — but
   every returned dict explicitly carries `"advisory_only": True,
   "share_or_probability_inferred": False`. By the code's own labeling, this
   is presentation/advisory data, not a scoring input.

A third, separate `_set_piece_process()` function computes a full
`P(set piece) x P(taker) x P(target involved) x P(shot) x P(goal)` chain
(`v12_position_probability_components.py:1106`) and is attached to
`position_engine["set_piece_process"]` alongside `goal_process` — but its own
components (`set_piece_taker_share`, `set_piece_target_share`, etc.) come
from an `advanced` input this pass did not trace to a concrete data source,
and its own `status` field (`AVAILABLE_COMPLETE_COMPONENT_CHAIN` vs
`PARTIAL_OR_UNAVAILABLE_FACTUAL_COMPONENTS`) suggests it is frequently
incomplete and reported as such (no imputed zero) rather than always
populated. This looks like an honestly-gated explainability decomposition,
not confirmed as a second scoring input distinct from `lambda_set_piece90`.

**Net finding: set-piece scoring influence exists and is real, but is driven
by each player's own historical goal-type mix, not by whether they are
currently the designated taker per the official record. A genuine taker
change (new penalty taker after a transfer or injury, say) would not move
this player's expected goals until enough new set-piece goals accumulate in
their own history — the official current-taker evidence exists in the repo
but is explicitly not used that way.** This is a more precise, more useful
finding than "exists, not re-verified," and is a legitimate, specific gap if
the owner wants current-taker-reactive set-piece scoring.

## 6.7 Tactical Matchup Intelligence, re-verified (confirmed wired in)

Unlike 6.3, this one checks out cleanly as a working, live-scoring mechanism,
traced end-to-end:

- `historical_projection.py` (the live production dispatcher, same one
  confirmed for 6.1) calls
  `v12_position_probability_components.py::build_dynamic_matchup_vector()`
  with the player's position, tactical role, the specific fixture matchup,
  and home/away — a genuinely position- and role-aware model, not a single
  generic FDR-style number (its own docstring: "Position/role-specific FDR
  vector. Official FDR is sanity-only.").
- Its output has two layers, both actually consumed:
  1. A base attack/clean-sheet/pressure index per position (e.g. DEF's
     `defcon` multiplier scales with opponent attacking pressure, MID's
     `goal`/`creation` multipliers scale with the team's own expected goals)
     — this layer is noted in the code as already folded into the earlier
     "P1.3 fixture context" base multiplier.
  2. A `football_mechanism_interactions` list of role/opponent-specific
     residual adjustments, which `historical_projection.py` explicitly
     multiplies into `contextual["event_multipliers"]["goal"]` and
     `["assist"]` — and those exact keys are what
     `v12_player_events.py::project_player_fixture()` reads
     (`contextual_goal_multiplier`, `contextual_assist_multiplier`) to scale
     `goal_rate`/`assist_rate` in the final posterior predictive computation.

This is a complete, traced chain from matchup classification to the actual
number used in expected points — a stronger result than 6.1 or 6.3, where a
genuine piece of current information (fixture-level DNP, current taker
order) turned out to be unused or only partially used. Here, the specific
opponent matchup genuinely moves a player's expected goals and assists in
the live production path, position- and role-aware, not a flat team-level
adjustment.

## 6.2 Position and Role Intelligence, re-verified (one open nuance)

`v12_tactical_role.py` is a large, substantive module (2256 lines —
`score_tactical_role()`, `classify_tactical_evidence()`, anti-double-counting
and interaction guards) that this pass did not read in full. What was
confirmed by tracing its output, not its internals: `historical_projection.py`
reads `feature.get("tactical_role")`'s `profile` field and passes it directly
as the `role=` argument to the already-confirmed-wired
`build_dynamic_matchup_vector()` (6.7), which uses it via `_role_tokens()` to
match role/opponent-specific interactions that do move `goal_rate`/
`assist_rate`. So the role classification genuinely reaches live scoring
through the 6.7 pipeline.

**One open nuance, stated honestly rather than glossed over:** the fallback
default when no tactical-role evidence exists is
`{"profile": "UNASSESSED", "confidence": "NONE", "decision_influence":
"ADVISORY_ONLY"}` — and `decision_influence` is not read anywhere in the code
path traced here (only `profile` is). It is unclear from this pass alone
whether `decision_influence` ever takes a value other than
`"ADVISORY_ONLY"` even when a role genuinely is assessed, which would mean
the field is informational/confidence-labeling rather than a functional
gate — the role string itself appears to drive scoring regardless of what
`decision_influence` says. Confirming that would require reading
`score_tactical_role()`'s own body, which this pass did not do.

## 6.4 Team Intelligence, re-verified

`v12_integrated_report_runner.py`'s live report pipeline calls
`build_team_strength(bootstrap, fixtures)` — a Poisson-based, recent-form-
weighted team-strength model (`src/models/team_strength.py`) — as a
`"TEAM_STRENGTH"` stage marked `required=True`: if it fails, the pipeline
fails closed rather than silently falling back. Its output (`strength`) is
then passed directly into `build_player_projections` (the same
`historical_projection.build()` already confirmed for 6.1/6.2/6.7), which is
where the fixture-level `home_expected_goals`/`away_expected_goals`/clean-
sheet inputs that 6.7's matchup vector adjusts actually originate. This
confirms 6.4 is not just present but a mandatory, load-bearing foundation
layer underneath the already-verified matchup/role pipeline — not a
decorative or optional add-on. This pass did not read `build_team_strength`'s
own internals in depth (e.g. exactly how `recent_form_weight_max` is tuned or
validated); only that it is called, required, and that its output reaches the
scoring chain.

## 6.5 Opponent Intelligence, re-verified (confirmed NOT wired into scoring)

Unlike 6.1/6.2/6.4/6.7, this one does not check out as live-wired. Tracing it:

- `tactical_context_service.py` has no caller anywhere in `src/` outside
  itself (not from `historical_projection.py`, not from
  `v12_integrated_report_runner.py`, not from any other module) — it only
  has `if __name__ == "__main__": run()`, meaning it runs as a standalone
  script, not as part of the live report-generation import graph.
- Its output files (`tactical_team_profiles.json`, `recent_tactical_form.json`,
  `player_role_profiles.json`) are read back only by `weather_context.py` and
  by `understat_tactical_context.py` itself — neither of which feeds
  `historical_projection.py` or the scoring chain already traced for 6.1/6.2/
  6.4/6.7.
- `understat_tactical_context.py`'s own summary output is explicit, in its
  own field names: `"optional_enrichment": True, "direct_xpts_mutation":
  False, "direct_xmins_mutation": False`. The code itself states it does not
  mutate expected points or expected minutes.
- This lines up with the README's own 9 Dec 2026 IMP-02 entry: Understat's
  `players_api` now returns a durable HTTP 405 rejection, not a transient
  failure — the upstream source this subsection depends on is currently
  not reachable at all, independent of whether the code would use it.

**Net finding: 6.5 Opponent Intelligence exists as standalone tooling and is,
by its own code's explicit labeling, optional enrichment that does not mutate
expected points or expected minutes — not wired into live scoring, and its
one named upstream source is currently durably rejecting requests anyway.**
This is a real, specific, negative finding — the first subsection in this
audit confirmed NOT reaching production scoring, as opposed to 6.3's
partial-wiring or 6.1/6.2's confirmed-correct wiring.

## 6.8 All-Competition Intelligence, re-verified (display enrichment only, not a scoring input)

Tracing the actual call chain for cross-competition (PL + UCL + UEL +
Conference League + FA Cup + League Cup) data:

- `espn_recent.py` names the allowed competition slugs explicitly:
  `eng.1`, `uefa.champions`, `uefa.europa`, `uefa.europa.conf`, `eng.fa`,
  `eng.league_cup`.
- `report_time_competition_schedule.py::collect_verified_non_pl_schedule()`
  fetches bounded public club schedules across those competitions and IS
  called in production, via `v12_s05_binding.py::build_report_time_s05_inputs()`,
  from `v12_integrated_report_runner.py` (the "REPORT_TIME_S05_BINDING"
  stage).
- Its output (`verified_schedule_events`) feeds `build_calendar_workload_context()`,
  producing `calendar_context["player_workload"]`.
- Tracing where `player_workload` is actually consumed: `_enrich_all15_rows()`
  reads `xmins = xm.get(...)` from the *already-computed* `player` projection
  (`pmap = _projection_map(projections)`), built earlier in the pipeline, and
  separately reads `workload = workload_map.get(element)` purely to attach as
  an additional display field on the same output row. The workload value is
  never merged back into the inputs that produced `xmins`/`xPts` in the first
  place — it decorates the report row after scoring has already happened.

**Net finding: 6.8 All-Competition Intelligence is real, live, cross-competition
schedule data that does reach the production report — but as a workload/fatigue
*display* annotation on already-scored rows, not as an input that changes any
player's expected minutes or expected points.** This is a different shape of
gap from 6.5: the data pipeline is wired into the live report, just not into
the live *scoring*.

## 6.9 Fatigue and Rotation Intelligence, re-verified (root cause of the self-reported PARTIAL)

The repo already self-rates this PARTIAL (`v12_contextual_dynamics.py::data_capability_audit()`).
Tracing why, there turn out to be three separate paths, and none of them
currently mutates a score:

1. **A wired-but-dead scalar.** Both `xmins_v2.py` and
   `v12_player_minutes.py::_estimate_core()` read a `context.get("rotation_risk")`
   float (0.0-1.0) and use it to scale down start probability
   (`* (1.0 - rotation_risk * rotation_strength)`) — this part of the math is
   genuinely wired. But a repo-wide search for any caller that *sets* the
   `rotation_risk` key in context found none. It always defaults to `0.0`,
   so in the live chain this multiplier currently always evaluates to 1.0 —
   mathematically present, operationally inert.
2. **An explicitly evidentiary path.** `v12_player_minutes.py::estimate_player_minutes()`
   calls `v12_rotation_risk.py`'s `validate_rotation_events()` and
   `build_minutes_scenarios()` when `context["rotation_risk_events"]` is
   populated — but the function's own comment states plainly: "Rotation news
   is evidence and scenario metadata. It cannot silently mutate P(start)
   unless a separately governed calibration is supplied." The outputs land in
   `rotation_risk_evidence`, `minutes_scenarios`, and a diagnostic
   `mixture_only_variance` field — never back into the `expected_minutes`
   value actually used downstream.
3. **A hardcoded single-player narrative overlay.** The one place
   `v12_rotation_risk.py`'s functions genuinely execute in the live report
   (`v12_integrated_report_runner.py`) is a block hardcoded to element `411`
   (Haaland) building a `rotation_overlay` dict, attached to report sections
   as `"haaland_rotation"` / `"haaland_counterpart"` display keys. It is not
   a general per-player mechanism — it runs for exactly one named player and
   feeds narrative display, not the scoring pipeline.
4. **Corroborating self-label.** `competitive_load.py`'s output, surfaced via
   `v12_player_comparator.py`, is explicitly flagged
   `"competitive_load_rewrites_xpts": False` in the comparator's own output —
   the same explicit non-mutation pattern seen in 6.5 and 6.8.

**Net finding: 6.9 Fatigue/Rotation Intelligence's existing self-rating of
PARTIAL is confirmed, with the root cause now specific rather than general:
it is not that the data is simply incomplete — the scalar mechanism designed
to use it is live code with no live input, the generic evidence mechanism
explicitly declines to mutate minutes by its own design, and the only
mechanism that does run in production is scoped to one hardcoded player as
narrative, not as a scoring input.**

## Correction to the 6.6 finding (this session) — the pattern layer is not absent, it is frozen

The original pass recorded "no module that turns per-match raw evidence
into a dynamic per-club pattern layer" as confirmed absent for 6.6. Tracing
`v12_gw1_gw6_history_context.py` end-to-end this session found that claim
does not survive:

- `_manager_role_longitudinal()` is a real, working, all-20-club
  longitudinal tracker. For every club it computes `historical_manager_changes`
  (coach-transition events with before/after native manager IDs) and
  `historical_formation_changes` (formation-transition events, fixture to
  fixture) from verified per-match FotMob evidence. For every player in the
  official universe it computes `provider_slot_counts` (a proxy for role
  persistence) and `distinct_observed_formations`. Its own contract name is
  `V12_ALLCLUB_MANAGER_ROLE_LONGITUDINAL_V1` — this is exactly the shape of
  "pattern layer" BARATAYUDA 6.6 asks for (preferred/alternative formations
  over time, a proxy for player hierarchy via slot persistence), genuinely
  built, not fabricated evidence of absence.
- `_all_clubs_tactical_coverage()` complements it with full-league coverage
  accounting (which clubs/fixtures have verified tactical evidence vs. gaps).
- Both are called from `build_retrospective_context()`, which **is wired
  into every live production report** via `v12_integrated_report_runner.py`
  (the "Advisory GW1-GW6 observational bridge" block). This is not dead
  code — it executes on every single run.
- **But**: `build_retrospective_context()` hardcodes `gw_ids = list(range(1, 7))`
  — always GW1-6, regardless of what gameweek the report is actually being
  generated for. This is not an accident or a stale leftover comment: it is
  load-bearing throughout the codebase — the contract name itself is
  `V12_GW1_GW6_RETROSPECTIVE_CONTEXT_V1`, `v12_stage2_context_provenance.py`
  defines `REQUIRED_SCOPE = "GW1_GW6_POST_MATCH_RETROSPECTIVE_ONLY"`, and
  `report_materializer.py`/`v12_report_orchestration.py` both gate on
  `historical_range == "GW1-GW6"` explicitly.
- The underlying acquisition config confirms the same freeze independently:
  `config/v6/source_registry.json`'s `match_details_history.historical_gws`
  is still literally `[1, 2, 3, 4, 5, 6]` today (10 Dec 2026), with
  `priority_native_team_ids: [8455]` (FotMob's native ID for Chelsea,
  matching the code's hardcoded `focus_team_id: int = 6`). The acquisition
  layer (`fotmob_backfill.py`) is itself fully config-driven and able to
  handle any GW 1-38 — nothing in the acquisition code itself prevents
  extension — but the config value was never advanced past the original
  GW1-6/GW7-planning window it was built for.

**Net finding: 6.6's pattern layer exists, is well-built, and runs live on
every report — but it analyzes a single frozen 6-gameweek window from early
season, for one hardcoded club (Chelsea) and three hardcoded focus players,
and has not tracked anything since.** By now (deep into the season per the
repository's own December dates), this machinery produces the same stale
GW1-6 analysis on every report rather than a current, rolling pattern. This
is architecturally a very different gap from "does not exist" — it is "was
built once, for one moment in the season, and never generalized or kept
running." Press-conference ingestion remains the one piece of 6.6 that is
genuinely, fully absent: the only codebase reference to the phrase is
`v12_rotation_risk.py`'s disclaimer explicitly ruling the capability out,
not implementing it, and no acquisition source for it exists anywhere.

## 6.6 construction: the frozen window is now rolling (owner-approved, this session)

Per owner direction, the frozen GW1-6 window identified above was
generalized into a rolling window, rather than left as a documentation-only
finding. Scope was deliberately kept narrow: the window-size (6 GWs) and the
per-club pattern layer's coverage (already all 20 clubs, never actually
restricted to one club — see note below) were preserved exactly; only the
window's *position* was unfrozen.

**Changes made:**

- `v12_gw1_gw6_history_context.py::build_retrospective_context()` gained two
  new optional parameters: `historical_gws` (the already-dynamically-computed
  list of finalized season-to-date GWs the live report already carries for
  the official coverage gate) and `rolling_window_size` (default 6). A new
  `_default_rolling_window()` helper derives a trailing N-GW slice ending at
  the latest finalized GW in that list. Omitting `historical_gws` preserves
  the exact legacy `GW1..6` behavior, so every existing call site and test
  is unaffected unless it opts in.
- `v12_integrated_report_runner.py`'s single call site now passes its
  already-computed `historical_gws` through, so the live window rolls
  forward with the season instead of staying pinned to GW1-6.
- `src/runtime_v6/domains/acquisition/fotmob_backfill.py::finalized_match_ids()`
  gained a `_rolling_allowed_gws()` path: when config has no explicit
  `historical_gws` list, it derives the allowed GW set from the provider's
  own most-recently-finished rounds already present in the same league feed
  (no new acquisition dependency needed). The explicit static-list path is
  preserved unchanged for any config/test that still sets it.
- `config/v6/source_registry.json`'s `match_details_history` now sets
  `"rolling_window_size": 6` instead of the static `"historical_gws": [1..6]`
  — the live acquisition config itself is unfrozen, not just the downstream
  builder.
- `v12_report_orchestration.py`'s "GW1-GW6 VERIFIED CONTEXT" / "GW1-GW6
  scoped" narration lines now read the actual window from
  `context["historical_gws"]` instead of a hardcoded literal.
- Two new tests added (`test_historical_performance_context.py`):
  rolling-window derivation in `build_retrospective_context()` (including a
  short-season edge case that must not invent ungenerated GWs), and the
  rolling path in `finalized_match_ids()` alongside the preserved legacy
  static-list path. `BASELINE_TOTAL` updated 1791 → 1793 and re-verified
  against an actual `collect()` run (1793 == 1793).
- Full existing suite for the touched modules re-run and green: 19/19 in
  `test_historical_performance_context.py`, 41/41 in
  `test_integrated_report_runner.py`. One failure
  (`test_s14_uses_authenticated_economics_authority`) was confirmed
  pre-existing and unrelated by reproducing it against the pre-change tree
  with `git stash`.

**What was deliberately left out of scope, and why:**

- The `focus_team`/`focus_player_ids` Chelsea-and-3-players narrative
  spotlight section (`v12_report_orchestration.py`'s "CHELSEA GW1-GW6
  OBSERVED RESULTS" block) was left hardcoded. This is a separate, cosmetic
  display feature from the pattern layer itself: `_manager_role_longitudinal()`
  and `_all_clubs_tactical_coverage()` were never actually restricted to one
  club — they already iterate all 20 clubs regardless of `focus_team_id` —
  so generalizing the window is the real fix; re-pointing the spotlight
  section at a different club is a separate, owner-level editorial choice,
  not a correctness gap.
- `priority_native_team_ids: [8455]` (Chelsea) in the acquisition config
  controls fetch ORDER under a constrained daily request budget, not
  coverage or correctness — left as-is for the same reason.
- A separate, unrelated frozen-"GW1-GW6"-literal check was found in passing
  at `v12_integrated_report_runner.py`'s `historical_coverage_status`
  computation (`historical_range == "GW1-GW6"`) and in
  `report_materializer.py`'s equivalent (`historical_coverage.get("range")
  == "GW1-GW6"`). This belongs to the *official full-season history
  coverage gate* (a different subsystem from this 6.6 FotMob bridge,
  related instead to the already-re-verified 6.1 chain), and since the
  season has progressed past GW7 this comparison likely now always
  evaluates false. This was NOT touched in this pass — it needs its own
  isolated investigation and test coverage before changing, and is flagged
  here for the owner's awareness rather than fixed silently alongside an
  unrelated change.
- Press-conference ingestion remains BLOCKED/absent per owner direction —
  no acquisition source was fabricated.

## Part A: remaining frozen historical dependencies removed (owner mandate, this session)

The item flagged above as deliberately out of scope — the `historical_range
== "GW1-GW6"` literal noticed in passing during 6.6 — was picked back up
under an explicit owner mandate to audit and remove *all* remaining frozen
historical-GW-range dependencies, not just the FotMob acquisition/pattern
layer fixed under 6.6. A full sweep (`grep -rn '"GW1-GW6"\|GW1_GW6\|range(1,
7)\|range(1,7)'` across `src/`, excluding the two files already fixed under
6.6) found three more genuinely frozen dependencies, plus two references
confirmed to be legitimate and left untouched:

**Fixed:**

1. **`v12_integrated_report_runner.py`'s `historical_coverage_status`**
   (live production pipeline). Previously re-derived its own PASS/PARTIAL
   verdict from a hardcoded `historical_range == "GW1-GW6"` string
   comparison — a check that only ever matched during the early-season GW7
   planning window it was written for, and has evaluated PARTIAL
   unconditionally ever since, regardless of actual coverage. Fixed by
   reusing the already-correct, already-dynamic `history.get("status")`
   computed one scope up in the same function (gated on
   `historical_gws != list(range(1, required_gw))`, which is a genuine
   season-length-aware check, not a literal).
2. **`report_materializer.py`'s `_analytics_acceptance()`** (confirmed, in
   this same pass, NOT part of the live report pipeline — only referenced
   as a string in a service-registry check, and explicitly asserted absent
   from live services by `tests/test_live_safe_incremental_reuse.py:44`).
   Had the same frozen literal, plus a deeper, independent bug: it read
   `user.get("historical_coverage")`, a field that is never populated
   anywhere in the codebase, so this status was always PARTIAL regardless
   of the literal. Fixed to reuse `full_history`'s already-correct
   `historical_range_matches_target`/`all_historical_gws_finalized`
   (the `_full_season_history_acceptance()` result the caller already
   passes in, which was already genuinely dynamic — the bug was never in
   that function, only in `_analytics_acceptance()` reading from the wrong
   source).
3. **`v12_espn_native_tactics.py`'s `verify_espn_native_lineup_coverage()`**
   (called only from `report_materializer.py`, i.e. the same non-live
   module as item 2, but fixed for consistency since the mandate asked for
   acquisition/coverage/retrospective/narration to all use dynamic windows,
   not only the live call path). The fixture-round filter used to build the
   ESPN-native tactical-coverage denominator was a hardcoded
   `_int(row.get("round")) in range(1, 7)`, silently excluding every
   finished, identity-verified fixture played after GW6 from
   `historical_fixture_denominator`. Given an optional `historical_gws`
   parameter (defaulting to the legacy `range(1, 7)` when omitted, so
   existing callers are unaffected), and `report_materializer.py`'s one
   call site updated to pass the already-computed `context["historical_gws"]`
   through.

**Left untouched (legitimate, not frozen):**

- `v12_report_orchestration.py:4401` — `context.get("contract") ==
  "V12_GW1_GW6_RETROSPECTIVE_CONTEXT_V1"`: a module/contract *version
  name*, not a GW-range check. Changing it would break the contract
  identity, not the window.
- `v12_report_orchestration.py:4409` — the `else "GW1-GW6"` fallback string
  in the `window_label` narration helper added under the 6.6 construction
  work: this is the deliberate default label used only when
  `context.get("historical_gws")` is empty/absent, not a bug.

**Verification, not just non-regression:**

- `verify_espn_native_lineup_coverage`: new test proves a round-12 fixture
  is excluded from the denominator when `historical_gws` is omitted
  (legacy behavior preserved: `historical_fixture_denominator == 0`) and
  included when a rolled-forward `historical_gws=list(range(1, 13))` is
  passed (`historical_fixture_denominator == 1`,
  `status == "VERIFIED_ESPN_NATIVE_XI_ONLY"`).
- **All 20 Premier League clubs, explicitly verified past GW6**: the
  existing `_all_clubs_tactical_coverage()` test only exercised the legacy
  GW1-GW6 window. A new test exercises a genuinely rolled-forward GW1-GW15
  window across the full 20-club universe and asserts `scoped_club_count
  == 20`, `len(clubs) == 20`, the full `{1..20}` team-id set with no silent
  drop, and each club correctly showing 15 expected finalized fixtures (one
  per GW in the window) — proving the window reaches GW15, not just
  GW1-GW6, for every club, not a subset.
- Governance test-count baseline (`BASELINE_TOTAL`) re-verified against an
  actual `collect()` run after all test additions in this pass: 1795/1795.

## Immediate, honest conclusion

Unlike Monte Carlo (where the gap was narrow and well-defined: a
hardcoded path count at one call site), Football Intelligence already has
broad, named infrastructure across nearly every BARATAYUDA subsection,
and a wider grep sweep (`rotation_pattern`, `substitution_timing`,
`tactical_identity`, `lineup_stability`, `player_hierarchy`,
`coach_profile`, `preferred_formation`, `alternative_formation`,
`formation_identity`) surfaced more real evidence than the first,
narrower pass: per-match coach/formation acquisition in
`fotmob_tactics.py`, alternative-formation fields in two lineup
engines, and a self-reported `"PARTIAL"` rating for substitution
timing already recorded inside the codebase's own capability audit.

The shape of the real gap is now narrower and more specific than
"Coach Intelligence is missing": raw per-match coach/formation
evidence is acquired (fail-closed, advisory-only, per
`fotmob_tactics.py`'s own docstring), but no module turns that
evidence into the longitudinal per-club *pattern* layer BARATAYUDA
6.6 describes. That is the same shape BARATAYUDA itself describes in
its own framing distinction between raw observation and governed
pattern/decision layers, so building it (if the user decides to)
would be a genuinely new module, not a renaming or re-use job -
unlike every other 6.x subsection audited here, where existing
modules already cover the named need and the remaining work is
deeper verification, not new construction.

## Part B: universe-wide workload/rotation intelligence (owner mandate, this session)

Following Part A, the owner issued five additional explicit requirements
for BARATAYUDA 6.8/6.9 (physical workload, tactical rotation, fitness/
injury risk, starting security, player importance/replacement), with an
instruction not to stop at the audit stage and not to report functional
completion merely because code exists or CI passes. This section reports
what was actually built, what was reused, what remains genuinely new, and
what is honestly still blocked.

### What exists already, reused rather than rebuilt

Before writing any new code, the live pipeline was traced for every one of
the five requested dimensions, because the owner mandate explicitly
forbids a competing prediction engine. Three of the five already have
mature, universe-wide, governed infrastructure that was simply never
wired to a common call site:

- **Physical workload**: `competitive_load.py::build()` is already
  universe-wide (every bootstrap element, not one hardcoded player),
  already computes `rest_hours_to_next_known_pl_fixture`,
  `matches_in_7_days`/`matches_in_14_days`, and a descriptive `state`
  (`RESTED`/`NORMAL`/`CONGESTED`/`HIGH_ROTATION_RISK`/`UNKNOWN`) via a
  `_state()` helper that is explicitly not a blind congestion-equals-
  fatigue rule. It is `advisory_only: True` and, before this session, had
  **no caller anywhere in the live pipeline** — confirmed by grep; only
  its own `run()` entry point and its tests called it.
- **Fitness/injury risk**: `v12_rotation_risk.py::validate_rotation_events()`
  and its sibling functions are already fully generic — they take
  `player_id` as a parameter and contain no internal hardcoding. The
  hardcoding lived entirely at one call site in
  `v12_integrated_report_runner.py`, not in this module (see "Haaland
  hardcoding" below).
- **Starting security**: `v12_player_minutes.py::build_player_selection_evidence()`
  is already universe-wide and already separates `selection_posterior`/
  `start_rate` (season-to-date) from `recent_start_rate`/`recent_window`
  (last three appearances) — this already satisfies the owner's time-
  horizon-separation requirement for this dimension without any new code.

A fourth piece, `v12_stageb_evidence.py` + `v12_stagec_universe_scanner.py`,
already computes per-player availability state, a `congestion_factor`
diagnostic, and role-duty evidence, universe-wide and live — but
**explicitly only on a deep-copy of projections**, never mutating the
canonical scoring path. This existing module is declared as the sole
owner of the congestion-factor concept, to prevent this session's new
work from creating a second, competing source of the same signal.

### What is genuinely new

Only one dimension had no prior implementation anywhere in the codebase:
**player importance and replacement availability** (same-team,
same-position teammate counting and availability). This is the only
dimension actually computed from scratch in this session's new module.

### New module: `src/engines/v12_universe_workload_rotation_intelligence.py`

A thin, non-duplicative integration layer, contract
`V12R_UNIVERSE_WORKLOAD_ROTATION_INTELLIGENCE_V1`. It does not recompute
anything the modules above already compute — it reads their outputs as
dependency-injected parameters (`competitive_load_snapshot`,
`tactical_coverage`, `rotation_news_by_element`,
`selection_evidence_by_element`) and assembles them into five explicitly
separated per-player dimensions, each independently tagged with its own
time horizon:

| Dimension | Time horizon | Owner (reused, not recomputed) |
|---|---|---|
| Physical workload | 7/14/21-day workload | `competitive_load.py` |
| Tactical rotation | Last six finalized GWs, club-level | `v12_gw1_gw6_history_context.py`'s tactical coverage |
| Fitness/injury risk | Next match | `v12_rotation_risk.py::validate_rotation_events()` |
| Starting security | Season-to-date vs. last three appearances | `v12_player_minutes.py::build_player_selection_evidence()` |
| Importance/replacement | Season-to-date squad structure | new in this session |

Governance declarations baked into every output row and the module's own
`governance` block: `no_second_congestion_owner: True` (names
`v12_stageb_evidence.xmins_context_overlay` as the sole congestion owner),
`no_fabricated_coefficients: True`, `no_automatic_rotation_penalty: True`
on the workload dimension specifically (per the owner's explicit "do not
use fixture congestion as an automatic rotation penalty" instruction),
and `wired_into_canonical_mean: False` / `shadow_only: True` at the
top level — this module never writes to `projections`, `xmins`, or
`xPts`. Missing evidence returns an explicit `UNKNOWN` status with a
`reason`, `coverage`, and `confidence` field, never a fabricated zero or
silently-copied neighbor value — verified by a dedicated test
(`test_missing_sources_report_explicit_unknown_not_fabricated_zero`).

Feature-flagged via `config/intelligence/v12r_workload_rotation_intelligence.json`,
disabled by default (`enabled: false`), with a separate
`calibration_status: "NOT_CALIBRATED"` gate — per the owner's explicit
instruction to keep uncalibrated adjustments behind a disabled flag until
acceptance evidence exists. With the flag disabled (the shipped default),
the builder returns an exact no-op (`{"enabled": False, "players": {},
"player_count": 0}`) and the live `run_deep` pipeline is provably
unaffected: the full `test_integrated_report_runner.py` suite (42 tests,
including this change) passes unchanged in shape.

### Haaland hardcoding: generalized where it is evidence, left where it is a captaincy-specific narrative

`v12_integrated_report_runner.py` had a block hardcoded to
`player_id=411` (Haaland) that filtered news, validated rotation events,
built minutes scenarios, and built a captaincy-specific "competitive
window" against OUR15 rivals, attaching the result under
`"haaland_rotation"`/`"haaland_counterpart"` keys to several sections.
Confirmed via grep: these attachments are **display/narrative-only** —
they never fed `projections`/`xmins`/`xpts`.

- The **fitness/injury-risk evidence** half of this (`validate_rotation_events`)
  is now genuinely generalized across the full canonical player universe
  via the new module's `_fitness_injury_risk()` function — proven by a
  dedicated test, `test_fitness_injury_risk_generalizes_beyond_hardcoded_element_411`,
  which supplies a qualifying official rotation-risk item for element 4
  (not 411) and asserts it is picked up identically.
- The **captaincy-specific rivals-window narrative**
  (`build_competitive_window`) was deliberately **not** force-generalized.
  That function is inherently OUR15/mini-league-rivals-scoped by design —
  it compares one player against the specific rivals' squads in the
  owner's mini-league context, which has no meaningful generalization to
  650 players without inventing a different function entirely (which
  would itself risk becoming the "competing prediction engine" the
  mandate forbids). The original Haaland-specific narrative block was
  left in place, unmodified, as a separate, additional, non-blocking
  display feature — not replaced, and not removed — while the new
  universe-wide evidence is attached as a distinct, additional section
  (`S19.content.universe_workload_rotation_intelligence`). This is a
  deliberate scoping decision, stated here explicitly rather than left
  implicit.

### Validation performed this session

- `tests/test_competitive_load.py`: +1 test for the new 21-day workload
  window (`_counts()` extended additively from a 2-tuple to a 3-tuple;
  verified no other caller of this module-private function exists, and no
  existing test does exact-dict-equality on player rows that the new
  `matches_in_21_days` key would break). 8/8 passing.
- `tests/test_universe_workload_rotation_intelligence.py` (new file): 9
  tests covering config/contract, the disabled no-op, full-universe
  coverage (not one hardcoded player), explicit-`UNKNOWN`-on-missing-data,
  and a dedicated verbatim-passthrough test per dimension proving each one
  reads its owning module's output rather than recomputing it. 9/9
  passing.
- `tests/test_integrated_report_runner.py`: +1 end-to-end test,
  `test_integrated_deep_runner_attaches_universe_workload_rotation_intelligence_when_enabled`,
  which flips the feature flag on and runs the real `run_deep()` entry
  point against this file's own 15-player canonical-universe fixture —
  not an isolated unit test. It asserts the live output actually contains
  full 15-player coverage (not a subset), all five dimensions present per
  player, a genuinely-computed (not `UNKNOWN`) `starting_security` result
  for the one element with real match rows wired through the fixture, and
  that the canonical `projections` object is byte-identical before and
  after — proving the attachment is both real and non-mutating through
  the actual production call path. 42/42 passing (41 pre-existing + 1
  new), confirming the disabled-by-default path was already proven a true
  no-op and the enabled path now proven a genuine, isolated attachment.
- Governance `BASELINE_TOTAL` re-verified against an actual `collect()`
  run: 1795 -> 1796 (the one new node in `test_integrated_report_runner.py`,
  which is a `REQUIRED_FILES` member; the two other new/changed test files
  are not currently governance-required files, so they do not move this
  baseline).

### Part A test-count discrepancy: reconciled

Running `collect()` directly with a per-`REQUIRED_FILES`-file breakdown
found **no discrepancy**: collected total 1795, baseline 1795, exact
match, before this session's own Part B addition moved it to 1796. The
full historical delta chain is self-consistent: 1726 (original) -> 1791
(+65, Phase 5 scoring commit) -> 1793 (+2, 6.6 rolling window) -> 1795
(+2, Part A); the sum of deltas (65+2+2=69) matches the total delta
(1795-1726=69). There was no discrepancy to reconcile beyond
double-checking the arithmetic, which is now on record here.

### Honestly BLOCKED / NOT_VERIFIED — not fabricated

Per the owner's explicit instruction not to report functional completion
merely because code exists or CI passes, the following items from the
owner's five-point list are **not** satisfied by this session's work and
are reported here as such, rather than glossed over:

- **"Execute a real-data GW15 shadow evaluation using the latest
  available V6 snapshot"**: **BLOCKED**. A direct filesystem search
  (`find / -type d -path "*v6/normalized*"`) in this sandbox finds only
  pytest tmp-directory fixtures created by the test suite itself, never a
  real `data/v6/normalized/` directory in the actual repository checkout.
  Only `config/v6/*.json` (source/policy configuration, not acquired
  match data) exists. No real V6 data snapshot exists anywhere in this
  sandbox to evaluate against. This is a sandbox data-availability
  limitation, not a code gap, and no synthetic result is substituted for
  it here.
- **"Separately validate actual six-GW tactical coverage across all 20
  clubs"** using **real** (non-synthetic) data: **BLOCKED** for the same
  reason. Part A's existing test
  (`test_all_clubs_tactical_coverage_scopes_full_20_club_universe_past_gw6`)
  already validates the 20-club, rolled-forward-to-GW15 coverage logic
  against synthetic fixtures, and that remains valid as a structural/logic
  proof — but it is not the real-data validation the owner asked for here,
  and is not presented as such.
- **"Use leakage-free historical backtesting to determine whether the new
  model improves prediction quality"**: **NOT STARTED**. This requires
  real historical match outcomes to backtest against (same blocker as
  above), and in any case the new module is explicitly `shadow_only: True`
  / `wired_into_canonical_mean: False` — it does not currently produce any
  prediction that differs from the canonical baseline, so there is, as
  yet, no "new model" output to backtest a prediction-quality delta
  against. This is a Part E (full functional acceptance) item, not
  resolved here.
- The owner's requested report items that depend on the above (players
  with increased/decreased starting probability, baseline-vs-enhanced
  P(start)/xMinutes/xPts, position-specific ranking changes, OUR15
  impact, transfer/XI/captaincy implications) are consequently also
  **NOT_VERIFIED** this session, for the same structural reason: the
  module is shadow-only and uncalibrated by design, so there is no
  enhanced baseline yet to compare against, and no real data to compare
  it on even once calibration exists.

These four items remain open and are carried forward explicitly into Part
E (full functional acceptance), rather than being marked done.

## Part B strengthening (owner correction accepted, real V6 data): 10 Dec 2026, 13:58 WIB

The owner corrected this session's earlier claim that no real V6 data exists in this sandbox. That correction is accepted and verified: a real, independently-acquired V6 data snapshot exists on branch `runtime-data-v6`, pinned at commit `53940159ac8913d5806c3bc9a6b3ef239e9966fc` (manifest `generated_at: 2026-12-10T05:58:43.363156+00:00`). It was fetched and checked out read-only via `git worktree add --detach` into a separate directory outside this code branch's working tree, exactly as the owner specified -- nothing from it is merged into this branch, nothing is committed back into it, and the V6 publisher is untouched. Only a results summary (`docs/baratayuda/v12r-part-b-real-data-evaluation-20261210.json`) and the read-only evaluation harness that produced it (`scripts/v12r_real_v6_gw15_shadow_evaluation.py`) are committed here.

### Manifest validation

`data/v6/manifest.json`: `overall: AMBER`, `source_count: 13` active sources, no `critical_failures` or `control_failures` (both empty lists) -- the pipeline's own fail-closed gates are intact; the AMBER rating reflects genuine, reported data-quality signal (identity-join coverage below the governed completeness threshold for several auxiliary sources, and one source, `fotmob`, at `health: AMBER` / `effective_state: STALE_CACHE` in this particular snapshot slot), not a broken pipeline. `identity.coverage.official_fpl`-equivalent canonical authority (`official_fpl`) resolves all 679 players at `coverage_ratio: 1.0`, `identity_health: GREEN` -- the pipeline's canonical spine is solid in this snapshot; several enrichment-tier sources (e.g. `understat`, 85/679 unmapped, 0.875 coverage ratio) are below threshold and correctly marked `RED` by the fail-closed identity gate, exactly as designed.

### Correction: GW15 is the next (not yet played) gameweek

The real snapshot's own bootstrap payload shows 14 finished events and GW15 as `is_next`. This matters for scoping: a "GW15 shadow evaluation" is necessarily a forward public-universe projection exercise (the next-match decision horizon BARATAYUDA 6.1 asks to separate out), not a backtest against finalized GW15 results, because GW15 has not been played as of this snapshot. A genuine leakage-free historical backtest is still possible and still owed -- but it must run against GW1-14 (already finalized), not GW15.

### Real public-universe pipeline run (`scripts/v12r_real_v6_gw15_shadow_evaluation.py`)

Calling the exact same canonical functions `run_deep()` itself uses (`_official_payload`, `build_team_strength`, `load_v6_analytics_foundation`, `build_player_projections`, `attach_official_role_evidence`, `attach_tactical_role_scores`) directly against the pinned real snapshot, bypassing only the OUR15-gated control flow (see the architecture finding below), produced:

- **679/679** real canonical players, **20/20** real canonical clubs (full universe, confirmed real, not synthetic).
- **9,242** real historical player-match rows, covering all 679 players with at least one real row.
- **679** real canonical projection rows produced end-to-end (role evidence and tactical role scores attached without error).
- Real official coverage gate: `status: PASS`, `historical_range: GW1-GW14` (14 real finalized gameweeks, confirming Part A's rolling-window fix generalizes correctly on real production data, not only the synthetic fixtures used in its own test).
- Real six-GW/20-club tactical coverage (`_analytics_production_acceptance`'s `retrospective_context.all_clubs_tactical_coverage`): `scoped_club_count: 20` (all 20 clubs correctly in scope), `historical_gws: [9, 10, 11, 12, 13, 14]` (the real rolling 6-GW window, correctly derived from the real 14-GW finalized history, not pinned to GW1-6). `expected_finalized_team_fixture_observations: 120` (20 clubs x 6 GWs) against `verified_team_fixture_observations: 0` and `complete_coach_formation_club_count: 0` -- traced to source: `fotmob` (the coach/formation evidence source) has `health: AMBER` / `effective_state: STALE_CACHE` in this snapshot slot, so the governed, fail-closed source gate (`SOURCE_NOT_GREEN`) correctly rejects all 380 of its records for this evidence layer rather than admitting stale data. This is real, honest evidence of the governance working as designed under a genuinely degraded source, not a code defect -- but it also means the real six-GW tactical-coverage validation the owner asked for is **structurally correct (20/20 clubs, correct window) but evidentially empty (0 verified observations)** in this particular snapshot slot. A snapshot taken when `fotmob` is GREEN would be needed to validate non-zero coverage.
- Part B dimensions against this real data: `starting_security` and `importance_and_replacement` genuinely `AVAILABLE` for all 679 real players (not `UNKNOWN`) -- proving these two dimensions work end-to-end on real data, not only the synthetic test fixtures. `tactical_rotation` is `AVAILABLE` at the club-scope level for all 679 players once the real `all_clubs_tactical_coverage` is wired in, though every row's `verified_tactical_team_fixture_count` is honestly `0` for the reason above -- a minor labeling refinement worth making later (something like `AVAILABLE_ZERO_VERIFIED` instead of bare `AVAILABLE` when the underlying club-level evidence is 0/0) is noted here rather than rushed in.
- `physical_workload` is `UNKNOWN` for all 679 players: confirmed structural finding, `competitive_load.py` reads its own fixed legacy data contract (`data/stats/playermatchstats_current.json`, a `player_id`/`minutes_played` schema) that has no counterpart anywhere in the V6 data platform -- this module was already known to have no live caller (see the original Part B section above); it is now additionally confirmed to be on a disjoint data contract from V6 entirely. Validating this dimension against real data requires either a V6-native workload source or a dedicated adapter, neither of which exists yet; not fabricated here.
- `fitness_injury_risk` remains `UNKNOWN` for all 679 players in this run specifically because no rotation-risk news items were wired into this evaluation (`rotation_news_by_element={}`); this is a harness-input gap, not a code or data gap -- the dimension's generalization itself was already proven on synthetic data in Part B's own test suite (`test_fitness_injury_risk_generalizes_beyond_hardcoded_element_411`).

### Confirmed architecture finding: OUR15 resolution currently blocks the entire public-universe run

`run_deep()`'s `OUR15_IDENTITY` stage (`_owned15()`) raises `IntegratedRunnerError` and aborts the entire report if the owner's personal 15-man squad cannot be resolved to exactly 15 rows. In this real snapshot, personal evidence resolution (`_personal_evidence_resolution` / `collect_personal_evidence_candidates`) finds zero candidates: it looks only for `data/v6/personal/submitted_picks.json` (or a private-data-plane equivalent under `private_data_root`), and this branch publishes no `data/v6/personal/` directory at all -- consistent with the prefetch's own `private_auth_reconciliation: PENDING_PROTECTED_PUBLISHER` status. (The owner's mini-league cache, `data/v6/mini_leagues/9477/gw_14_manager_picks.json`, does contain his own entry's picks as a league member, but the OUR15 resolver does not currently look there -- a legitimate, additive enhancement to consider, not attempted here.)

This confirms, with real data, exactly the problem the owner's instruction named: "missing private FPL credentials must not block public-universe evaluation" is currently **violated** by `run_deep()`'s own control flow -- a missing OUR15 identity blocks the *entire* run, not just the OUR15-specific sections, even though team strength, the analytics foundation, canonical projections, and Part B's universe-wide intelligence are all computed from code paths that do not themselves depend on OUR15 at all (confirmed by tracing: `strength`/`foundation`/`projections` are built using only `bootstrap`/`fixtures`/`runtime_data_root`; `owned`/`private_current_team` is referenced in roughly 20 places across the ~2,200 lines downstream of the OUR15 stage, feeding lineup optimization, ALL15 materialization and the OUR15-specific report sections).

**Deliberately not patched this session.** Making the OUR15 stage non-fatal and auditing all ~20 downstream references to guard each one safely is a real, legitimate architecture fix, but a large one to attempt safely in a single pass on a 10,000+ line production function with direct financial/decision consequences for the owner. Rather than rush a risky, partially-verified change to the core control flow, this session instead built the standalone, read-only evaluation harness above, proving the public-universe path genuinely works end-to-end on real data without needing that fix, while reporting the gap plainly rather than silently working around it in production code. Properly separating the public-universe path from the OUR15-gated path inside `run_deep()` itself is recommended as a dedicated next step, scoped and reviewed on its own.

## Part C: Opponent Intelligence (owner mandate, 10 Dec 2026, 14:22 WIB)

**Confirmed finding: BARATAYUDA 6.7's position/role-specific matchup mechanism was wired into live scoring but dormant.** Earlier re-verification (6.7 section above) confirmed `historical_projection.py` calls `build_dynamic_matchup_vector()` on every live fixture and that its base attack/clean-sheet/pressure multipliers genuinely move scoring. Tracing one level deeper this pass: that function also implements a second layer -- position/role x opponent-vulnerability *mechanism residuals* (`football_mechanism_interactions`), driven by its `_context_strength()` helper reading specific `current_context` keys (`opponent_high_line`, `opponent_central_cb_weakness`, `opponent_aerial_weakness`, `opponent_central_press_weakness`, `opponent_fullback_vulnerability`, `opponent_narrow_defence`, `opponent_set_piece_weakness`, `opponent_transition_weakness`, `opponent_pressure`, `opponent_shot_volume`). Direct inspection of the `current_context` dict `historical_projection.py` actually builds (`manager_id`, `formation`, `block_height`, `pressing_style`, `cb_personnel`, `fb_personnel`, `midfield_structure`, `team_strength_regime`, ...) confirmed none of those keys were ever populated, verified empirically by calling the live function with the exact shape of `current_context` production builds: `football_mechanism_interactions` returns `[]` unconditionally. The mechanism existed, was wired into the call site, but had never actually fired in production.

**Reused, not duplicated.** Rather than building a parallel engine, this session:
1. Added `team_strength.py::recent_team_form()` -- a pure, additive export of the module's own existing `_team_recent()` last-N-finished-matches aggregator (byte-identical output verified by a direct regression test), so "last three actual matches" can be computed with an independent 3-match window without re-deriving a new definition of recent form.
2. Built `src/engines/v12_opponent_intelligence.py`, deriving two bounded `[0, 1]` signals purely from real official fixture results: `opponent_pressure` (recent goals-conceded rate vs the team's own season defensive baseline) and `opponent_shot_volume` (recent goals-for rate vs season attacking baseline -- explicitly documented as a goal-rate proxy, not a literal shot count, since no shot-count field is reliably available). `opponent_transition_weakness` reuses the same data's away-specific concession split. The five remaining zone/personnel-specific keys (`opponent_high_line`, `opponent_central_cb_weakness`, `opponent_aerial_weakness`, `opponent_central_press_weakness`, `opponent_fullback_vulnerability`, `opponent_narrow_defence`, `opponent_set_piece_weakness`) are returned explicitly as `None` with a stated reason (require shot-zone/lineup-level data such as a GREEN fotmob `shotmap`/`attackingZones`/`lineup` source; this session's own pinned real V6 snapshot already confirmed `fotmob` is `AMBER`/`STALE_CACHE`) -- not fabricated from aggregate goals data.
3. Wired the result into `historical_projection.py`'s existing `current_context` dict construction via a new, additive, optional `official_fixtures` parameter on `build()` (default `None`), gated by the new module's own feature flag. Confirmed by a direct regression test that omitting the new parameter entirely, or supplying it with the flag at its shipped default (`enabled: false`), produces byte-identical output to the pre-Part-C function -- full backward compatibility for every existing caller, none of which were touched. Also confirmed by a second regression test that, once the flag is enabled and `official_fixtures` is supplied, `football_mechanism_interactions` on a real fixture becomes genuinely non-empty (observed: a `runner_x_transition_weakness` interaction fired from real `opponent_transition_weakness` evidence on a synthetic-but-realistic fixture), proving the previously-dormant mechanism now actually activates end-to-end through the real `historical_projection.build()` function, not a reimplementation.
4. Shipped disabled by default (`config/intelligence/v12r_opponent_intelligence.json`, `enabled: false`, `calibration_status: "NOT_CALIBRATED"`), consistent with Part B's pattern -- this is a new, uncalibrated scoring input and must not activate in production without owner-directed calibration evidence.

**Double-counting guard:** this module never recomputes team-level base attack/defence strength -- `team_strength.py::build_team_strength()` remains the sole owner of `attack_index`/`cs_index`/`pressure_index`. It supplies only the position/role-specific residual layer, consistent with the existing code comment at the call site ("Apply only mechanism-specific residuals here. Base team/opponent strength is already applied by P1.3 fixture context.").

**Not duplicating the legacy, non-live opponent-intelligence chain:** `tactical_context_service.py`/`tactical_matchup.py`/`prediction_service.py` were independently re-confirmed this pass as a separate, non-live chain (reads `DATA/"stats"/...` legacy artifacts, feeds only `prediction_service.py`, which itself has no live caller in the `run_deep()` import graph beyond `architecture_contract_validate.py`/`decision_intelligence_v313.py`, neither of which is the canonical report path) -- this was deliberately not resurrected or extended; it remains out of scope.

Tests: 13 new tests across two new files (`tests/test_opponent_intelligence.py`, 9 nodes, pure-function coverage; `tests/test_opponent_intelligence_wiring.py`, 4 nodes, real end-to-end integration through `historical_projection.build()`), both admitted to `REQUIRED_FILES` from creation. `BASELINE_TOTAL` 1813 -> 1826, reverified against an actual `collect()`/`manifest()` run. Full existing suite re-run; 232 targeted tests (opponent intelligence, contextual dynamics, P4 scenario overrides, posterior predictive, integrated report runner) pass; one pre-existing, unrelated failure (`test_deadline_match_locked_renderers.py::test_deadline_overlay_exact_tables_are_additive_not_deep_replacement`) independently confirmed via `git stash` to exist before this session's changes.

**Still open for Part C (not attempted this pass, honestly carried forward):** actual zone/personnel-level vulnerability signals (the seven `NOT_AVAILABLE_KEYS`) require a GREEN zone-level source; distinguishing genuinely new predictive information from the existing multipliers quantitatively (a real before/after scoring-impact measurement) is a Part E acceptance task, not performed here; "tactical compatibility with each player's actual role" beyond the existing role-token matching in `build_dynamic_matchup_vector()` was not extended further.

## Part D: Set-Piece Intelligence (owner mandate, 10 Dec 2026, 14:43 WIB)

**Mandate recap:** audit `build_role_duty_evidence()` and existing set-piece calculations; separate historical contribution from current verified taker responsibility, responsibility changes following transfers/injuries, and starting-certainty/competition for duties; integrate calibrated evidence into canonical event projections where supported; explicitly do not assign numerical advantages from unverified taker information.

**Finding 1 — `build_role_duty_evidence()` already implements most of the mandate, and is live, not shadow-only.** Tracing the call chain (`v12_stageb_evidence.py::build_role_duty_evidence()` -> `attach_stageb_shadow_evidence()` -> `v12_stagec_universe_scanner.py::prepare_stagec_projection_copy()` -> `build_stagec_from_canonical_inputs()` -> `v12_integrated_report_runner.py`'s live `run_deep()`, gated by `_stagec_scanner_enabled()`) confirmed this chain genuinely executes inside the canonical live report path, not merely in a disabled or dead branch: `config/intelligence/v12_stagec_universe_scanner.json` ships `feature_default_enabled: true`. Critically, it operates on a `deepcopy()` of the projections (`prepare_stagec_projection_copy`'s own docstring: "Attach Stage B only to a copy; canonical projection input is untouched") and its own emitted governance block already asserts `internal_material_score_is_candidate_generation_only: True` and `final_v12_ranking_unchanged: True` -- so the FACT/DERIVED/INFERRED role-duty evidence is live-computed and surfaced in the report every run, but by design never mutates the canonical V12 lambda or ranking. This already matches the owner's own repeated instruction not to assign numerical advantages from unverified information: the existing design keeps even the *verified* duty evidence presentational rather than feeding it back into scoring.

The existing separation inside `build_role_duty_evidence()` itself already covers three of the four things the mandate asks to be separated: official verified taker order (FACT, from bootstrap `penalties_order`/`corners_and_indirect_freekicks_order`/`direct_freekicks_order`), starting-certainty and duty competition (DERIVED, from minutes/role data), and externally-claimed taker changes (INFERRED, advisory-only, with existing flags `official_fact_not_overwritten_by_external_claim: True` and `duty_rank_is_not_share_probability: True`). This is a confirmation finding: no new engineering was needed here, since the mandate's FACT/DERIVED/INFERRED separation was already built and already live.

**Finding 2 — the probabilistic set-piece chain remains permanently `PARTIAL_OR_UNAVAILABLE_FACTUAL_COMPONENTS`, a second confirmed "dormant, not absent" case.** `_set_piece_process()` in `v12_position_probability_components.py` requires five granular inputs (`set_piece_taker_share`, `set_piece_target_share`, `set_piece_shot_given_involved`, `set_piece_goal_given_shot`, `set_piece_event_rate_per_match`) to compute a fully probabilistic `posterior_set_piece_goal_rate90`. Grepping the full codebase confirmed none of these five keys is ever populated by any caller; the function is permanently stuck reporting its own honest `PARTIAL_OR_UNAVAILABLE_FACTUAL_COMPONENTS` status in production. This is distinct from, and should not be confused with, the function's separate `lambda_set_piece90` backward-looking component, which genuinely does feed live scoring from each player's own accumulated set-piece goal share -- that part was already real and live before this session, and is untouched here.

**Change made: a new categorical-only "current verified taker duty" fact, additive and non-numeric.** Rather than fabricating a `P_taker` probability from the official bootstrap's verified ordinal duty order (which would itself violate the "do not assign numerical advantages from unverified taker information" instruction -- an order of 1 is officially verified, but converting it into a specific share or probability without a calibrated basis for doing so would not be), this session added:

- `_classify_duty_order(order)`: maps the official bootstrap's integer duty order to `FIRST_CHOICE` (1), `SECOND_CHOICE` (2), `RESERVE_OPTION` (>=3), or `NOT_LISTED` (missing/unparseable) -- a label, never a number.
- `_current_verified_set_piece_duty(official_player)`: returns `None` with no official player row, else a dict with `penalty_duty`/`corner_indirect_fk_duty`/`direct_fk_duty` labels plus `source: "OFFICIAL_FPL_BOOTSTRAP"`, `is_probability: False`, `numerically_applied_to_lambda: False` -- the two latter flags exist specifically so no downstream consumer can mistake this fact for a probability or a scoring input.
- `_set_piece_process()` gained a new optional kwarg `official_player=None` (fully backward compatible) and now additively returns `"current_verified_taker_duty": _current_verified_set_piece_duty(official_player)` alongside its existing fields; nothing else in its return value changes, and a direct regression test confirms two otherwise-identical calls (with and without `official_player` supplied) produce byte-identical `posterior_set_piece_goal_rate90` and `P_goal_chain` -- the new fact is purely presentational, never multiplied into any rate.
- The live call site inside `enhance_fixture_projection()` was updated to pass `official_player=player` -- `player` is already the in-scope raw official bootstrap row that function receives on every real call (traced through `historical_projection.py`'s own `build()`, which passes `player={**player, "position": position}` from the real bootstrap `elements` list) -- so the fact is wired through the same live canonical path Part B/C used, not a parallel one.

**Tests:** 5 new regression nodes added to the existing `REQUIRED_FILES` member `tests/test_player_events_posterior_predictive.py` (`test_C6b` through `test_C6f`): absence-of-official-player returns `None`; the duty fact is categorical and explicitly flagged non-probabilistic; duty-order classification handles missing/bad/reserve input; the duty fact never perturbs the existing probabilistic chain (byte-identical `posterior_set_piece_goal_rate90`/`P_goal_chain` with and without it); and a true end-to-end test through the real `enhance_fixture_projection()` call site proving the official player row is genuinely threaded to the fact in production code, not merely in the isolated helper functions. All 118 tests in the file pass; 241 targeted tests across `tests/test_player_events_posterior_predictive.py`, `tests/test_stage1_analytics_foundation.py`, `tests/test_integrated_report_runner.py`, `tests/test_opponent_intelligence.py` and `tests/test_opponent_intelligence_wiring.py` pass. `BASELINE_TOTAL` 1826 -> 1831 (+5), reverified against an actual `collect()`/`manifest()` run.

**Still open for Part D (not attempted this pass, honestly carried forward):** the five granular inputs the fully probabilistic `_set_piece_process()` chain requires remain unpopulated by any caller codebase-wide; populating them (e.g. from a shot-map/zone-level source once one is GREEN) would let the chain move off its permanent `PARTIAL_OR_UNAVAILABLE_FACTUAL_COMPONENTS` status, but that is a data-availability gap, not something this pass could safely close without the same kind of unverified-information risk the mandate explicitly warns against. "Responsibility changes following transfers/injuries/lineup changes" is already covered at the DERIVED layer by `build_role_duty_evidence()`'s existing minutes-based recency logic (Finding 1); no additional mechanism was added here, since re-deriving a parallel version would risk double-counting against that existing, already-live evidence.

## Part E: Functional Acceptance (owner mandate, 10 Dec 2026, 15:05 WIB)

**Mandate recap:** compare legacy V12 vs enhanced V12-R on the same pinned V6 snapshot across the full universe, with leakage-free backtesting, calibration, decision quality and runtime measurement. Green CI alone is not functional acceptance.

Full captured results: `docs/baratayuda/v12r-part-e-functional-acceptance-20261210.json` (aggregate counts/metrics only -- verified no `entry_id`/`picks`/mini-league member data present, same privacy check applied to the Part B capture).

**Confirmed structural finding before any measurement was attempted: the production projection engine is forward-only, not a general historical re-projection engine.** Direct execution confirmed `historical_projection.build()` called with an already-finished `planning_gw` (e.g. GW14, in a snapshot where GW1-14 are all finalized) returns `NO_FIXTURE`/an empty horizon row for every one of the 679 real players -- the live fixture-attachment logic that feeds `xpts_by_gw` only attaches fixtures from `planning_gw` onward that are not yet finished. This is a genuine, newly-confirmed architecture property, not a bug introduced this session: the engine is built to project forward from the real next gameweek, not to re-create what it would have said before any arbitrary past gameweek. Re-purposing it for a historical walk-forward backtest at the full xPts level would require spoofing `finished=False` on real, played fixtures to fool the scheduler into treating them as upcoming -- judged too risky to attempt safely in this pass, since a subtly wrong spoof could produce a confidently-reported but misleading "backtest" number. This is flagged honestly as an open item, in the same category as Part B's OUR15 architecture finding, rather than worked around with an unverified hack.

Given this, Part E was scoped into two genuinely measurable, honestly-bounded pieces rather than one fabricated "before/after accuracy" headline number:

### 1. Legacy vs enhanced V12-R on the real, forward GW15 universe (runtime + decision output)

Ran `historical_projection.build()` twice against the same real pinned V6 snapshot and the same real, next (GW15, not yet played) planning gameweek -- once with Part C's `official_fixtures` parameter omitted (legacy V12 behavior) and once with it supplied and the opponent-intelligence feature flag force-enabled for this evaluation only (shipped repo config stays `enabled: false`), across the full real 679-player universe:

- **Runtime:** legacy 52.52s, enhanced 55.00s (actual measured numbers: 52.5155s / 55.9996s) -- a real, measured **+6.63% runtime overhead** for the full universe. Acceptable for a non-live-serving batch evaluation; not yet measured inside the full `run_deep()` critical path (still blocked by the OUR15 gate per Part B's finding).
- **Mechanism activation, reproduced at real full-universe scale:** `football_mechanism_interactions` fires for **0/679** players in the legacy run and **156/679** players in the enhanced run -- the same assertion `tests/test_opponent_intelligence_wiring.py` makes under pytest with synthetic fixtures, now independently reproduced end-to-end against the real snapshot's real 679-player universe and real fixture list.
- **Top-line mean xPts (GW15) barely moves** (2.0748 legacy vs 2.0791 enhanced): expected and correctly diagnosed, not a false negative -- Part C's residual layer adjusts position/role x opponent-vulnerability multipliers inside the matchup vector, a second-order effect on a small subset of players, not the top-line aggregate; the activation proof is the interaction count above, not this aggregate.

### 2. Leakage-free walk-forward validation of the actual new predictive claim (Part C)

Rather than risk a flawed hack of the forward-only xPts engine, this directly backtests the real, falsifiable claim embedded in Part C's design: does a team's recent-N-match (window=3) goals-for/against predict that team's next real fixture's goals-for/against better than a naive season-to-date baseline with no recency adjustment? Implemented with the exact `EXPANDING_WINDOW_BY_GW` / `future_leakage: False` design already used by `v12_stage1_analytics.py::walk_forward_validate()`, applied directly to the new Part C building blocks (`team_strength.recent_team_form()` / `v12_opponent_intelligence.build_opponent_vulnerability_context()`) rather than through the forward-only engine. 10 folds (target GW5-14, each fold strictly conditioned on fixtures finished before that gameweek only), 200 real team-fixture observations.

**Result, measured honestly, not favorable to the new signal as currently specified:** naive season-baseline MAE **0.9926** goals vs recency-window(3) MAE **1.0217** goals -- `recency_improves_on_naive: false`. Per-fold detail (`fold_detail` in the captured JSON) shows a mixed picture across GW5-14, with the recency signal beating the naive baseline in 4 of 10 folds and losing in 6 of 10, netting an aggregate loss. Following the codebase's own established principle for this exact situation (`complex_model_survives_only_if_metric_improves`, already asserted by the existing `walk_forward_validate()` for other signals): **this signal, as currently specified (raw 3-match average vs season baseline), does not yet pass a rigorous functional-acceptance bar for predictive calibration on this real snapshot.** This is not a contradiction of Part C's own design decisions -- the config was already shipped `enabled: false` / `calibration_status: "NOT_CALIBRATED"` specifically because no calibration evidence existed yet; this result is the first real calibration evidence, and it says the signal needs refinement (e.g. a shrinkage/Bayesian blend toward the season baseline rather than a raw small-sample average, or a larger window) before any case can be made for enabling it in production. Reported as measured, not suppressed or reframed as a win.

### Honestly carried forward, not fabricated

- **Full historical xPts-level walk-forward backtest** (re-projecting what the whole decision engine would have said before each past gameweek, not just the Part C signal in isolation) remains blocked by the engine's confirmed forward-only design; a dedicated historical-replay mode or scheduler change would be needed, scoped and reviewed on its own -- same category as the OUR15 finding.
- **Part B (workload/rotation intelligence)** was not backtested: on this real snapshot its dimensions are overwhelmingly `UNKNOWN` (no live workload data source; fitness/injury risk `UNKNOWN` without rotation-news input, per Part B's own real-data findings) -- there is no real predictive claim yet to validate.
- **Part D (set-piece intelligence)** needs no backtest and none was attempted: `current_verified_taker_duty` is explicitly `is_probability: False` / `numerically_applied_to_lambda: False` -- it makes no numeric prediction to validate against outcomes, by design.
- **Decision-quality at the mini-league/captaincy level** (the owner's actual week-to-week decisions, not raw per-player error) was not measured -- doing so safely still requires the OUR15 architecture fix from Part B, since those sections of `run_deep()` are the ones gated behind personal-squad resolution.

No new tests or governance-tracked files were added for Part E (this is a standalone, read-only evaluation instrument, same category as the Part B/C harness scripts -- not added to `REQUIRED_FILES`, consistent with that precedent). `BASELINE_TOTAL` unchanged at 1831.
