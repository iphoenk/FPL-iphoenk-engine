"""BARATAYUDA V12-R Phase 18, Step 2: shadow execution (multi-seed).

Runs the SAME unchanged Monte Carlo engine (src/engines/v12_monte_carlo.py)
against the SAME bounded benchmark dataset
(src/engines/v12_monte_carlo_acceptance.build_acceptance_fixture, the
existing fixture used by the canonical >=500k acceptance tests) at:

  - the legacy canonical path count (500,000, canonical=True) -- i.e. what
    the DEEP pipeline runs today with the adaptive flag OFF, and
  - each BARATAYUDA V12-R adaptive tier below LEGACY (MC-LITE, MC-STANDARD,
    MC-DEEP; canonical=False), each now using its own checkpoint_schedule
    (config/intelligence/v12r_adaptive_monte_carlo.json) so the convergence
    diagnostic gets >=2 checkpoints and a genuine PASS/INSUFFICIENT_STABILITY
    verdict instead of INSUFFICIENT_CHECKPOINTS by construction.

across several independent seeds, and reports measured wall-clock runtime
and measured decision-relevant deltas (mean route delta vs HOLD, P(route
beats HOLD), convergence status) per seed plus an aggregate (mean/std/min/
max of the per-seed delta vs legacy) per tier. No numbers in this script's
output are invented; every figure comes from an actual run of the real
engine in this process.

Usage:
    python3 tools/baratayuda_v12r_shadow_execution.py [--json out.json]

This does not modify config/intelligence/v12r_adaptive_monte_carlo.json
("enabled" stays false) and does not touch production state. It is a
read-only comparison harness.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.engines.v12_monte_carlo import (  # noqa: E402
    load_adaptive_mc_config,
    package_route_definitions,
    resolve_adaptive_mc_tier,
    run_correlated_monte_carlo,
)
from src.engines.v12_monte_carlo_acceptance import build_acceptance_fixture  # noqa: E402


SEEDS = list(range(14092026, 14092026 + 20))  # 20 seeds for stronger evidence

ADAPTIVE_CFG = load_adaptive_mc_config()
TIER_NAMES = ["MC-LITE", "MC-STANDARD", "MC-DEEP", "MC-LEGACY"]
TIERS = {name: dict(ADAPTIVE_CFG["tiers"][name]) for name in TIER_NAMES}


def _run_tier(projections, route_defs, *, name: str, actual_paths: int, canonical: bool,
              checkpoints, seed: int) -> dict:
    started = time.perf_counter()
    result = run_correlated_monte_carlo(
        projections,
        route_defs,
        actual_paths=actual_paths,
        seed=seed,
        input_snapshot_id=f"V12R_SHADOW_EXECUTION:{name}:{seed}",
        canonical=canonical,
        horizons=(1,),
        selected_route_id="R1",
        generated_at="2026-12-10T00:00:00Z",
        factual_snapshot_timestamps={"fixture": "2026-12-10T00:00:00Z"},
        checkpoint_schedule=checkpoints,
    )
    wall_seconds = time.perf_counter() - started
    metrics = result.get("metrics") or {}
    route_metric = dict((metrics.get("R1") or {}).get("1") or {})
    return {
        "tier": name,
        "seed": seed,
        "actual_paths": actual_paths,
        "canonical": canonical,
        "wall_seconds": round(wall_seconds, 4),
        "execution_state": result.get("execution_state"),
        "canonical_pass": result.get("canonical_pass"),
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

    rows = []
    for seed in SEEDS:
        for name in TIER_NAMES:
            tier = TIERS[name]
            rows.append(
                _run_tier(
                    projections,
                    route_defs,
                    name=name,
                    actual_paths=tier["actual_paths"],
                    canonical=tier["canonical"],
                    checkpoints=tier.get("checkpoints"),
                    seed=seed,
                )
            )

    by_seed = {}
    for row in rows:
        by_seed.setdefault(row["seed"], {})[row["tier"]] = row

    for seed, tier_rows in by_seed.items():
        legacy = tier_rows["MC-LEGACY"]
        for name, row in tier_rows.items():
            if name == "MC-LEGACY":
                row["mean_delta_vs_legacy"] = 0.0
                row["p_delta_vs_legacy"] = 0.0
                continue
            row["mean_delta_vs_legacy"] = round(
                row["mean_difference_vs_hold"] - legacy["mean_difference_vs_hold"], 4
            )
            row["p_delta_vs_legacy"] = round(
                row["p_route_gt_hold"] - legacy["p_route_gt_hold"], 4
            )

    print(f"{'seed':<12} {'tier':<12} {'wall_s':>8} {'conv':<20} {'mean_Δ_vs_legacy':>16} {'P_Δ_vs_legacy':>14}")
    for seed in SEEDS:
        for name in TIER_NAMES:
            row = by_seed[seed][name]
            print(
                f"{seed:<12} {name:<12} {row['wall_seconds']:>8.3f} {str(row['convergence_status']):<20} "
                f"{row['mean_delta_vs_legacy']:>16.4f} {row['p_delta_vs_legacy']:>14.4f}"
            )

    print()
    print(f"{'tier':<12} {'n_seeds':>8} {'mean(Δmean)':>12} {'std(Δmean)':>12} "
          f"{'min(Δmean)':>12} {'max(Δmean)':>12} {'convergence_statuses'}")
    summary = []
    for name in TIER_NAMES:
        deltas = [by_seed[seed][name]["mean_delta_vs_legacy"] for seed in SEEDS]
        statuses = sorted({by_seed[seed][name]["convergence_status"] for seed in SEEDS})
        agg = {
            "tier": name,
            "n_seeds": len(SEEDS),
            "mean_of_mean_delta_vs_legacy": round(statistics.mean(deltas), 4),
            "stdev_of_mean_delta_vs_legacy": round(statistics.pstdev(deltas), 4) if len(deltas) > 1 else 0.0,
            "min_mean_delta_vs_legacy": round(min(deltas), 4),
            "max_mean_delta_vs_legacy": round(max(deltas), 4),
            "convergence_statuses_seen": statuses,
        }
        summary.append(agg)
        print(
            f"{name:<12} {agg['n_seeds']:>8} {agg['mean_of_mean_delta_vs_legacy']:>12.4f} "
            f"{agg['stdev_of_mean_delta_vs_legacy']:>12.4f} {agg['min_mean_delta_vs_legacy']:>12.4f} "
            f"{agg['max_mean_delta_vs_legacy']:>12.4f} {statuses}"
        )

    if args.json:
        args.json.write_text(json.dumps({"per_seed": rows, "summary": summary}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
