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
against it directly, each landing a confirmed (not merely unverified)
finding: the 6.1 "last three appearances vs last three team fixtures"
separation, and the 6.6 "recent official press-conference information"
input. Both are recorded below as confirmed absent, not just
not-re-verified, and are flagged distinctly from the rest of this
table for that reason.

| BARATAYUDA 6.x | Subject | Status | Evidence |
|---|---|---|---|
| 6.1 | Player Intelligence | EXISTS, with one confirmed specific gap | `gameweek_lifecycle_intelligence.py`, `historical_prior_service.py`/`historical_prior_runtime.py`, `personal_gameweek_context.py`, `config/intelligence/xmins_v2.json`, `config/intelligence/historical_priors.json`. **Confirmed absent** (not just unverified): the literal BARATAYUDA text requires "last three player appearances" to be tracked as a window *separate* from "last three team fixtures" specifically so a player who missed two recent team fixtures cannot look fully available merely because their last three actual appearances were strong. A repo-wide grep for `last_three_appearances`, `last_three_fixtures`, `last_three_team_fixtures`, `recent_fixtures_missed`, `missed_fixtures` returned zero matches under any of these or related names — this is a real, specific, textually-grounded gap, not an unverified-but-probably-fine area like the rest of this table |
| 6.2 | Position and Role Intelligence | EXISTS, NOT RE-VERIFIED | `v12_tactical_role.py`, `v12_position_probability_components.py`, `config/intelligence/tactical_role_canonical.json`, `config/intelligence/tactical_role_context.json` |
| 6.3 | Set-Piece Intelligence | EXISTS, NOT RE-VERIFIED | `src/models/official_role_evidence.py` has explicit `_set_piece_role()` and `_penalty_role()` functions |
| 6.4 | Team Intelligence | EXISTS, NOT RE-VERIFIED | `config/intelligence/team_strength.json`, `src/engines/competitive_load.py`/`config/intelligence/competitive_load.json` |
| 6.5 | Opponent Intelligence | EXISTS, NOT RE-VERIFIED | `config/intelligence/tactical_matchup.json`, `src/intelligence/understat_tactical.py`, `config/intelligence/understat_tactical.json` |
| 6.6 | Coach Intelligence | PARTIALLY IMPLEMENTED (raw evidence exists, pattern layer does not) | `src/runtime_v6/domains/acquisition/fotmob_tactics.py` has a `_coach()` extractor that captures per-match observed coach name/native ID and formation from FotMob (explicitly "ADVISORY ONLY, never a numeric P(start) feature" per its own docstring) — this is real per-match raw evidence acquisition, not fabricated. `v12_gw1_gw6_history_context.py` has `current_manager_appointment_verified` (boolean, default False) and `v12_stage2_context_provenance.py` has `verified_formation_history_players` (count). `lineup_governance.py` and `v12_lineup_optimizer.py` both carry an `alternative_formation` field. **What is confirmed absent**: no module that turns this per-match raw evidence into the dynamic per-club *pattern* layer BARATAYUDA 6.6 asks for (preferred/alternative formations over time, rotation patterns, substitution timing, post-European-match rotation, game-state behavior, player hierarchy, set-piece assignment persistence). Also confirmed absent, specifically: BARATAYUDA's literal text explicitly asks for "Recent official press-conference information" as a 6.6 input. A repo-wide grep for `press_conference`/`press-conference` returns exactly one hit, and it is a *disclaimer*: `v12_rotation_risk.py` states its probabilities "must NOT be represented as post-press-conference P(start) estimates" — i.e. the one place this phrase appears in the codebase is explicitly ruling the capability out, not implementing it. No press-conference ingestion of any kind exists |
| 6.7 | Tactical Matchup Intelligence | EXISTS, NOT RE-VERIFIED | `config/intelligence/tactical_matchup.json`, `src/engines/tactical_decision_consumption.py`, `src/engines/tactical_context_service.py` |
| 6.8 | All-Competition Intelligence | EXISTS, NOT RE-VERIFIED (narrow) | `src/engines/understat_tactical_context.py`; competition-window separation not independently confirmed in this pass |
| 6.9 | Fatigue and Rotation Intelligence | EXISTS, PARTIAL (self-reported by the codebase itself) | `src/engines/v12_rotation_risk.py`, `src/engines/competitive_load.py` (also feeds `mc_invocation_policy`-adjacent decisions). Corroborating evidence: `src/engines/v12_contextual_dynamics.py::data_capability_audit()` is the repo's own self-rating of what data is available for its contextual-dynamics layer, and it rates `"substitution_timing": "PARTIAL"` and `"actual_role_position": "PARTIAL"` directly — an independent, pre-existing admission from the codebase itself that this exact capability is incomplete, not something inferred by this audit |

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
