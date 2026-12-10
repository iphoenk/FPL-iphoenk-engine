# BARATAYUDA V12-R — Phase 13.5 QA modernization: verified, not just audited

Status: DONE for the specific claim below, verified by a real executable
test, not just a code read. The rest of Phase 13 (17.1-17.4: the full
unit/integration/regression/failure test matrix) is not covered by this
document - it would need its own pass against BARATAYUDA's specific
lists (last-three-window construction, anti one-hit bias, etc.) and is
not attempted here.

## BARATAYUDA's exact ask (17.5)

> Inspect existing QA gates that require MC500K output. Refactor them
> through versioned contracts so the analytical V12-R path can pass
> valid QA without mandatory simulation. Do not simply disable QA
> checks to achieve green status. Maintain equivalent or stronger
> decision-integrity safeguards.

## What was found

Reading `src/runtime_v6/domains/report_plane/report_qa.py::validate_v12_decision_semantics`
(the report-plane QA gate that inspects the Monte Carlo field of a
decision proof) shows it already has three distinct, explicit branches
keyed on `execution_state`:

- `EXECUTED`: enforces `actual_paths >= 500000`, `canonical_pass is True`,
  and a full list of provenance fields (correlation model, seed policy,
  convergence evidence, output fingerprint, etc.) - this is the
  canonical MC500K path, unchanged.
- `NOT_RUN`: only requires a non-empty `reason` string. No path count,
  no canonical_pass, no simulation at all.
- `PARTIAL`: only requires a non-empty `degradation_reason` string.
  Same - no path-count or canonical requirement.
- Anything else: `V12_MC_EXECUTION_STATE_INVALID` (fails closed, not
  silently accepted).

This means **the QA gate already supports the analytical/adaptive path
without mandatory 500K-path simulation** - it was not disabled,
weakened, or bypassed to get there; it was already built this way
before this work stream started. BARATAYUDA's instruction not to
"simply disable QA checks to achieve green status" is satisfied because
nothing was disabled - the existing gate's NOT_RUN/PARTIAL branches are
exactly the "versioned contract" BARATAYUDA asks for, and they still
enforce their own safeguards (a reason/degradation_reason must be
present and non-empty; silently omitting it still fails the gate).

## What was verified (not just read)

A new test,
`test_AA_baratayuda_phase13_5_adaptive_mc_off_output_passes_real_qa_gate`
in `tests/test_fpl_master_v12_decision_conformance.py`, closes the loop
between the Phase 6 adaptive Monte Carlo work and this Phase 13.5 claim
with a real, passing, end-to-end test rather than a read-only
inference:

1. Calls the actual Phase 6 function,
   `v12_integrated_report_runner._run_or_skip_package_monte_carlo`,
   with the adaptive flag enabled and the invocation policy forced to
   `MC_NOT_REQUIRED` -> `MC-OFF` (the same monkeypatch pattern already
   used in `tests/test_integrated_report_runner.py`), and asserts
   `run_package_monte_carlo` is never called (no simulation executes).
2. Takes that function's *real* return value (not a synthetic
   stand-in) and feeds it directly into a full, otherwise-valid
   decision proof via the existing `_valid_proof()` test helper.
3. Runs the real `validate_v12_decision_semantics` QA validator against
   that proof and asserts `status == "PASS"`, `canonical_v12_compliant
   is True`, `mc_execution_state == "NOT_RUN"`, and `failures == []`.

Verified: this test passes, alongside the full existing suite for both
touched test files (`test_fpl_master_v12_decision_conformance.py` and
`test_integrated_report_runner.py`, 69 tests combined, 0 failures).

## Honest scope limit

This confirms one specific, real claim: the adaptive-MC-OFF output this
branch produces is accepted by the existing QA gate without a 500K-path
run, with no weakening of that gate. It does not confirm the broader
17.5 claim that *every* existing QA gate requiring MC500K output has
been inventoried and refactored - only the one gate this branch's
Phase 6 work actually touches (`validate_v12_decision_semantics`'s
Monte Carlo branch) was checked. A fuller 17.5 pass would need to
enumerate every other QA/acceptance gate in the repository that
references Monte Carlo state and confirm each one the same way; that
enumeration has not been done.
