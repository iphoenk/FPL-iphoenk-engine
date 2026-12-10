"""BARATAYUDA V12-R Part B: universe workload/rotation intelligence tests.

Proves, not just non-regression:
- disabled by default is an exact no-op (empty players, enabled=False)
- enabled covers the full universe, not a single hardcoded player
- each of the five dimensions is separately reported, never blended
- missing evidence is explicit UNKNOWN with a reason, never a fabricated
  zero or a silently-dropped field
- fitness/injury-risk evidence generalizes to an arbitrary player id (the
  BARATAYUDA audit found this hardcoded to element 411/Haaland only in the
  live report runner's narrative overlay; this module must not repeat that)
- no second congestion-factor owner is created (double-counting guard)
"""

from src.engines.v12_universe_workload_rotation_intelligence import (
    CONTRACT,
    build_universe_workload_rotation_intelligence,
    is_enabled,
    load_config,
)


def _bootstrap():
    return {
        "elements": [
            {"id": 1, "team": 10, "element_type": 4, "status": "a"},  # FWD
            {"id": 2, "team": 10, "element_type": 4, "status": "a"},  # FWD, same team
            {"id": 3, "team": 10, "element_type": 2, "status": "i"},  # DEF, unavailable
            {"id": 4, "team": 20, "element_type": 3, "status": "a"},  # MID, other team
        ],
    }


def test_config_contract_and_default_disabled():
    cfg = load_config()
    assert cfg["contract"] == CONTRACT
    assert cfg["enabled"] is False
    assert is_enabled(cfg) is False
    assert cfg["governance"]["no_second_congestion_owner"] is True
    assert cfg["governance"]["wired_into_canonical_mean"] is False


def test_disabled_is_an_exact_no_op():
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot="2026-12-12T18:30:00+07:00",
    )
    assert result["enabled"] is False
    assert result["players"] == {}
    assert result["player_count"] == 0
    assert result["wired_into_canonical_mean"] is False


def test_enabled_covers_full_universe_not_one_hardcoded_player():
    cfg = dict(load_config())
    cfg["enabled"] = True
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot="2026-12-12T18:30:00+07:00", cfg=cfg,
    )
    assert result["enabled"] is True
    assert result["player_count"] == 4
    assert set(result["players"].keys()) == {"1", "2", "3", "4"}
    assert result["wired_into_canonical_mean"] is False
    assert result["shadow_only"] is True
    for element_id, row in result["players"].items():
        dims = row["dimensions"]
        assert set(dims.keys()) == {
            "physical_workload", "tactical_rotation", "fitness_injury_risk",
            "starting_security", "importance_and_replacement",
        }
        assert row["governance"]["no_second_congestion_owner"] is True


def test_missing_sources_report_explicit_unknown_not_fabricated_zero():
    cfg = dict(load_config())
    cfg["enabled"] = True
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot="2026-12-12T18:30:00+07:00", cfg=cfg,
        # No competitive_load_snapshot, tactical_coverage, selection_evidence,
        # or rotation_news supplied at all -- every data-dependent dimension
        # must come back UNKNOWN, never a silently-zeroed value.
    )
    row = result["players"]["1"]["dimensions"]
    assert row["physical_workload"]["status"] == "UNKNOWN"
    assert row["physical_workload"]["coverage"] == "NOT_PROVIDED"
    assert row["tactical_rotation"]["status"] == "UNKNOWN"
    assert row["fitness_injury_risk"]["status"] == "UNKNOWN"
    assert row["starting_security"]["status"] == "UNKNOWN"
    # Importance/replacement only needs bootstrap (always provided), so it
    # is genuinely available even when every other source is missing.
    assert row["importance_and_replacement"]["status"] == "AVAILABLE"


def test_physical_workload_reads_competitive_load_without_recomputing():
    cfg = dict(load_config())
    cfg["enabled"] = True
    snapshot = {
        "players": {
            "1": {
                "state": "CONGESTED", "competition_coverage": "PL_ONLY_PARTIAL",
                "confidence": "MEDIUM", "matches_in_7_days": 2,
                "matches_in_14_days": 3, "matches_in_21_days": 4,
                "rest_hours_to_next_known_pl_fixture": 60.0,
                "last_competitive_match": {"competition": "Premier League"},
            },
        },
    }
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot="2026-12-12T18:30:00+07:00", cfg=cfg,
        competitive_load_snapshot=snapshot,
    )
    workload = result["players"]["1"]["dimensions"]["physical_workload"]
    assert workload["status"] == "AVAILABLE"
    assert workload["state"] == "CONGESTED"
    assert workload["matches_in_21_days"] == 4
    assert workload["owner"] == "competitive_load.py"
    assert workload["no_automatic_rotation_penalty"] is True
    # Player 2 has no snapshot row -- UNKNOWN, not silently copied from 1.
    other = result["players"]["2"]["dimensions"]["physical_workload"]
    assert other["status"] == "UNKNOWN"


