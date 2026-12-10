"""Integration test for BARATAYUDA V12-R Part C's wiring into the live
historical_projection.build() -> build_dynamic_matchup_vector() path.

Confirms, end-to-end through the real canonical projection builder (not a
reimplementation): with the feature flag disabled (the shipped default),
official_fixtures is accepted but produces byte-identical output to the
pre-Part-C signature (true no-op, full backward compatibility for any
existing caller omitting the new kwarg entirely). With the flag enabled
and official_fixtures supplied, the previously-always-empty
football_mechanism_interactions list on at least one fixture becomes
genuinely non-empty, proving the dormant 6.7 mechanism now actually fires
using real opponent_* signals derived from recent_team_form().
"""

from __future__ import annotations

import json

import pytest

from src.engines import v12_opponent_intelligence as oi
from src.models.historical_projection import build as build_projection


def _player(team: int = 1, position_type: int = 4) -> dict:
    return {
        "id": 1,
        "web_name": "Striker",
        "team": team,
        "element_type": position_type,  # FWD
        "now_cost": 80,
        "status": "a",
        "selected_by_percent": "20",
        "starts": 6,
        "minutes": 540,
        "chance_of_playing_next_round": 100,
        "expected_goals": 3.0,
        "expected_assists": 1.0,
        "bonus": 6,
        "saves": 0,
    }


def _bootstrap() -> dict:
    return {
        "teams": [{"id": 1, "name": "A"}, {"id": 2, "name": "B"}],
        "elements": [_player()],
    }


def _strength(recent_ga: float = 1.0) -> dict:
    return {
        "baseline": {"home_goals": 1.3, "away_goals": 1.3},
        "teams": [
            {
                "team_id": 1,
                "matches_played": 8,
                "recent": {"matches": 8, "ga": recent_ga, "gf": 1.3, "ga_home": recent_ga, "gf_home": 1.3},
            },
            {
                "team_id": 2,
                "matches_played": 8,
                "recent": {"matches": 8, "ga": 1.0, "gf": 1.3, "ga_home": 1.0, "gf_home": 1.3},
            },
        ],
        "matchups": [
            {
                "event": 5,
                "kickoff_time": "2026-09-20T12:00:00Z",
                "team_h": 1,
                "team_a": 2,
                "home_expected_goals": 1.4,
                "away_expected_goals": 1.0,
                "home_clean_sheet_probability": 0.35,
                "away_clean_sheet_probability": 0.22,
            }
        ],
    }


def _official_fixtures() -> list[dict]:
    # Team 2 (the opponent, team_a in the matchup above) conceded heavily
    # in its last 3 real finished matches relative to its own season
    # baseline (ga baseline 1.0 above), so opponent_pressure should come
    # back clearly elevated once Part C is enabled.
    return [
        {"event": 1, "kickoff_time": "2026-08-01T00:00:00Z", "finished": True, "team_h": 2, "team_a": 99, "team_h_score": 0, "team_a_score": 3},
        {"event": 2, "kickoff_time": "2026-08-08T00:00:00Z", "finished": True, "team_h": 98, "team_a": 2, "team_h_score": 4, "team_a_score": 1},
        {"event": 3, "kickoff_time": "2026-08-15T00:00:00Z", "finished": True, "team_h": 2, "team_a": 97, "team_h_score": 1, "team_a_score": 2},
    ]


def _match_rows() -> list[dict]:
    # A minimal real-shaped historical match row for the player, needed so
    # historical_projection.py's current_context/matchup-vector block (only
    # entered when match_rows is truthy) actually executes.
    return [
        {
            "player_id": 1,
            "team_id": 1,
            "gw": gw,
            "match_id": 100 + gw,
            "opponent_team_id": 2,
            "home": True,
            "starter": True,
            "minutes_played": 90,
            "status": "FINAL",
            "xg": 0.3,
        }
        for gw in (1, 2, 3)
    ]


def _build(**kwargs) -> dict:
    return build_projection(
        _bootstrap(),
        _strength(),
        planning_gw=5,
        prior_payload={"model": "prior", "season": "2025/26", "players": {}},
        horizon=15,
        player_match_rows=_match_rows(),
        **kwargs,
    )


def _interactions(projection: dict) -> list:
    player_row = projection["players"][0]
    matchup_vector = player_row.get("dynamic_matchup_vector") or {}
    return matchup_vector.get("football_mechanism_interactions", [])


def test_omitting_official_fixtures_is_fully_backward_compatible():
    # No official_fixtures kwarg at all -- exactly how every pre-Part-C
    # caller (and every other existing test in this suite) invokes build().
    out_without_kwarg = _build()
    out_with_none = _build(official_fixtures=None)
    assert json.dumps(out_without_kwarg, sort_keys=True) == json.dumps(out_with_none, sort_keys=True)
    assert _interactions(out_without_kwarg) == []


def test_shipped_default_is_enabled_and_calibrated():
    # Recalibration (second pass, BARATAYUDA V12-R Section 6.5): a
    # 30%-recent/70%-season-baseline shrinkage blend of the 3-match rate
    # beat the naive baseline on a leakage-free walk-forward backtest
    # (MAE 0.9846 vs 0.9926) -- the only one of twelve tested candidates to
    # do so. The shipped config now enables this calibrated model by
    # default; see config/intelligence/v12r_opponent_intelligence.json and
    # scripts/v12r_part_e_functional_acceptance.py for the backtest.
    assert oi.is_enabled() is True


def test_disabled_flag_is_exact_noop_even_with_fixtures_supplied(monkeypatch):
    cfg = dict(oi.load_config())
    cfg["enabled"] = False
    monkeypatch.setattr(oi, "load_config", lambda: cfg)

    out = _build(official_fixtures=_official_fixtures())
    baseline = _build()
    assert json.dumps(out, sort_keys=True) == json.dumps(baseline, sort_keys=True)
    assert _interactions(out) == []


def test_enabled_flag_activates_the_previously_dormant_mechanism(monkeypatch):
    cfg = dict(oi.load_config())
    cfg["enabled"] = True
    monkeypatch.setattr(oi, "load_config", lambda: cfg)

    out = _build(official_fixtures=_official_fixtures())
    interactions = _interactions(out)
    assert interactions, "expected a real opponent_* signal to trigger a mechanism interaction"
    assert any(row["mechanism"] == "runner_x_transition_weakness" for row in interactions)

    player_row = out["players"][0]
    matchup_vector = player_row["dynamic_matchup_vector"]
    assert matchup_vector["model"] == "DYNAMIC_POSITION_ROLE_MATCHUP_VECTOR_V1"
    channel_matchup = matchup_vector["tactical_input_evidence"]["channel_matchup"]
    assert "opponent_pressure" in channel_matchup
    assert "opponent_shot_volume" in channel_matchup
    assert "opponent_transition_weakness" in channel_matchup


def test_enabled_flag_without_official_fixtures_stays_a_noop(monkeypatch):
    # The flag alone is not enough -- a caller must also supply
    # official_fixtures. This protects every existing caller that does not
    # (yet) thread the raw fixtures list through.
    cfg = dict(oi.load_config())
    cfg["enabled"] = True
    monkeypatch.setattr(oi, "load_config", lambda: cfg)
    out = _build()
    assert _interactions(out) == []
