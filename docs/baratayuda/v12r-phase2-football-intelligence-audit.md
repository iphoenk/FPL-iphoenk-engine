# BARATAYUDA V12-R — Phase 2 Football Intelligence: existence audit

Status: PARTIAL. This maps BARATAYUDA Phase 2 subsections (6.1-6.9) to
actual files found in the repository by name/signature, confirming
presence or absence. It is NOT a correctness or completeness review of
each module's logic (that would require reading every function body and
is out of scope for this pass) — it answers "does something for this
already exist" per BARATAYUDA's own mandate ("Audit existing
functionality before creating new modules"), not "is it good."

| BARATAYUDA 6.x | Subject | Status | Evidence |
|---|---|---|---|
| 6.1 | Player Intelligence | EXISTS, NOT RE-VERIFIED | `gameweek_lifecycle_intelligence.py`, `historical_prior_service.py`/`historical_prior_runtime.py`, `personal_gameweek_context.py`, `config/intelligence/xmins_v2.json`, `config/intelligence/historical_priors.json` |
| 6.2 | Position and Role Intelligence | EXISTS, NOT RE-VERIFIED | `v12_tactical_role.py`, `v12_position_probability_components.py`, `config/intelligence/tactical_role_canonical.json`, `config/intelligence/tactical_role_context.json` |
| 6.3 | Set-Piece Intelligence | EXISTS, NOT RE-VERIFIED | `src/models/official_role_evidence.py` has explicit `_set_piece_role()` and `_penalty_role()` functions |
| 6.4 | Team Intelligence | EXISTS, NOT RE-VERIFIED | `config/intelligence/team_strength.json`, `src/engines/competitive_load.py`/`config/intelligence/competitive_load.json` |
| 6.5 | Opponent Intelligence | EXISTS, NOT RE-VERIFIED | `config/intelligence/tactical_matchup.json`, `src/intelligence/understat_tactical.py`, `config/intelligence/understat_tactical.json` |
| 6.6 | Coach Intelligence | PARTIALLY IMPLEMENTED | Only narrow signal found: `current_manager_appointment_verified` (a boolean flag, default False) in `v12_gw1_gw6_history_context.py`; `verified_formation_history_players` count in `v12_stage2_context_provenance.py`. No dedicated per-club dynamic coach-profile module (preferred/alternative formations, rotation patterns, substitution timing, post-European-match rotation, game-state behavior) was found under this name — may exist under different naming not yet searched, or may genuinely be a gap |
| 6.7 | Tactical Matchup Intelligence | EXISTS, NOT RE-VERIFIED | `config/intelligence/tactical_matchup.json`, `src/engines/tactical_decision_consumption.py`, `src/engines/tactical_context_service.py` |
| 6.8 | All-Competition Intelligence | EXISTS, NOT RE-VERIFIED (narrow) | `src/engines/understat_tactical_context.py`; competition-window separation not independently confirmed in this pass |
| 6.9 | Fatigue and Rotation Intelligence | EXISTS, NOT RE-VERIFIED | `src/engines/v12_rotation_risk.py`, `src/engines/competitive_load.py` (also feeds `mc_invocation_policy`-adjacent decisions per the Phase 6 audit) |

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
broad, named infrastructure across nearly every BARATAYUDA subsection.
The highest-confidence genuine gap found so far is **6.6 Coach
Intelligence** — the dynamic per-club coach profile BARATAYUDA 6.6
describes does not appear to exist as a first-class module; what exists
is a narrow verification flag. Before building a new Coach Intelligence
module, the next real step is to search more exhaustively (e.g. grep for
"rotation_pattern", "substitution_timing", "preferred_formation" across
the full non-test tree) in case it exists under unexpected naming, same
discipline as the rest of this audit.
