#!/usr/bin/env python3
"""Fail-closed deterministic sharding of the exact pre-repair V12 required suite.

The prior 52-file V12 suite is expanded to 57 required files and 1487 collected
pytest node IDs, including the reviewed provisional-fixture lifecycle and active-runner S02
history finality regression cases (13 Oct 2026), plus five reviewed P(start) calibration, resolution and as-of-source regressions (14 Oct 2026). Three reviewed coach/formation/role evidence fail-closed regressions (15 Oct 2026) expand the baseline to 1419. Five reviewed PRICE Stage A canonical current-team GW6-to-editable-GW7 and fail-closed provenance regressions (16 Oct 2026) raise it to 1424. Eleven reviewed Stage B finance test nodes (16 Oct 2026) bring the mandatory baseline to 1435. Sixteen reviewed PRICE Stage C route-pricing and security tests (16 Oct 2026) expand it to 1451. Nine reviewed Stage 1 exact-667 Official scanner and provider-provenance tests, plus admission of all four previously ungoverned source coverage test nodes, expand it to 1464 (16 Oct 2026). Fifteen reviewed Stage 2 context-provenance tests expand it to 1479. Eight reviewed Stage C prospective OOS runtime and Stage D fail-closed regressions expand it to 1487. One reviewed T-30M orchestrator deadline-compatibility regression (17 Oct 2026) expands the mandatory suite to 1488. One independently reviewed S15B Bench Boost submitted-slot regression (18 Oct 2026) raises it to 1489. Three verified GK-vice security and attacker review regressions (18 Oct 2026) raise the required suite to 1492. Three explicitly reviewed degraded DEEP native transport parity / stale latest rejection tests (20 Oct 2026) raise the mandatory suite to 1495. One reviewed Stage3 source-only workflow gating regression (20 Oct 2026) raises it to 1496. Twenty-six reviewed DEEP/MATCH/PRICE section-catalog isolation regressions (25 Oct 2026; two existing cross-mode render guards plus twenty-four parser-family, contamination, duplicate/missing/unexpected/reordered, unknown-mode and concurrency cases) raise it to 1522. Forty-three reviewed P0-B missed-slot reconciliation regressions (25 Oct 2026; due-slot enumeration, London DST both transitions, resolver/downstream window binding, five-state classification, private-readback verification with cross-artifact bundle/Stage3/section-family bindings, run-state parsing and API-failure handling) raise it to 1565. Fifteen reviewed verified-serving-pointer regressions (25 Oct 2026; verification-gated entry, hash/manifest/readback binding, monotonic and immutable merge, compare-and-swap, receipt matching, token and privacy handling) raise it to 1580. Five reviewed clock-cadence diagnosis regressions (25 Oct 2026; resolver-window edge binding, platform-gap versus dispatch-defect separation, non-mutating annotation, tick API failure, adapter) raise it to 1585. Six reviewed future-only recovery-plan regressions (25 Oct 2026; eligibility, defect and retry-loop refusal, supersession, per-mode bound, no dispatch capability, audit embedding) raise it to 1591. One reviewed verified-pointer receipt-window regression (25 Oct 2026) raises it to 1592. One reviewed BARATAYUDA V12-R Part B end-to-end integration regression in tests/test_integrated_report_runner.py, proving the universe workload/rotation intelligence evidence section is genuinely populated through the live run_deep path when the feature flag is enabled -- not merely a disabled no-op (10 Dec 2026), raises it to 1796. Per an explicit owner audit instruction (10 Dec 2026), the two Part B test files that were added outside REQUIRED_FILES coverage -- tests/test_competitive_load.py (8 nodes, including the Part B 21-day workload window regression) and tests/test_universe_workload_rotation_intelligence.py (9 nodes, new file) -- are admitted to REQUIRED_FILES, closing the gap where a silent deletion of either file would not have failed this gate; this raises the mandatory baseline by 17 (8 + 9) to 1813, reverified against an actual collect() run. BARATAYUDA V12-R Part C (opponent intelligence, 10 Dec 2026) adds tests/test_opponent_intelligence.py (9 nodes, new file, pure-function coverage for the new v12_opponent_intelligence.py module) and tests/test_opponent_intelligence_wiring.py (4 nodes, new file, end-to-end integration proof through the real historical_projection.build() -> build_dynamic_matchup_vector() path that the previously dormant BARATAYUDA 6.7 mechanism-residual layer now genuinely fires when enabled, and remains an exact no-op -- including full byte-identical backward compatibility for every existing caller that omits the new optional official_fixtures parameter -- when disabled or when official_fixtures is not supplied); both files are admitted to REQUIRED_FILES from the start this time, raising the mandatory baseline by 13 (9 + 4) to 1826, reverified against an actual collect() run. BARATAYUDA V12-R Part D (set-piece intelligence, 10 Dec 2026) adds 5 new regression nodes to the existing REQUIRED_FILES member tests/test_player_events_posterior_predictive.py (test_C6b through test_C6f), covering the new categorical-only current_verified_taker_duty fact surfaced from the official bootstrap's penalties_order/corners_and_indirect_freekicks_order/direct_freekicks_order fields: that it is None without an official player row, that it is explicitly non-probabilistic (is_probability=False, numerically_applied_to_lambda=False, source=OFFICIAL_FPL_BOOTSTRAP), that duty-order classification handles bad/missing/reserve input, that it never perturbs the existing probabilistic set-piece lambda chain, and that the real enhance_fixture_projection() call site (used live by historical_projection.py) genuinely threads the official player row through to this fact end-to-end; this raises the mandatory baseline by 5 to 1831, reverified against an actual collect() run. BARATAYUDA V12-R Section 4 (P0: PUBLIC_UNIVERSE independence, 10 Dec 2026) adds one regression node (test_run_public_universe_executes_full_catalog_without_private_data) to the existing REQUIRED_FILES member tests/test_integrated_report_runner.py, proving the new run_public_universe() entry point produces the full canonical player/club universe with a runtime root that contains no private owner-team data at all, independent of run_deep()'s own unchanged OUR15 fail-closed behavior; this raises the mandatory baseline by 1 to 1832, reverified against an actual collect() run. BARATAYUDA V12-R Section 6.5 (opponent intelligence, second-pass recalibration, 11 Dec 2026) adds three regression nodes to existing REQUIRED_FILES members tests/test_opponent_intelligence.py (test_shrinkage_constants_match_backtest_selected_values, test_shrunk_rate_blends_recent_toward_season_baseline; the prior test_config_contract_and_disabled_by_default is renamed in place to test_config_contract_and_calibrated_enabled_state, net zero node-count change there) and tests/test_opponent_intelligence_wiring.py (test_shipped_default_is_enabled_and_calibrated; the prior test_disabled_flag_is_exact_noop_even_with_fixtures_supplied is retargeted to explicitly monkeypatch a disabled config rather than rely on the now-changed shipped default, net zero node-count change there), covering the calibrated shrinkage blend (30% recent / 70% season-baseline weight on the 3-match goals-against rate) that a leakage-free walk-forward backtest against the real runtime-data-v6 snapshot found to be the only one of twelve tested candidates that beats the naive season-baseline predictor (MAE 0.9846-0.971104 vs 0.9926 depending on snapshot pin); this raises the mandatory baseline by 3 to 1835, reverified against an actual collect() run. A real-data historical decision-replay investigation (11 Dec 2026) found that src/engines/prediction_decision_snapshot.py -- which captures the one piece of evidence a future multi-gameweek decision-quality backtest would need -- had zero test coverage and an unguarded _persisted_comparator() call that raises a bare RuntimeError whenever dss_watchlist.json's owned_challenger_decision is not yet publication-validated; module_batch_runner.run_batch() only catches SystemExit, so that uncaught exception aborts the entire critical "reporting" service batch. Confirmed real-world impact on the `runtime-data` branch: of roughly twelve gameweek deadlines that have passed since this capture command was wired into the reporting batch, exactly one (GW3) ever produced a persisted snapshot. The fix wraps both the comparator lookup and the record-building body in narrow, evidence-justified try/except blocks that degrade to a graceful CAPTURE_SKIPPED_* status instead of raising, and tests/test_prediction_decision_snapshot.py (5 nodes, new file) is admitted to REQUIRED_FILES from the start -- closing the exact kind of previously-ungoverned coverage gap this file itself was found to have; this raises the mandatory baseline by 5 to 1840, reverified against an actual collect() run. No tests are
skipped, deselected, or replaced by subset fixtures.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

REQUIRED_FILES = [
    "tests/test_legacy_execution_isolation.py",
    "tests/test_active_native_p1_isolation.py",
    "tests/test_fpl_master_v12_decision_conformance.py",
    "tests/test_transfer_search_evidence_contract.py",
    "tests/test_player_comparator_orchestration.py",
    "tests/test_natural_deep_report_orchestration.py",
    "tests/test_natural_report_acceptance_observability.py",
    "tests/test_model_evidence_execution_binding.py",
    "tests/test_model_evidence_calibration.py",
    "tests/test_package_search_exact.py",
    "tests/test_package_utility_canonical.py",
    "tests/test_lineup_distributional_optimizer.py",
    "tests/test_p0_5_canonical_delivery_stage2.py",
    "tests/test_p0_5_scoring_integrity_stage3.py",
    "tests/test_tactical_role_canonical_scorer.py",
    "tests/test_contextual_player_dynamics.py",
    "tests/test_player_minutes_finite_state.py",
    "tests/test_player_events_posterior_predictive.py",
    "tests/test_integrated_report_runner.py",
    "tests/test_historical_performance_context.py",
    "tests/test_captain_goalkeeper_tail_review.py",
    "tests/test_captain_visible_provisional_baseline.py",
    "tests/test_lineup_watchlist_and_governance.py",
    "tests/test_stage3_upstream_diagnostics.py",
    "tests/test_delivery_reliability.py",
    "tests/test_match_mode_live_score_contract.py",
    "tests/test_public_match_delivery.py",
    "tests/test_deep_decision_content_delivery_barrier.py",
    "tests/test_p1_section_evidence_repair.py",
    "tests/test_s18_visible_route_summary.py",
    "tests/test_deep_rendered_schema_lock.py",
    "tests/test_price_delivery_barrier.py",
    "tests/test_universe_source_coverage.py",
    "tests/test_stage2_context_provenance.py",
    "tests/test_stagec_postsettlement_replay.py",
    "tests/test_stage1_analytics_foundation.py",
    "tests/test_pstart_prospective_capture.py",
    "tests/test_pstart_remote_receipt.py",
    "tests/test_monte_carlo_engine.py",
    "tests/test_cache_runtime_identity.py",
    "tests/test_cache_lineage_invalidation.py",
    "tests/test_cache_partial_change_contract.py",
    "tests/test_report_runtime_conformance.py",
    "tests/test_visible_content_proof.py",
    "tests/test_visible_report_content_contract.py",
    "tests/test_visible_report_ux_pause_action_state.py",
    "tests/test_personal_data_plane.py",
    "tests/test_private_delivery_security.py",
    "tests/test_private_publisher.py",
    "tests/test_native_content_remote_readback.py",
    "tests/test_data_platform_scheduler_authority.py",
    "tests/test_data_platform_scheduler_recovery_guard.py",
    "tests/test_data_platform_scheduler_watchdog.py",
    "tests/test_data_platform_scheduler_redundancy.py",
    "tests/test_delivery_schedule_policy.py",
    "tests/test_data_platform_precompute_control.py",
    "tests/test_runtime_cross_cpu_proof_registry.py",
    "tests/test_deep_cross_mode_render_guard.py",
    "tests/test_section_family_catalogs.py",
    "tests/test_p0b_missed_slot_reconciliation.py",
    "tests/test_verified_pointer.py",
    "tests/test_five_section_presentation.py",
    "tests/test_external_clock_gate.py",
    "tests/test_recovery_dispatch.py",
    "tests/test_competitive_load.py",
    "tests/test_universe_workload_rotation_intelligence.py",
    "tests/test_opponent_intelligence.py",
    "tests/test_opponent_intelligence_wiring.py",
    "tests/test_prediction_decision_snapshot.py"
]
BASELINE_TOTAL = 1840
CORE_SHARDS = tuple(f"core-{i:02}" for i in range(12))
HOT_SHARDS = (
    "hot-35", "hot-36-1207", "hot-36-4319", "hot-36-6471",
    "hot-37", "hot-38",
)
SHARDS = CORE_SHARDS + HOT_SHARDS


def collect() -> list[str]:
    cmd = [sys.executable, "-m", "pytest", "--collect-only", "-q", *REQUIRED_FILES]
    proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
    if proc.returncode:
        print(proc.stdout, file=sys.stderr)
        print(proc.stderr, file=sys.stderr)
        raise SystemExit(f"Original complete V12 collection failed: {proc.returncode}")
    source = set(REQUIRED_FILES)
    nodes = [
        line.strip() for line in proc.stdout.splitlines()
        if line.strip().startswith("tests/")
        and "::" in line
        and line.strip().split("::", 1)[0] in source
    ]
    if len(nodes) != BASELINE_TOTAL:
        raise SystemExit(
            f"Fail closed: V12 original collected count {len(nodes)} "
            f"!= reviewed P1 expanded baseline {BASELINE_TOTAL}. "
            "Legitimate test additions require reviewing and updating baseline."
        )
    if len(nodes) != len(set(nodes)):
        raise SystemExit("Duplicate pytest node ID in original suite collection")
    observed_files = {node.split("::", 1)[0] for node in nodes}
    if observed_files != source:
        raise SystemExit(f"Required file selection drift: missing={source-observed_files} extra={observed_files-source}")
    return nodes


def which_shard(node: str) -> str:
    prefix = "tests/test_package_utility_canonical.py::"
    if node.startswith(prefix + "test_35_prepared_compact_bench_and_cvc_match_canonical_all_550_xi"):
        return "hot-35"
    if node.startswith(prefix + "test_36_prepared_p17_full_decision_matches_pre_repair_reference"):
        for seed in ("1207", "4319", "6471"):
            if node.endswith("[" + seed + "]"):
                return "hot-36-" + seed
        raise ValueError("Unexpected parameterization for exact reference comparison: " + node)
    if node.startswith(prefix + "test_37_prepared_p17_preserves_1_2_3_5gw_cumulative_outputs"):
        return "hot-37"
    if node.startswith(prefix + "test_38_prepared_exact_p17_has_material_runtime_margin"):
        return "hot-38"
    digest = sha256(node.encode("utf-8")).digest()
    return CORE_SHARDS[int.from_bytes(digest[:8], "big") % len(CORE_SHARDS)]


def manifest() -> tuple[dict[str, list[str]], list[str]]:
    original = collect()
    groups: dict[str, list[str]] = {label: [] for label in SHARDS}
    for node in original:
        groups[which_shard(node)].append(node)
    all_shards = [node for group in groups.values() for node in group]
    counts = Counter(all_shards)
    missing = set(original) - set(all_shards)
    additional = set(all_shards) - set(original)
    duplicate = [node for node, count in counts.items() if count != 1]
    if missing or additional or duplicate or len(all_shards) != len(original):
        raise SystemExit(
            f"Fail closed: missing={missing} additional={additional} "
            f"duplicates={duplicate} original={len(original)} union={len(all_shards)}"
        )
    if any(not group for group in groups.values()):
        raise SystemExit("Fail closed: empty mandatory V12 test shard")
    return groups, original


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("coverage", "run"))
    parser.add_argument("--shard", choices=SHARDS)
    parser.add_argument("--output", default="v12-shard-coverage.json")
    args = parser.parse_args()
    groups, original = manifest()
    evidence = {
        "schema": "FPL_V12_REQUIRED_TEST_SHARD_COVERAGE_V1",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "original_required_file_count": len(REQUIRED_FILES),
        "original_collected_test_node_count": len(original),
        "union_count": sum(map(len, groups.values())),
        "duplicate_node_id_count": 0,
        "missing_node_id_count": 0,
        "shard_counts": {label: len(nodes) for label, nodes in groups.items()},
        "node_id_sha256": sha256("\n".join(sorted(original)).encode("utf-8")).hexdigest(),
        "status": "PASS",
    }
    Path(args.output).write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")
    print(json.dumps(evidence, sort_keys=True), flush=True)
    if args.mode == "coverage":
        return
    if not args.shard:
        raise SystemExit("Must supply --shard for execution")
    target = groups[args.shard]
    cpu = next(
        (line.partition(":")[2].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
         if line.startswith("model name")),
        platform.processor() or "unknown",
    )
    print(f"V12 SHARD {args.shard}: {len(target)} exact nodes on {cpu}", flush=True)
    junit = Path(f"v12-junit-{args.shard}.xml")
    t0 = time.perf_counter()
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--durations=0",
         f"--junitxml={junit}", *target],
        check=False,
    )
    elapsed = time.perf_counter() - t0
    print(f"V12 SHARD {args.shard}: pytest exit={result.returncode} wall_seconds={elapsed:.3f} CPU={cpu}", flush=True)
    if result.returncode != 0:
        raise SystemExit(f"V12 shard failure: {args.shard} exit={result.returncode}")
    actual_cases = ET.parse(junit).findall(".//testcase")
    if len(actual_cases) != len(target):
        raise SystemExit(
            f"V12 shard JUnit coverage mismatch: {args.shard} "
            f"actual={len(actual_cases)} expected={len(target)}"
        )
    print(f"V12 SHARD {args.shard} VERIFIED: {len(actual_cases)} cases completed", flush=True)


if __name__ == "__main__":
    main()
