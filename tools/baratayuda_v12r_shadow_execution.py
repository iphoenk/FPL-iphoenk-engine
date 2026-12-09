"""BARATAYUDA V12-R Phase 18, Step 2: shadow execution.

Runs the SAME unchanged Monte Carlo engine (src/engines/v12_monte_carlo.py)
against the SAME bounded benchmark dataset
(src/engines/v12_monte_carlo_acceptance.build_acceptance_fixture, the
existing fixture used by the canonical >=500k acceptance tests) at:

  - the legacy canonical path count (500,000, canonical=True) -- i.e. what
    the DEEP pipeline runs today with the adaptive flag OFF, and
  - each BARATAYUDA V12-R adaptive tier below LEGACY (MC-LITE, MC-STANDARD,
    MC-DEEP; canonical=False)

and reports measured wall-clock runtime and measured decision-relevant
deltas (mean route delta vs HOLD, P(route beats HOLD), convergence status)
for each. No numbers in this script's output are invented; every figure
comes from an actual run of the real engine in this process.

Usage:
    python3 tools/baratayuda_v12r_shadow_execution.py [--json out.json]

This does not modify config/intelligence/v12r_adaptive_monte_carlo.json
("enabled" stays false) and does not touch production state. It is a
read-only comparison harness.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.engines.v12_monte_carlo import (  # noqa: E402
    package_route_definitions,
    run_correlated_monte_carlo,
)
from src.engines.v12_monte_carlo_acceptance import build_acceptance_fixture  # noqa: E402


TIERS = [
    ("MC-LITE", 1_000, False),
    ("MC-STANDARD", 10_000, False),
    ("MC-DEEP", 50_000, False),
    ("MC-LEGACY", 500_000, True),
]


def _run_tier(projections, route_defs, *, name: str, actual_paths: int, canonical: bool, seed: int) -> dict:
    started = time.perf_counter()
    result = run_correlated_monte_carlo(
        projections,
        route_defs,
        actual_paths=actual_paths,
        seed=seed,
        input_snapshot_id=f"V12R_SHADOW_EXECUTION:{name}",
        canonical=canonical,
        horizons=(1,),
        selected_route_id="R1",
        generated_at="2026-12-10T00:00:00Z",
        factual_snapshot_timestamps={"fixture": "2026-12-10T00:00:00Z"},
    )
    wall_seconds = time.perf_counter() - started
    metrics = result.get("metrics") or {}
    route_metric = dict((metrics.get("R1") or {}).get("1") or {})
    return {
        "tier": name,
        "actual_paths": actual_paths,
        "canonical": canonical,
        "wall_seconds": round(wall_seconds, 4),
        "execution_state": result.get("execution_state"),
        "canonical_pass": result.get("canonical_pass"),
        "degradation_reason": result.get("degradation_reason"),
        "convergence_status": (result.get("convergence_evidence") or {}).get("status"),
        "mean_difference_vs_hold": route_metric.get("mean_difference_vs_hold"),
        "p_route_gt_hold": route_metric.get("p_route_gt_hold"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()

    projections, package = build_acceptance_fixture()
    route_defs = package_route_definitions(package, route_ids=["R1"])

    rows = [
        _run_tier(
            projections,
            route_defs,
            name=name,
            actual_paths=actual_paths,
            canonical=canonical,
            seed=14092026,
        )
        for name, actual_paths, canonical in TIERS
    ]

    legacy = next(r for r in rows if r["tier"] == "MC-LEGACY")
    for row in rows:
        if row is legacy:
            row["mean_delta_vs_legacy"] = 0.0
            row["p_route_gt_hold_delta_vs_legacy"] = 0.0
            continue
        if row["mean_difference_vs_hold"] is not None and legacy["mean_difference_vs_hold"] is not None:
            row["mean_delta_vs_legacy"] = round(
                row["mean_difference_vs_hold"] - legacy["mean_difference_vs_hold"], 4
            )
        if row["p_route_gt_hold"] is not None and legacy["p_route_gt_hold"] is not None:
            row["p_route_gt_hold_delta_vs_legacy"] = round(
                row["p_route_gt_hold"] - legacy["p_route_gt_hold"], 4
            )

    print(f"{'tier':<12} {'paths':>8} {'wall_s':>8} {'state':<10} {'conv':<12} "
          f"{'mean_Δ_vs_HOLD':>16} {'Δ_vs_legacy':>12} {'P(>HOLD)':>10} {'ΔP_vs_legacy':>14}")
    for row in rows:
        print(
            f"{row['tier']:<12} {row['actual_paths']:>8} {row['wall_seconds']:>8.3f} "
            f"{str(row['execution_state']):<10} {str(row['convergence_status']):<12} "
            f"{row['mean_difference_vs_hold']:>16.4f} {row.get('mean_delta_vs_legacy', float('nan')):>12.4f} "
            f"{row['p_route_gt_hold']:>10.4f} {row.get('p_route_gt_hold_delta_vs_legacy', float('nan')):>14.4f}"
        )

    if args.json:
        args.json.write_text(json.dumps(rows, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
