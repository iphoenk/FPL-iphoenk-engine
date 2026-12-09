# BARATAYUDA V12-R — Phase 0.1 Repository Inventory (Initial Pass)

Status: PARTIAL — repository-structure inventory only. Dependency mapping (4.2),
baseline measurement (4.3) and the full module-by-module gap table (4.4) are
NOT YET DONE and must not be read into this document; they require running
the live pipeline and are out of scope for this pass.

## 1. Scope of this pass

This covers BARATAYUDA V12-R Phase 0, section 4.1 (repository inventory) only,
against the actual cloned state of `iphoenk/fpl-iphoenk-engine` at:

- SHA: `8b672200debc1927e6fb4dfb237356dc92371ee1`
- Branch: `main` (single branch; no other remote branches exist)
- Last merge: PR #1228, "classify RED no-bridge sources as PROVIDER_LIMITATION
  (reconciled)"

## 2. What this repository already is

This is **not** a greenfield build. It is a mature, actively operated production
system, already well past a "V12" baseline:

- 475 test files under `tests/`.
- 21 GitHub Actions workflows under `.github/workflows/`, including a
  dedicated scheduler/watchdog, external-clock fallback, OIDC bootstrap,
  and separate acceptance workflows for several V12/V6 subsystems.
- `MASTER_TASK_LIST_V3.md` documents 43 "non-negotiable invariants" and marks
  most V3 architecture rows **DONE PROD**, with V3 explicitly frozen/retired
  as of the current architecture (see
  `docs/LEGACY_V3_V4_V5_FREEZE_V12_PORTING_ASSESSMENT.md`) in favor of a
  "V6 factual production data plane; Canonical V12 model/decision/
  optimization/report plane" split — i.e., the V6/V12 separation the
  BARATAYUDA mandate (section 3.1) asks for already exists architecturally.
- `config/intelligence/v12_monte_carlo.json` shows the canonical Monte Carlo
  is already a correlated, structured engine (`V12_CORRELATED_MONTE_CARLO_V1`,
  `minimum_actual_paths: 500000`, checkpointed at 50k/100k/250k/500k, with a
  documented convergence contract) — this is the "MC500K" the mandate
  (3.2, 10.6) says must be preserved as a legacy benchmark.
- `src/engines/` alone has 30+ modules (canonical_decision_methodology,
  lineup_governance, dss_watchlist, competitive_load, decision_arbitration,
  gameweek_lifecycle_intelligence, etc.) plus parallel trees under
  `src/runtime_v3/`, `src/runtime_v6/` (with domain subpackages for
  acquisition, control_plane, governance, identity, observability,
  publication, report_plane), `src/intelligence/`, `src/models/`,
  `src/platform/`, `src/sources/`.
- `config/` has ~90 JSON registries spanning intelligence, runtime, sources,
  security, performance, strategy and rules — most of what BARATAYUDA Phase 1
  through Phase 8 asks for (set-piece roles, tactical role canon, fatigue/
  competitive load, mini-league overlay, price radar, package optimizer,
  rules registry) already has a named config surface.
- No `V12R_*` feature flags or `V12-R` branch/tag exist yet anywhere in the
  repo — the BARATAYUDA refactor itself has not been started in code.

## 3. Immediate implication for execution

Sections 4.2–4.4 of BARATAYUDA Phase 0 (dependency graph, baseline runtime/
compute measurement, full gap table with per-module status) cannot be done
truthfully from a static read of the repo — they require instrumenting and
running the actual pipeline against live or fixture data, which has not
happened yet in this session. Given the size of the existing system (475
tests, 21 workflows, ~90 config registries, 30+ engine modules across at
least four parallel `runtime_v*`/`src/*` trees), a full-fidelity audit is
itself a multi-session undertaking, and the full 22-phase mandate (Football
Intelligence, Universe Screening, Scoring Engine, Expected-Points Engine,
Adaptive Monte Carlo, Competitive Intelligence, Decision Optimizer, Decision
Journal, Production Execution Modes, Reporting, Performance Engineering,
Testing/QA, Deployment) is realistically weeks of engineering work on a
system this mature, not a single pass.

Per BARATAYUDA's own Execution Discipline (section 21): work proceeds in
small, coherent, independently-verifiable batches, with evidence recorded
for each, rather than claiming phase completion in bulk.
