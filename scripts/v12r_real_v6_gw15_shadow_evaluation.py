"""BARATAYUDA V12-R Part B -- real-data GW15 public-universe shadow evaluation.

Standalone, read-only evaluation harness, run once this session against the
real V6 data snapshot the owner pointed to on branch `runtime-data-v6`
(pinned commit 53940159ac8913d5806c3bc9a6b3ef239e9966fc), checked out
read-only via `git worktree add --detach` and never merged into this code
branch. See docs/baratayuda/v12r-part-b-real-data-evaluation-20261210.json
for the captured results and docs/baratayuda/v12r-phase2-football-intelligence-audit.md's
"Part B strengthening" section for the write-up.

This script does NOT modify or call into run_deep()'s own control flow,
which currently hard-fails the entire report if OUR15/private-owner-team
identity cannot be resolved -- a confirmed, separate architecture finding
(see the audit doc), deliberately NOT patched here given the size and risk
of that change (~20 call sites downstream of the OUR15 stage inside a single
10,000+ line function) relative to the time available this session. Instead
this harness calls the same canonical, already-tested public-universe
building blocks run_deep() itself uses (_official_payload, build_team_strength,
load_v6_analytics_foundation, build_player_projections,
attach_official_role_evidence, attach_tactical_role_scores,
_analytics_production_acceptance for the real six-GW tactical coverage, and
the Part B universe_workload_rotation_intelligence module with its feature
flag force-enabled for this evaluation only -- the shipped repo config stays
disabled: false / NOT_CALIBRATED; this script does not change it).

Nothing here writes back into the pinned data worktree, commits a runtime
snapshot, exposes private data, or changes the V6 publisher.

Usage:
    python3 scripts/v12r_real_v6_gw15_shadow_evaluation.py <runtime_data_root> <report_slot>

<runtime_data_root> is the path to a read-only checkout of the real V6 data
(e.g. a `git worktree` of branch runtime-data-v6, pinned to a specific
commit for reproducibility). <report_slot> is the timezone-aware ISO-8601
slot to evaluate against (use the pinned snapshot's own
data/v6/report_prefetch/latest.json -> target_logical_report_slot).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.engines import v12_integrated_report_runner as runner
from src.engines import v12_universe_workload_rotation_intelligence as workload_mod
from src.engines.v12_player_minutes import build_player_selection_evidence
from src.engines.v12_tactical_role import attach_tactical_role_scores
from src.models.historical_projection import build as build_player_projections
from src.models.official_role_evidence import attach_official_role_evidence
from src.models.team_strength import build_team_strength
from src.models.v12_analytics_foundation import (
    load_v6_analytics_foundation,
    require_match_foundation,
)


def main(runtime_root: Path, report_slot: str) -> dict:
    results: dict = {
        "contract": "V12R_REAL_V6_GW15_SHADOW_EVALUATION_V1",
        "runtime_root": str(runtime_root),
        "report_slot": report_slot,
    }

    official = runner._official_payload(runtime_root)
    bootstrap = official["bootstrap"]
    fixtures = official["fixtures"]
    planning_gw = runner._planning_gw(bootstrap)
    elements = bootstrap.get("elements") or []
    teams = bootstrap.get("teams") or []
    results["planning_gw"] = planning_gw
    results["real_canonical_player_universe_size"] = len(elements)
    results["real_canonical_club_universe_size"] = len(teams)

    strength = build_team_strength(bootstrap, fixtures)
    foundation = require_match_foundation(
        load_v6_analytics_foundation(
            runtime_root,
            bootstrap=bootstrap,
            planning_gw=planning_gw,
            strength=strength or {},
        )
    )
    match_rows = foundation.get("player_match_rows") or []
    covered_players = {
        int(row.get("element") or row.get("player_id") or -1)
        for row in match_rows
        if isinstance(row, dict)
    }
    covered_players.discard(-1)
    results["real_player_match_rows_count"] = len(match_rows)
    results["distinct_players_with_real_historical_match_row"] = len(covered_players)

    projections = build_player_projections(
        bootstrap,
        strength or {},
        planning_gw,
        foundation.get("historical_prior") or {},
        player_features_payload=foundation.get("player_features_payload") or {},
        player_match_rows=match_rows,
        opponent_history_rows=foundation.get("opponent_history_rows") or [],
        opponent_history_scope=foundation.get("opponent_history_scope"),
        official_fixtures=fixtures,
    )
    attach_official_role_evidence(projections, bootstrap, set_piece_notes=None)
    attach_tactical_role_scores(projections, planning_gw, team_strength=strength or {})
    rows = projections.get("rows") or projections.get("players") or {}
    results["canonical_projection_rows_produced"] = (
        len(rows) if hasattr(rows, "__len__") else None
    )

    # competitive_load.py reads its own fixed legacy data contract
    # (data/stats/playermatchstats_current.json, player_id/minutes_played
    # schema) which is independent of the V6 data platform and has no
    # equivalent file in the runtime-data-v6 branch -- confirmed structural
    # finding (this module already had no live caller before Part B; it is
    # also, now confirmed, on a disjoint data contract from V6). Not faked.
    results["competitive_load_physical_workload_real_data_status"] = (
        "BLOCKED: data/stats/playermatchstats_current.json has no "
        "counterpart in the real V6 snapshot -- confirmed structural gap"
    )

    selection_evidence_by_element: dict[int, dict] = {}
    match_rows_by_player: dict[int, list] = {}
    for row in match_rows:
        if not isinstance(row, dict):
            continue
        pid = int(row.get("element") or row.get("player_id") or -1)
        if pid > 0:
            match_rows_by_player.setdefault(pid, []).append(row)
    for element_row in elements:
        pid = int(element_row.get("id") or 0)
        if pid > 0:
            selection_evidence_by_element[pid] = build_player_selection_evidence(
                element_row, match_rows_by_player.get(pid, []),
            )

    history_acceptance, _ = runner._analytics_production_acceptance(
        runtime_data_root=runtime_root,
        official=official,
        rows=[],
        captain_surface={},
        target_planning_gw=planning_gw,
        report_slot=report_slot,
        calibration_diagnostic=None,
    )
    retro = history_acceptance.get("retrospective_context") or {}
    all_clubs = retro.get("all_clubs_tactical_coverage")
    results["real_history_coverage_status"] = history_acceptance.get("status")
    results["real_historical_range"] = history_acceptance.get("historical_range")
    results["real_six_gw_tactical_coverage"] = all_clubs

    cfg = dict(workload_mod.load_config())
    cfg["enabled"] = True
    bundle = workload_mod.build_universe_workload_rotation_intelligence(
        bootstrap=bootstrap,
        report_slot=report_slot,
        competitive_load_snapshot=None,
        tactical_coverage=all_clubs if isinstance(all_clubs, dict) else None,
        rotation_news_by_element={},
        selection_evidence_by_element=selection_evidence_by_element,
        cfg=cfg,
    )
    results["part_b_enabled"] = bundle["enabled"]
    results["part_b_player_count"] = bundle["player_count"]

    dim_status_counts: dict[str, dict[str, int]] = {}
    for prow in bundle["players"].values():
        for dim_name, dim_val in prow["dimensions"].items():
            counts = dim_status_counts.setdefault(dim_name, {})
            status = dim_val.get("status", "UNKNOWN")
            counts[status] = counts.get(status, 0) + 1
    results["part_b_dimension_status_counts_real_data"] = dim_status_counts

    return results


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(
            "usage: v12r_real_v6_gw15_shadow_evaluation.py "
            "<runtime_data_root> <report_slot>",
            file=sys.stderr,
        )
        raise SystemExit(2)
    out = main(Path(sys.argv[1]), sys.argv[2])
    print(json.dumps(out, indent=2, sort_keys=True, default=str))
