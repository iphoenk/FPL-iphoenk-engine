from __future__ import annotations

import json

import pytest

from src.engines import v12_opponent_intelligence as oi


def _cfg(enabled: bool) -> dict:
    cfg = oi.load_config()
    cfg = dict(cfg)
    cfg["enabled"] = enabled
    return cfg


def _fixtures(team_id: int, *, finished_results, upcoming: bool = True) -> list[dict]:
    """Build a minimal fixtures list: N finished matches for team_id (each
    as (kickoff_iso, gf, ga, is_home)), optionally plus one unplayed future
    fixture so the list resembles a real official fixtures payload.
    """
    rows = []
    for idx, (kickoff, gf, ga, home) in enumerate(finished_results):
        if home:
            rows.append(
                {
                    "event": idx + 1,
                    "kickoff_time": kickoff,
                    "finished": True,
                    "team_h": team_id,
                    "team_a": 999,
                    "team_h_score": gf,
                    "team_a_score": ga,
                }
            )
        else:
            rows.append(
                {
                    "event": idx + 1,
                    "kickoff_time": kickoff,
                    "finished": True,
                    "team_h": 999,
                    "team_a": team_id,
                    "team_h_score": ga,
                    "team_a_score": gf,
                }
            )
    if upcoming:
        rows.append(
            {
                "event": len(rows) + 1,
                "kickoff_time": "2099-01-01T00:00:00Z",
                "finished": False,
                "team_h": team_id,
                "team_a": 998,
            }
        )
    return rows


def _strength_payload(team_id: int, *, recent: dict) -> dict:
    return {
        "teams": [
            {
                "team_id": team_id,
                "recent": recent,
            }
        ]
    }


def test_disabled_is_exact_noop_for_context_augmentation():
    cfg = _cfg(False)
    base_context = {"formation": "4-3-3", "venue": "HOME"}
    out = oi.attach_opponent_context_keys(
        base_context,
        fixtures=_fixtures(5, finished_results=[("2026-01-01T00:00:00Z", 3, 0, True)]),
        team_strength_payload=_strength_payload(5, recent={"matches": 1, "ga": 0.0, "gf": 3.0, "ga_home": 0.0, "gf_home": 3.0}),
        opponent_team_id=5,
        cfg=cfg,
    )
    assert out == base_context
    assert out is not base_context  # additive copy, never mutates input
    for key in oi.COMPUTABLE_KEYS:
        assert key not in out


def test_enabled_computes_bounded_signals_from_real_recent_results():
    cfg = _cfg(True)
    # Opponent conceded heavily in their last 3 real matches relative to
    # their own season baseline (ga baseline 1.0, recent ga 3.0) -> pressure
    # signal should sit clearly above the 0.5 "at baseline" midpoint.
    fixtures = _fixtures(
        7,
        finished_results=[
            ("2026-01-01T00:00:00Z", 1, 3, True),
            ("2026-01-08T00:00:00Z", 0, 4, False),
            ("2026-01-15T00:00:00Z", 2, 2, True),
        ],
    )
    strength_payload = _strength_payload(
        7,
        recent={
            "matches": 8,
            "ga": 1.0,
            "gf": 1.2,
            "ga_home": 1.0,
            "gf_home": 1.2,
            "ga_away": 1.0,
            "gf_away": 1.2,
        },
    )
    vulnerability = oi.build_opponent_vulnerability_context(
        fixtures=fixtures,
        team_strength_payload=strength_payload,
        opponent_team_id=7,
        cfg=cfg,
    )
    assert vulnerability["_evidence"]["status"] == "AVAILABLE"
    assert vulnerability["_evidence"]["window_matches_available"] == 3
    assert vulnerability["opponent_pressure"] is not None
    assert 0.0 <= vulnerability["opponent_pressure"] <= 1.0
    assert vulnerability["opponent_pressure"] > 0.5  # conceding more than baseline
    assert 0.0 <= vulnerability["opponent_shot_volume"] <= 1.0
    assert 0.0 <= vulnerability["opponent_transition_weakness"] <= 1.0


def test_unavailable_zone_level_keys_are_explicit_not_fabricated():
    cfg = _cfg(True)
    fixtures = _fixtures(3, finished_results=[("2026-01-01T00:00:00Z", 1, 1, True)])
    strength_payload = _strength_payload(3, recent={"matches": 1, "ga": 1.0, "gf": 1.0, "ga_home": 1.0, "gf_home": 1.0})
    vulnerability = oi.build_opponent_vulnerability_context(
        fixtures=fixtures,
        team_strength_payload=strength_payload,
        opponent_team_id=3,
        cfg=cfg,
    )
    for key in oi.NOT_AVAILABLE_KEYS:
        assert vulnerability[key] is None
        assert vulnerability["_unavailable_reasons"][key] == oi.NOT_AVAILABLE_REASON


