# BARATAYUDA V12-R — Phase 10 Production Execution Modes: 14.1 checked

Status: PARTIAL - only subsection 14.1 (Routine hourly monitoring) was
checked in this pass, because it has a direct, sharp dependency on the
Phase 6 adaptive Monte Carlo work already shipped on this branch: it
explicitly states "Default MC-OFF" and "Do not execute full simulation
every hour." Subsections 14.2 (DEEP), 14.3 (PRICE), 14.4 (MATCH) and
14.5 (Deadline checkpoint) are not covered here.

## What was checked

`src/engines/v12_integrated_report_runner.py` - the module this
branch's Phase 6 work (`_run_or_skip_package_monte_carlo`) lives in -
has no profile-conditional gating (`"DEEP"`/`"FAST"`/`"ROUTINE"`
branching) anywhere in it; it appears to be the DEEP-mode report
builder specifically, not a shared entry point all profiles pass
through. Its single Monte Carlo call site (`P1_4_MONTE_CARLO` stage)
is therefore only reachable from a DEEP-mode report build.

Searching for other modules that call Monte Carlo functions found two
plausible "routine refresh" candidates (`v12_p6_selective_refresh.py`
and `v12_p6_runtime.py` - "P6" matches the warm-window-worker role
described in `docs/v12/FPL_V12_P6_WARM_EXECUTION.md`):

- `v12_p6_selective_refresh.py` only *reads* an already-computed
  `monte_carlo` dict from its `raw_inputs` (`raw_inputs.get("monte_carlo")`)
  to feed into a mini-league overlay recomputation - it does not call
  any Monte Carlo execution function itself. It consumes a prior
  result; it does not trigger a new simulation.
- `v12_p6_runtime.py` only references the Monte Carlo *config file
  path* (for manifest/config bookkeeping), never an execution
  function.

## Honest conclusion

Routine/warm-window refresh (the most plausible candidate for
BARATAYUDA's "routine hourly monitoring") appears structurally unable
to trigger a new Monte Carlo run at all - not because of a flag or
policy decision, but because the module doesn't call into the
simulation layer in the first place. This is a stronger form of
"Default MC-OFF" than even the Phase 6 adaptive flag provides for DEEP
mode (which is flag-gated and could in principle be turned on for
every route).

This finding is architectural, not exhaustive: it identifies the two
modules most likely to be the "routine hourly monitoring" execution
path by name and role, and confirms neither calls Monte Carlo
execution. It does not confirm these are the *only* code paths that
could run on an hourly schedule, nor does it trace the actual
scheduler/trigger configuration (`config/runtime/execution_domains.json`
per `MASTER_TASK_LIST_V3.md`) to prove hourly monitoring is wired
specifically to these two modules and nothing else. That trace is the
honest next step before this subsection could be marked fully
verified.
