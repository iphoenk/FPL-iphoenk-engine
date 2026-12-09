# BARATAYUDA V12-R — Phases 3-9 rapid existence survey

Status: PARTIAL, existence-level only (same discipline as the Phase 2
audit: confirms named modules exist, does not re-verify each module's
internal correctness against BARATAYUDA's specific sub-requirements).

This is deliberately kept at survey depth rather than a per-phase deep
audit. The reason is evidentiary, not a shortcut taken for convenience:
`MASTER_TASK_LIST_V3.md` (frozen legacy, retained as migration-oracle)
already records REC-01 through REC-42 as predominantly **DONE PROD**
against the V3→V12 architecture this repository actually runs, and the
grep sweeps below corroborate that a correspondingly mature, named
module already exists for essentially every BARATAYUDA phase surveyed.
Treating that as "nothing to verify" would be wrong; treating it as "22
phases of greenfield work" would be a bigger error in the other
direction, and claiming deep per-module correctness verification for
all of Phases 3-9 in this pass, given what has actually been read so
far, would not be honest. What follows is what was actually confirmed.

| BARATAYUDA Phase | Subject | Status | Evidence |
|---|---|---|---|
| 3 | Universe Screening | EXISTS, NOT RE-VERIFIED | `src/engines/dss_watchlist.py`, `dss_watchlist_runtime.py` (DSS = Decision Support System; "full-universe DSS-owned" watchlist construction is V3 invariant #5 in `MASTER_TASK_LIST_V3.md`), `official_expansion.py`, `market_state_service.py` |
| 4 | BARATAYUDA Scoring Engine | EXISTS (utility-based), NOT RE-VERIFIED | `src/engines/v12_package_utility.py` is the primary scoring/utility surface feeding the optimizer; no separate module literally named "scoring engine" was found, so BARATAYUDA's specific scoring methodology (if it differs from the existing utility function) would need a side-by-side comparison, not assumed equivalence |
| 5 | Lightweight Expected-Points Engine | EXISTS (as a full, not "lightweight", xPts pipeline), NOT RE-VERIFIED | `v12_captain_frontier.py`, `v12_lineup_batch.py`, `prediction_service.py`, `prediction_evaluation.py`, `v12_contextual_dynamics.py` (modifiers over the existing xPts path, see Phase 2 audit). BARATAYUDA Phase 5's explicit ask is a *lightweight* alternative to the existing heavier path — that framing matches the repository's own Monte Carlo situation (heavy canonical + needed lightweight tiers), so the same "additive tier next to canonical" pattern used for Monte Carlo is the right template here too, not yet attempted |
| 7 | ICON+/Competitive Intelligence | BLOCKED | Requires private league/team data (team 3462711, league 9477) behind authenticated FPL session; public bootstrap-static API confirmed reachable, private endpoints are not — standing blocker carried over from Phase 0 |
| 8 | Decision Optimizer | EXISTS, NOT RE-VERIFIED | `package_optimizer_exhaustive_accelerated.py`, `package_optimizer_exhaustive_finalize.py`, `package_optimizer_frontier_contract.py`, `v12_lineup_optimizer.py`, `v12_package_search.py`, `lineup_governance.py` — a mature, multi-module exhaustive/frontier optimizer stack already exists |
| 9 | Decision Journal / Backtesting | EXISTS (evaluation-focused), NOT RE-VERIFIED | `prediction_evaluation.py`, `prediction_decision_snapshot.py`, `official_history_reconciliation.py`, `challenger_scorecard.py`. `MASTER_TASK_LIST_V3.md` REC-04 ("Settled prediction validation") is marked **MONITOR**, i.e. the mechanism exists but the repo's own task list says realized-outcome evidence has not yet accumulated enough to promote it — this is an honest, pre-existing self-rating, not a gap this audit invented |

## Honest overall conclusion across Phases 2-9

Across every BARATAYUDA phase surveyed so far (2 through 9, excluding
the explicitly credential-blocked Phase 7), the repository already has
mature, named infrastructure. The pattern that keeps recurring is not
"missing capability" but one of three honest states:
1. **Exists and is not independently re-verified against BARATAYUDA's
   specific sub-requirements** (the majority of subsections) — the
   real remaining work here is deep, module-by-module comparison
   against BARATAYUDA's text, not new construction.
2. **A genuinely new, narrow, additive layer is needed next to an
   existing heavy/canonical path** — this is the shape BARATAYUDA
   itself seems to be asking for in several places (adaptive Monte
   Carlo, a "lightweight" xPts engine) and is the one category where
   new code is clearly warranted, following the same feature-flagged,
   additive pattern already used and tested for Monte Carlo.
3. **A real, narrow, confirmed gap** — so far, only BARATAYUDA 6.6
   Coach Intelligence's longitudinal pattern layer qualifies with
   reasonable confidence.

Given the scale of a genuine 22-phase, deep-verification engineering
program (this repository alone has 475+ tests and 21+ CI workflows
behind its existing V12 surface), the responsible continuation is to
keep working through real, bounded slices — verification depth on one
module at a time, or a new additive layer where the gap is already
well-defined — rather than to claim blanket phase completion that
has not actually been checked line-by-line. This document and its
Phase 2 companion are the honest record of what has been checked so
far; everything else in BARATAYUDA's 22 phases remains open until
audited or built with the same discipline.