def test_no_recent_fixtures_returns_unknown_not_fabricated():
    cfg = _cfg(True)
    vulnerability = oi.build_opponent_vulnerability_context(
        fixtures=[],
        team_strength_payload=_strength_payload(11, recent={"matches": 0}),
        opponent_team_id=11,
        cfg=cfg,
    )
    assert vulnerability["_evidence"]["status"] == "UNKNOWN"
    for key in oi.COMPUTABLE_KEYS:
        assert vulnerability[key] is None


def test_missing_baseline_row_returns_unknown_not_fabricated():
    cfg = _cfg(True)
    vulnerability = oi.build_opponent_vulnerability_context(
        fixtures=_fixtures(42, finished_results=[("2026-01-01T00:00:00Z", 1, 1, True)]),
        team_strength_payload={"teams": []},
        opponent_team_id=42,
        cfg=cfg,
    )
    assert vulnerability["_evidence"]["status"] == "UNKNOWN"
    assert "no team_strength baseline row" in vulnerability["_evidence"]["reason"]


def test_enabled_context_augmentation_adds_only_additive_keys():
    cfg = _cfg(True)
    base_context = {"formation": "4-3-3", "venue": "HOME"}
    fixtures = _fixtures(
        9,
        finished_results=[
            ("2026-01-01T00:00:00Z", 2, 1, True),
            ("2026-01-08T00:00:00Z", 1, 1, False),
            ("2026-01-15T00:00:00Z", 3, 0, True),
        ],
    )
    strength_payload = _strength_payload(
        9,
        recent={"matches": 8, "ga": 1.1, "gf": 1.3, "ga_home": 1.1, "gf_home": 1.3, "ga_away": 1.1, "gf_away": 1.3},
    )
    out = oi.attach_opponent_context_keys(
        base_context,
        fixtures=fixtures,
        team_strength_payload=strength_payload,
        opponent_team_id=9,
        cfg=cfg,
    )
    # Original keys preserved untouched.
    assert out["formation"] == "4-3-3"
    assert out["venue"] == "HOME"
    for key in oi.COMPUTABLE_KEYS:
        assert key in out
        assert out[key] is not None
    assert "opponent_intelligence_evidence" in out
    assert "opponent_intelligence_unavailable" in out
    assert set(out["opponent_intelligence_unavailable"]) == set(oi.NOT_AVAILABLE_KEYS)


def test_config_contract_and_calibrated_enabled_state():
    cfg = oi.load_config()
    assert cfg["contract"] == oi.CONTRACT
    # Recalibration (second pass): a 30%-recent/70%-season-baseline
    # shrinkage blend of the 3-match rate beat the naive baseline on a
    # leakage-free walk-forward backtest (MAE 0.9846 vs 0.9926) -- the only
    # one of twelve tested candidates to do so. See config note and
    # scripts/v12r_part_e_functional_acceptance.py for the backtest.
    assert cfg["enabled"] is True
    assert cfg["calibration_status"] == "CALIBRATED_V2_SHRINKAGE"
    assert oi.is_enabled() is True


def test_shrinkage_constants_match_backtest_selected_values():
    assert oi.CALIBRATED_SHRINKAGE_WINDOW == 3
    assert oi.CALIBRATED_SHRINKAGE_RECENT_WEIGHT == pytest.approx(0.3)


def test_shrunk_rate_blends_recent_toward_season_baseline():
    # 30% recent / 70% baseline, exactly: recent=3.0, baseline=1.0 -> 1.6
    assert oi._shrunk_rate(3.0, 1.0) == pytest.approx(1.6)
    # recent == baseline -> blend is a no-op
    assert oi._shrunk_rate(1.2, 1.2) == pytest.approx(1.2)


def test_config_file_is_valid_json_on_disk():
    payload = json.loads(oi.CONFIG_PATH.read_text(encoding="utf-8"))
    assert payload["contract"] == "V12R_OPPONENT_INTELLIGENCE_V1"


def test_recent_team_form_public_wrapper_matches_internal_aggregator():
    from src.models import team_strength as ts

    fixtures = _fixtures(
        21,
        finished_results=[
            ("2026-01-01T00:00:00Z", 2, 0, True),
            ("2026-01-08T00:00:00Z", 1, 1, False),
        ],
    )
    direct = ts._team_recent(fixtures, 21, 3)
    wrapped = ts.recent_team_form(fixtures, 21, 3)
    assert direct == wrapped
