# BARATAYUDA V12-R — Phase 0 Repository & Production Audit

Status: PARTIAL.

- 4.1 Repository inventory: DONE (static).
- 4.2 Dependency mapping: PARTIAL — Monte Carlo coupling mapped from source
  (below); full execution-dependency graph (QA gates, report schemas,
  scheduler dependencies) not yet complete.
- 4.3 Baseline measurement: PARTIAL — real CI wall-clock telemetry pulled
  via `gh api` (section 6 below). CPU/memory/cache-hit-rate are NOT
  captured (GitHub-hosted runners don't expose that without extra
  instrumentation this pass didn't add); those remain NOT DONE.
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

## 5. Phase 18 Step 2 — Shadow execution (multi-seed, with tier-specific convergence checkpoints)

### 5.1 First pass (single seed) found a tooling gap, not just a data gap

The first run (single seed `14092026`) showed every adaptive tier reporting
convergence status `INSUFFICIENT_CHECKPOINTS` rather than a real verdict.
Root cause (confirmed by reading `run_correlated_monte_carlo`): the
checkpoint list used for the convergence diagnostic is
`[c for c in canonical_cfg["checkpoints"] (50k/100k/250k/500k) if c <= actual_paths]`,
plus `actual_paths` itself. For `actual_paths` below 50,000 (MC-LITE,
MC-STANDARD) this yields exactly one checkpoint — and `_convergence`
requires at least two to assess stability — so `INSUFFICIENT_CHECKPOINTS`
was guaranteed by construction, independent of how good the tier actually
is. This was a real gap, not a data/seed problem, so it was fixed first
(see 5.2) rather than worked around in the shadow-execution script.

### 5.2 Fix: optional `checkpoint_schedule` override (additive, opt-in)

Added `checkpoint_schedule: Sequence[int] | None = None` to
`run_correlated_monte_carlo` and `run_package_monte_carlo`. When omitted
(every pre-existing caller, and the MC-LEGACY tier), behavior is
byte-for-byte unchanged — verified by a new regression test
(`test_68_checkpoint_schedule_none_preserves_canonical_default_checkpoints`)
asserting the exact legacy checkpoint derivation still fires. When
supplied, it overrides the checkpoint list used only for that call. Each
adaptive tier below now carries its own schedule in
`config/intelligence/v12r_adaptive_monte_carlo.json`:

| tier | actual_paths | checkpoints |
|---|---:|---|
| MC-LITE | 1,000 | 250 / 500 / 1,000 |
| MC-STANDARD | 10,000 | 2,500 / 5,000 / 10,000 |
| MC-DEEP | 50,000 | 12,500 / 25,000 / 50,000 |
| MC-LEGACY | 500,000 | unchanged (canonical default) |

### 5.3 Multi-seed shadow execution (20 independent seeds)

Ran `tools/baratayuda_v12r_shadow_execution.py` across 20 seeds
(`14092026`–`14092045`), same bounded benchmark fixture
(`build_acceptance_fixture()`), same route (`R1` vs `HOLD`), legacy
MC-LEGACY (500k, canonical) run once per seed as that seed's own baseline.
Raw per-seed and aggregate data:
`docs/baratayuda/v12r-shadow-execution-multiseed-20261210.json`.
(An initial 5-seed pass was run first and showed the same ranking; it was
superseded by this 20-seed run and is not reported separately.)

| tier | n seeds | mean(Δmean vs legacy) | stdev | min | max | PASS rate |
|---|---:|---:|---:|---:|---:|---|
| MC-LITE | 20 | −0.0022 | 0.0882 | −0.1845 | +0.1446 | 4/20 (20%) |
| MC-STANDARD | 20 | +0.0130 | 0.0452 | −0.0816 | +0.1323 | 14/20 (70%) |
| MC-DEEP | 20 | −0.0039 | 0.0164 | −0.0314 | +0.0257 | **20/20 (100%)** |
| MC-LEGACY | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 20/20 (100%) |

Wall time (representative, one seed): MC-LITE ~0.04s, MC-STANDARD ~0.07–0.08s
(~25–30x faster than legacy), MC-DEEP ~0.27–0.31s (~6–8x faster), MC-LEGACY
~1.6–2.1s.

**Measured, honest findings (20 seeds > the earlier 5-seed pass, same
ranking, now with real convergence-rate statistics):**

- **MC-DEEP (50k paths) converges every time** (20/20 PASS) with a small,
  tight bias vs the 500k legacy benchmark (mean −0.004, stdev 0.016,
  worst-case seed only −0.031/+0.026) at ~6–8x the speed. This is the one
  tier whose evidence, on this fixture, would support moving toward Phase
  18 Step 3 (controlled activation) — not because it is "done," but
  because it is the only tier with a consistent, repeatable PASS.
- **MC-STANDARD (10k paths) converges most of the time but not reliably**
  (14/20 = 70% PASS), with a wider, less centered spread (mean +0.013,
  stdev 0.045, one seed as high as +0.132). At ~25–30x the speed of
  legacy it is tempting, but a 30% non-convergence rate on a bounded
  fixture is not something to activate without more work (e.g. a higher
  path floor, or only using it when `mc_invocation_policy` already signals
  a wide decision margin).
- **MC-LITE (1k paths) does not converge reliably** (4/20 = 20% PASS) and
  has the widest spread of any tier (stdev 0.088, range −0.18 to +0.14,
  larger in magnitude than some of the actual decision deltas it would be
  used to evaluate). It should not be used for decisions as currently
  configured. The convergence check is doing exactly what it should here —
  it is correctly refusing to call this converged 80% of the time, rather
  than silently reporting PASS.
- This remains one bounded synthetic fixture (20 seeds does not substitute
  for a second, independently-built fixture or real historical factual
  snapshots). BARATAYUDA 13.3's caution against evaluating decision
  quality from a single outcome is addressed at the seed level here, but
  not yet at the fixture level.

**Conclusion of this shadow-execution pass:** MC-DEEP has real, repeatable
evidence supporting it as production-worthy on this fixture. MC-STANDARD
and MC-LITE do not yet have evidence supporting activation — MC-STANDARD
needs either more seeds/a different path floor or a policy restriction to
low-stakes decisions, and MC-LITE should not be enabled at its current
path count. `V12R_ADAPTIVE_MONTE_CARLO` stays `false` in production; this
PR adds and validates the capability, it does not activate it. Turning it
on, even for MC-DEEP alone, is a production-activation decision the owner
should make explicitly (BARATAYUDA Phase 18 Step 3), not something this
PR does unilaterally.

### 4.2.3 Not yet mapped

Full fan-out into `v12_formation_monte_carlo.py` (46 refs),
`v12_mini_league_overlay.py` (30 refs), `v12_p4_scenario_production.py`
(16 refs), `lineup_governance.py` (13 refs) and the remaining ~35 files is
not traced in this pass. Scheduled-task/workflow-level dependency on MC
(whether any of the 21 GitHub Actions workflows assume MC output) is also
not yet checked.

## 6. Phase 0.3 — Baseline measurement (real CI telemetry, not a live run)

Pulled via `gh api repos/iphoenk/FPL-iphoenk-engine/actions/workflows/363126796/runs`
(workflow "V12 integrated report runner", 100 most recent successful runs).
These are real GitHub Actions wall-clock durations (`run_started_at` to
`updated_at`), i.e. full CI job time including checkout/env setup, not an
isolated measurement of pipeline compute alone — labelled as such, not
presented as more precise than it is.

| mode | n runs | min | p50 | p95 | max |
|---|---:|---:|---:|---:|---:|
| DEEP | 34 | 171s | 349s | 397s | 407s |
| PRICE | 10 | 93s | 106s | 137s | 137s |
| MATCH | 3 | 45s | 48s | 52s | 52s |

This is the real baseline the BARATAYUDA Phase 12 performance targets
("at least 50% reduction in routine execution runtime... zero mandatory
Monte Carlo iterations for routine monitoring") would be measured against
once/if `V12R_ADAPTIVE_MONTE_CARLO` is ever turned on for DEEP: a DEEP
occurrence today takes ~5.8 minutes at p50 (171s-407s range across 34
real occurrences), of which the shadow-execution numbers in section 5.3
suggest the Monte Carlo stage itself is a meaningful fraction (legacy
MC500K alone took 1.6-2.1s on the small synthetic acceptance fixture in
section 5, which is far smaller than the real OUR15/full-universe
package the live DEEP pipeline actually simulates — so the real MC500K
share of the real ~349s p50 cannot be read off from the fixture numbers;
it would need to be measured directly, e.g. via `V12_STAGE_PROFILE_DIR`
profiling already present in `_stage_profile_path()`/`_PROFILED_STAGE_NAMES`
in `v12_integrated_report_runner.py`, which this pass did not invoke).

Not measured in this pass: CPU/memory utilization (not exposed by
standard GitHub-hosted runners without extra instrumentation), cache hit
rate, data completeness, and report size — these remain genuinely NOT
DONE, not filled with placeholders.

## 7. Phase 0.4 — Module-by-module gap table (based on sections 1-6)

Status values per BARATAYUDA's own legend (section 4.4 of the mandate).
Scope: Monte Carlo / adaptive-simulation surface only, where this pass has
direct evidence. This is not a full-repository gap table (that would need
the untraced fan-out noted in 4.2.3).

| Module / capability | File | Status | Evidence | Risk if touched further |
|---|---|---|---|---|
| Canonical MC500K engine | `src/engines/v12_monte_carlo.py` | EXISTS AND VALID | 94-135 tests passing across this branch's commits; only pre-existing failure is an unrelated CPU-count assumption | Low if left alone; this branch never changed canonical-path output |
| QA acceptance of degraded/adaptive MC | `src/runtime_v6/domains/report_plane/report_qa.py` | EXISTS AND VALID | Already accepts `PARTIAL`/`NOT_RUN` with a reason (section 4.2.2); no change needed or made | None — unmodified |
| Adaptive MC tier resolver | `config/intelligence/v12r_adaptive_monte_carlo.json`, `resolve_adaptive_mc_tier()` | DONE FUNCTIONAL, not yet production-activated | New in this branch; additive; flag defaults false | Low — isolated, tested, flag-gated |
| Adaptive MC wiring into DEEP pipeline | `src/engines/v12_integrated_report_runner.py::_run_or_skip_package_monte_carlo` | DONE FUNCTIONAL, not yet production-activated | New in this branch; default path byte-identical to legacy (41+94 tests) | Low while flag is false; MEDIUM once flag flips (changes real decision inputs) |
| Tier-specific convergence checkpoints | `checkpoint_schedule` param on `run_correlated_monte_carlo`/`run_package_monte_carlo` | DONE FUNCTIONAL | New in this branch; `None` default proven byte-identical (test_68) | Low |
| MC-DEEP tier (50k paths) validity | n/a (tier definition) | MONITOR — promising, not yet owner-accepted | 20/20 seeds PASS, tight bias (section 5.3) on ONE bounded synthetic fixture | Needs a second fixture / real snapshot before Phase 18 Step 3 |
| MC-STANDARD tier (10k paths) validity | n/a | MONITOR — insufficient evidence | 14/20 (70%) PASS, wider bias (section 5.3) | Not ready; needs more seeds or a policy restriction |
| MC-LITE tier (1k paths) validity | n/a | BLOCKED BY DATA (evidence says: don't use yet) | 4/20 (20%) PASS, widest spread (section 5.3) | Should not be enabled as configured |
| Real-pipeline MC runtime share of a live DEEP occurrence | n/a | MISSING | Section 6 explicitly notes this needs `V12_STAGE_PROFILE_DIR` profiling on a real run, not yet done | Needs an authorized profiling run against real/live data |
| Full MC fan-out (`v12_formation_monte_carlo.py`, `v12_mini_league_overlay.py`, etc., ~35 more files) | various | MISSING (not yet audited) | Listed, not traced (section 4.2.3) | Unknown until audited |

This table will need to grow module-by-module as later BARATAYUDA phases
(Football Intelligence, Universe Screening, Scoring Engine, Decision
Optimizer, etc.) are actually audited — none of those have been started
in this branch yet, and this document does not claim otherwise.
