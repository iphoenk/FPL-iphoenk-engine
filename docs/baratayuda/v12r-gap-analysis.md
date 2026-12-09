# BARATAYUDA V12-R — Phase 0 Repository & Production Audit

Status: PARTIAL.

- 4.1 Repository inventory: DONE (static).
- 4.2 Dependency mapping: PARTIAL — Monte Carlo coupling mapped from source
  (below); full execution-dependency graph (QA gates, report schemas,
  scheduler dependencies) not yet complete.
- 4.3 Baseline measurement: NOT DONE. Runtime, CPU, memory, cache-hit-rate
  and failure-rate figures require instrumenting and running the live
  pipeline (or reading real CI run telemetry), which has not happened in
  this pass. No numbers are invented here; this section is intentionally
  left empty rather than filled with placeholders.
- 4.4 Full module-by-module gap table: NOT DONE — depends on 4.2/4.3.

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

## 4. Phase 0.2 — Monte Carlo dependency mapping (source-level)

46 files under `src/` reference Monte Carlo in some form. The two densest
are `src/engines/v12_monte_carlo.py` (the model itself, 70 references) and
`src/engines/v12_integrated_report_runner.py` (the DEEP report pipeline,
69 references) — i.e. Monte Carlo is not an isolated module, it is wired
directly into the main report orchestrator.

### 4.2.1 Mandatory coupling found (concrete evidence)

In `src/engines/v12_integrated_report_runner.py`, stage `P1_4_MONTE_CARLO`
of the DEEP pipeline calls:

```
run_package_monte_carlo(
    projections, package_utility,
    actual_paths=500_000,
    ...
    canonical=True,
    ...
)
```

as a pipeline `_stage(..., required=True)` whenever `package_utility and
material_mc_routes` are present — i.e. the canonical 500,000-path Monte
Carlo runs unconditionally as part of every DEEP report, hardcoded to the
full canonical path count. There is no cheaper mode (MC-LITE/STANDARD) in
this call site today. This is the exact anti-pattern BARATAYUDA section
10.3 names: *"Do not activate Monte Carlo merely because a report is
classified as DEEP."*

### 4.2.2 QA gate coupling

`src/runtime_v6/domains/report_plane/report_qa.py` (~line 2528) has a QA
check: if `proof.get("monte_carlo")` is missing, it fails
`V12_MONTE_CARLO_STATE_MISSING`. This gate is *not* as rigid as it first
looks — it does accept `execution_state in {"NOT_RUN", "PARTIAL"}` with a
stated reason — so the QA contract already has a hook for graceful
degradation (BARATAYUDA 10.5). But when `execution_state == "EXECUTED"`,
it additionally hard-requires `actual_paths >= 500000` and a `correlated`
flag plus several other fields — so today, any report that *does* run MC
must run the full canonical 500K to pass QA; there is no accepted
"MC-LITE/STANDARD passed QA" state yet. This is the concrete refactor
target for Phase 6 (Adaptive Monte Carlo) and Phase 17.5 (QA modernization):
the QA schema needs additional valid `execution_state`/path-count
combinations, not a bypass of the gate.

### 4.2.3 Not yet mapped

Full fan-out into `v12_formation_monte_carlo.py` (46 refs),
`v12_mini_league_overlay.py` (30 refs), `v12_p4_scenario_production.py`
(16 refs), `lineup_governance.py` (13 refs) and the remaining ~35 files is
not traced in this pass. Scheduled-task/workflow-level dependency on MC
(whether any of the 21 GitHub Actions workflows assume MC output) is also
not yet checked.
