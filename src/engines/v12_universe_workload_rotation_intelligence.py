"""BARATAYUDA V12-R Part B: universe-wide workload/rotation intelligence.

This module does NOT compute a new P(start)/xMinutes/xPoints number and
does NOT invent a coefficient. It assembles, per player across the whole
canonical universe (not just OUR15/Haaland), already-existing, already
canonical V6-sourced evidence into five clearly separated dimensions, each
tagged with its own time horizon. Where a dimension's underlying source is
unavailable for a player, that dimension is reported UNKNOWN with an
explicit reason -- never silently zeroed, never fabricated.

Reused, not duplicated:
- Physical workload (rest hours, matches in 7/14/21 days, congestion/rest
  state): `competitive_load.py::build()`'s already-universe-wide per-player
  output. This module adds nothing new here beyond reading it; it does not
  recompute rest hours or match counts.
- Tactical rotation (club-level coach/formation pattern over the rolling
  6-GW window): `v12_gw1_gw6_history_context.py::_all_clubs_tactical_coverage()`,
  looked up by the player's team_id. Club-level by construction (coaches
  rotate a squad, not one player in isolation); this module does not turn
  it into a fabricated per-player numeric multiplier.
- Fitness/injury risk (verified OFFICIAL rotation-risk news, never a
  medical diagnosis): `v12_rotation_risk.py::validate_rotation_events()`,
  generalized across any player with a qualifying news item instead of a
  single hardcoded element id.
- Starting security: the already-canonical, already universe-wide
  `v12_player_minutes.py::build_player_selection_evidence()` output
  (season-to-date posterior AND the last-three-appearances-weighted
  recent posterior, already distinct fields on that same object) is read
  as-is, not recomputed.

Genuinely new in this module (the one piece that did not exist anywhere):
- Importance/replacement availability: for the player's team+position, who
  else is registered and available. Descriptive only -- it does not
  produce a probability, and it explicitly does not assume a team-mate's
  presence changes this player's own minutes.

Double-counting guard: this module never computes its own congestion
factor or xmins adjustment. `xmins_context_overlay.congestion_factor`
already belongs to `v12_stageb_evidence.py` (Stage B), already running
live on a projections copy via
`v12_stagec_universe_scanner.py::prepare_stagec_projection_copy()`. This
module's `physical_workload` field is diagnostic context alongside that
existing overlay, not a second owner of the same number -- see
`governance.no_second_congestion_owner` on every returned row.

Fixture congestion is explicitly NOT an automatic rotation penalty here:
`physical_workload.state` (RESTED/NORMAL/CONGESTED/HIGH_ROTATION_RISK/
UNKNOWN) is a descriptive classification from the existing, already
fail-soft `competitive_load.py` state machine, not a numeric deduction
applied by this module.

Shadow-only, feature-flagged, disabled by default in production: see
`config/intelligence/v12r_workload_rotation_intelligence.json`. Disabled
is an exact no-op -- callers that do not opt in get nothing from this
module. Enabled output is attached to a candidate/shadow surface only; it
never mutates the canonical `projections` object passed in.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.rules import ELEMENT_TYPE_TO_POSITION

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "intelligence" / "v12r_workload_rotation_intelligence.json"
CONTRACT = "V12R_UNIVERSE_WORKLOAD_ROTATION_INTELLIGENCE_V1"

TIME_HORIZONS = (
    "next_match",
    "last_three_appearances",
    "last_three_team_fixtures",
    "workload_7_14_21_days",
    "last_six_finalized_gws",
    "season_to_date",
)
DIMENSIONS = (
    "physical_workload",
    "tactical_rotation",
    "fitness_injury_risk",
    "starting_security",
    "importance_and_replacement",
)


def load_config() -> dict[str, Any]:
    payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if payload.get("contract") != CONTRACT:
        raise ValueError("invalid workload/rotation intelligence contract")
    return payload


def is_enabled(cfg: Mapping[str, Any] | None = None) -> bool:
    cfg = dict(cfg if cfg is not None else load_config())
    return bool(cfg.get("enabled"))


def _i(value: Any, default: int = 0) -> int:
    try:
        return int(default if value is None else value)
    except (TypeError, ValueError):
        return int(default)


def _unknown(reason: str, *, time_horizon: str) -> dict[str, Any]:
    return {
        "status": "UNKNOWN",
        "coverage": "NOT_PROVIDED",
        "confidence": "NONE",
        "reason": reason,
        "time_horizon": time_horizon,
    }


def _physical_workload(
    element: int, competitive_load_snapshot: Mapping[str, Any] | None
) -> dict[str, Any]:
    players = (competitive_load_snapshot or {}).get("players") or {}
    row = players.get(str(element))
    if not isinstance(row, Mapping):
        return _unknown(
            "NO_COMPETITIVE_LOAD_SNAPSHOT_FOR_ELEMENT",
            time_horizon="workload_7_14_21_days",
        )
    state = row.get("state")
    return {
        "status": "AVAILABLE" if state and state != "UNKNOWN" else "UNKNOWN",
        "coverage": row.get("competition_coverage"),
        "confidence": row.get("confidence"),
        "time_horizon": "workload_7_14_21_days",
        "state": state,
        "matches_in_7_days": row.get("matches_in_7_days"),
        "matches_in_14_days": row.get("matches_in_14_days"),
        "matches_in_21_days": row.get("matches_in_21_days"),
        "rest_hours_to_next_known_pl_fixture": row.get(
            "rest_hours_to_next_known_pl_fixture"
        ),
        "last_competitive_match": row.get("last_competitive_match"),
        "source": "COMPETITIVE_LOAD_PRIMITIVE_V1",
        "owner": "competitive_load.py",
        "no_automatic_rotation_penalty": True,
    }


def _tactical_rotation(
    team_id: int | None, tactical_coverage: Mapping[str, Any] | None
) -> dict[str, Any]:
    if team_id is None:
        return _unknown("NO_TEAM_IDENTITY", time_horizon="last_six_finalized_gws")
    clubs = (tactical_coverage or {}).get("clubs") or []
    club = next(
        (row for row in clubs if isinstance(row, Mapping) and _i(row.get("team_id")) == int(team_id)),
        None,
    )
    if club is None:
        return _unknown(
            "TEAM_NOT_IN_SCOPED_TACTICAL_COVERAGE",
            time_horizon="last_six_finalized_gws",
        )
    coverage = club.get("coach_formation_coverage")
    return {
        "status": "AVAILABLE" if coverage not in (None, "NO_FINALIZED_OFFICIAL_FIXTURE") else "UNKNOWN",
        "coverage": coverage,
        "confidence": "CLUB_LEVEL_NOT_PLAYER_LEVEL",
        "time_horizon": "last_six_finalized_gws",
        "historical_gws": (tactical_coverage or {}).get("historical_gws"),
        "verified_tactical_team_fixture_count": club.get(
            "verified_tactical_team_fixture_count"
        ),
        "finalized_official_fixture_count": club.get(
            "finalized_official_fixture_count"
        ),
        "source": "V12_ALL_CLUBS_TACTICAL_COVERAGE_V1",
        "owner": "v12_gw1_gw6_history_context.py",
        "scope": "CLUB_LEVEL_COACH_FORMATION_PATTERN",
        "is_not_a_per_player_numeric_multiplier": True,
    }


def _fitness_injury_risk(
    element: int,
    rotation_news_by_element: Mapping[int, Sequence[Mapping[str, Any]]] | None,
    report_slot: str,
) -> dict[str, Any]:
    from src.engines.v12_rotation_risk import validate_rotation_events

    events = list((rotation_news_by_element or {}).get(element) or [])
    qualifying = [
        item for item in events
        if item.get("source_url")
        and str(item.get("source_class") or "").upper() == "OFFICIAL"
        and str(item.get("event_type") or "").upper() == "ROTATION_RISK"
    ]
    if not qualifying:
        return {
            "status": "UNKNOWN",
            "coverage": "NO_QUALIFYING_OFFICIAL_ROTATION_RISK_NEWS",
            "confidence": "NONE",
            "time_horizon": "next_match",
            "evidence": {
                "status": "INSUFFICIENT_EVIDENCE",
                "source_verified": False,
                "events": [],
            },
            "is_not_a_medical_diagnosis": True,
        }
    evidence = validate_rotation_events(
        qualifying, as_of_cutoff=str(report_slot), player_id=element,
    )
    return {
        "status": "AVAILABLE" if evidence.get("source_verified") else "UNKNOWN",
        "coverage": "OFFICIAL_NEWS_VERIFIED" if evidence.get("source_verified") else "REJECTED_EVIDENCE",
        "confidence": "SOURCE_VERIFIED" if evidence.get("source_verified") else "NONE",
        "time_horizon": "next_match",
        "evidence": evidence,
        "is_not_a_medical_diagnosis": True,
    }


def _starting_security(
    element: int, selection_evidence_by_element: Mapping[int, Mapping[str, Any]] | None
) -> dict[str, Any]:
    row = (selection_evidence_by_element or {}).get(element)
    if not isinstance(row, Mapping) or row.get("status") != "AVAILABLE":
        reason = (
            (row or {}).get("missing_evidence_reason")
            if isinstance(row, Mapping)
            else "NO_SELECTION_EVIDENCE_PROVIDED"
        )
        return _unknown(
            reason or "NO_SELECTION_EVIDENCE_PROVIDED",
            time_horizon="last_three_appearances",
        )
    return {
        "status": "AVAILABLE",
        "coverage": "V6_NORMALIZED_PLAYER_MATCH_ROWS",
        "confidence": "HIGH" if row.get("observed_matches", 0) >= 3 else "LOW",
        "time_horizon": "last_three_appearances",
        "season_to_date_posterior": row.get("selection_posterior"),
        "last_three_appearances_start_rate": row.get("recent_start_rate"),
        "last_three_appearances_window_size": row.get("recent_window"),
        "season_to_date_start_rate": row.get("start_rate"),
        "source": "V12_PLAYER_MINUTES",
        "owner": "v12_player_minutes.py::build_player_selection_evidence",
        "reused_not_recomputed": True,
    }


def _importance_and_replacement(
    element: int,
    player_row: Mapping[str, Any],
    bootstrap: Mapping[str, Any],
) -> dict[str, Any]:
    team_id = _i(player_row.get("team"))
    position = ELEMENT_TYPE_TO_POSITION.get(_i(player_row.get("element_type")), "UNKNOWN")
    if team_id <= 0 or position == "UNKNOWN":
        return _unknown("NO_TEAM_OR_POSITION_IDENTITY", time_horizon="season_to_date")
    teammates = [
        row for row in bootstrap.get("elements") or []
        if isinstance(row, Mapping)
        and _i(row.get("team")) == team_id
        and ELEMENT_TYPE_TO_POSITION.get(_i(row.get("element_type"))) == position
        and _i(row.get("id")) != element
    ]
    available_teammates = [
        row for row in teammates
        if str(row.get("status") or "a").strip().lower() == "a"
    ]
    return {
        "status": "AVAILABLE",
        "coverage": "OFFICIAL_FPL_BOOTSTRAP",
        "confidence": "DESCRIPTIVE_ONLY",
        "time_horizon": "season_to_date",
        "position": position,
        "team_id": team_id,
        "same_position_teammate_count": len(teammates),
        "same_position_available_teammate_count": len(available_teammates),
        "same_position_available_teammate_ids": sorted(
            _i(row.get("id")) for row in available_teammates
        ),
        "owner": "v12_universe_workload_rotation_intelligence.py",
        "is_descriptive_not_a_probability": True,
        "does_not_assume_teammate_presence_changes_this_players_minutes": True,
    }


def build_universe_workload_rotation_intelligence(
    *,
    bootstrap: Mapping[str, Any],
    report_slot: str,
    competitive_load_snapshot: Mapping[str, Any] | None = None,
    tactical_coverage: Mapping[str, Any] | None = None,
    selection_evidence_by_element: Mapping[int, Mapping[str, Any]] | None = None,
    rotation_news_by_element: Mapping[int, Sequence[Mapping[str, Any]]] | None = None,
    cfg: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Full-universe, read-only workload/rotation intelligence.

    Returns `{"enabled": False, "players": {}, ...}` unchanged when the
    feature flag is off -- callers should treat that as a pure no-op, same
    pattern as `v12_stageb_evidence.attach_stageb_shadow_evidence`.
    """
    cfg = dict(cfg if cfg is not None else load_config())
    if not is_enabled(cfg):
        return {
            "contract": CONTRACT,
            "enabled": False,
            "players": {},
            "player_count": 0,
            "wired_into_canonical_mean": False,
            "shadow_only": True,
        }
    elements = [
        row for row in bootstrap.get("elements") or []
        if isinstance(row, Mapping) and _i(row.get("id")) > 0
    ]
    players: dict[str, Any] = {}
    for row in elements:
        element = _i(row.get("id"))
        players[str(element)] = {
            "contract": CONTRACT,
            "player_id": element,
            "time_horizons_covered": list(TIME_HORIZONS),
            "dimensions": {
                "physical_workload": _physical_workload(element, competitive_load_snapshot),
                "tactical_rotation": _tactical_rotation(
                    _i(row.get("team")) or None, tactical_coverage,
                ),
                "fitness_injury_risk": _fitness_injury_risk(
                    element, rotation_news_by_element, report_slot,
                ),
                "starting_security": _starting_security(
                    element, selection_evidence_by_element,
                ),
                "importance_and_replacement": _importance_and_replacement(
                    element, row, bootstrap,
                ),
            },
            "governance": {
                "no_second_congestion_owner": True,
                "congestion_factor_owner": "v12_stageb_evidence.xmins_context_overlay",
                "no_fabricated_coefficients": True,
                "missing_evidence_is_unknown_not_zero": True,
                "wired_into_canonical_mean": False,
                "shadow_only": True,
            },
        }
    return {
        "contract": CONTRACT,
        "enabled": True,
        "generated_for_report_slot": str(report_slot),
        "players": players,
        "player_count": len(players),
        "dimensions_covered": list(DIMENSIONS),
        "time_horizons_covered": list(TIME_HORIZONS),
        "wired_into_canonical_mean": False,
        "shadow_only": True,
        "calibration_status": cfg.get("calibration_status", "NOT_CALIBRATED"),
    }