def test_tactical_rotation_is_club_level_not_per_player_fabrication():
    cfg = dict(load_config())
    cfg["enabled"] = True
    coverage = {
        "historical_gws": list(range(1, 13)),
        "clubs": [
            {
                "team_id": 10, "coach_formation_coverage": "RETROSPECTIVE_COMPLETE",
                "verified_tactical_team_fixture_count": 12,
                "finalized_official_fixture_count": 12,
            },
        ],
    }
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot="2026-12-12T18:30:00+07:00", cfg=cfg,
        tactical_coverage=coverage,
    )
    team10_player = result["players"]["1"]["dimensions"]["tactical_rotation"]
    assert team10_player["status"] == "AVAILABLE"
    assert team10_player["historical_gws"] == list(range(1, 13))
    assert team10_player["is_not_a_per_player_numeric_multiplier"] is True
    # Player 4 is on team 20, not covered by this club list -- UNKNOWN.
    team20_player = result["players"]["4"]["dimensions"]["tactical_rotation"]
    assert team20_player["status"] == "UNKNOWN"
    assert team20_player["reason"] == "TEAM_NOT_IN_SCOPED_TACTICAL_COVERAGE"


def test_fitness_injury_risk_generalizes_beyond_hardcoded_element_411():
    """The live report runner's existing rotation overlay is hardcoded to
    element 411 (Haaland). This module must validate evidence for ANY
    player id given qualifying news, proving the generalization actually
    works rather than silently special-casing one element."""
    cfg = dict(load_config())
    cfg["enabled"] = True
    as_of = "2026-12-12T18:30:00+07:00"
    rotation_news = {
        4: [{
            "source_url": "https://www.officialclub.example/news/1",
            "published_at": "2026-12-11T10:00:00+00:00",
            "observed_at": "2026-12-11T10:05:00+00:00",
            "player_id": 4,
            "quote": "The manager said he may be rested for freshness.",
            "evidence_strength": "MEDIUM",
            "source_class": "OFFICIAL",
            "event_type": "ROTATION_RISK",
        }],
    }
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot=as_of, cfg=cfg,
        rotation_news_by_element=rotation_news,
    )
    flagged = result["players"]["4"]["dimensions"]["fitness_injury_risk"]
    assert flagged["status"] == "AVAILABLE"
    assert flagged["coverage"] == "OFFICIAL_NEWS_VERIFIED"
    assert flagged["evidence"]["source_verified"] is True
    assert flagged["is_not_a_medical_diagnosis"] is True
    # A player with no news at all stays UNKNOWN -- not fabricated as fit.
    unflagged = result["players"]["1"]["dimensions"]["fitness_injury_risk"]
    assert unflagged["status"] == "UNKNOWN"
    assert unflagged["coverage"] == "NO_QUALIFYING_OFFICIAL_ROTATION_RISK_NEWS"


def test_starting_security_reuses_existing_selection_evidence_verbatim():
    cfg = dict(load_config())
    cfg["enabled"] = True
    selection_evidence = {
        1: {
            "status": "AVAILABLE", "observed_matches": 5, "start_rate": 0.8,
            "recent_start_rate": 1.0, "recent_window": 3,
            "selection_posterior": 0.83,
        },
    }
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot="2026-12-12T18:30:00+07:00", cfg=cfg,
        selection_evidence_by_element=selection_evidence,
    )
    security = result["players"]["1"]["dimensions"]["starting_security"]
    assert security["status"] == "AVAILABLE"
    assert security["season_to_date_posterior"] == 0.83
    assert security["last_three_appearances_start_rate"] == 1.0
    assert security["reused_not_recomputed"] is True
    missing = result["players"]["2"]["dimensions"]["starting_security"]
    assert missing["status"] == "UNKNOWN"


def test_importance_and_replacement_scopes_to_same_team_and_position():
    cfg = dict(load_config())
    cfg["enabled"] = True
    result = build_universe_workload_rotation_intelligence(
        bootstrap=_bootstrap(), report_slot="2026-12-12T18:30:00+07:00", cfg=cfg,
    )
    # Player 1 (team 10, FWD) has exactly one same-position teammate: player 2.
    row = result["players"]["1"]["dimensions"]["importance_and_replacement"]
    assert row["position"] == "FWD"
    assert row["team_id"] == 10
    assert row["same_position_teammate_count"] == 1
    assert row["same_position_available_teammate_ids"] == [2]
    assert row["is_descriptive_not_a_probability"] is True
    # Player 3 (team 10, DEF, status "i") has no same-position DEF teammates.
    lone_defender = result["players"]["3"]["dimensions"]["importance_and_replacement"]
    assert lone_defender["same_position_teammate_count"] == 0
