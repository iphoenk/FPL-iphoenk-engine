from datetime import datetime, timedelta, timezone

from src.engines.competitive_load import _counts, _state, load_config


def test_competitive_load_state_contract_is_exact():
    assert load_config()["states"] == ["RESTED", "NORMAL", "CONGESTED", "HIGH_ROTATION_RISK", "UNKNOWN"]


def test_unknown_when_rest_window_is_not_verified():
    assert _state(None, 90, 0, 1, 1) == "UNKNOWN"


def test_heavy_minutes_short_rest_is_high_rotation_risk():
    assert _state(60, 90, 0, 1, 2) == "HIGH_ROTATION_RISK"


def test_extra_time_short_turnaround_is_high_rotation_risk():
    assert _state(90, 120, 30, 1, 2) == "HIGH_ROTATION_RISK"


def test_dense_schedule_is_congested_without_blanket_high_risk():
    assert _state(96, 70, 0, 2, 3) == "CONGESTED"


def test_long_rest_is_rested():
    assert _state(168, 90, 0, 1, 2) == "RESTED"


def test_counts_adds_21_day_workload_window_without_breaking_7_and_14():
    """Part B asks for explicit 7/14/21-day physical-workload windows,
    distinct from the 6-GW tactical window and season-to-date. The 21-day
    count must be additive: a fixture 18 days old counts toward 21 days but
    not 14, while the existing 7/14-day counts stay exactly as before."""
    anchor = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)

    def _fixture(days_ago: float) -> dict:
        return {"kickoff_time": (anchor - timedelta(days=days_ago)).isoformat()}

    fixtures = [_fixture(3), _fixture(10), _fixture(18), _fixture(40)]
    seven, fourteen, twenty_one = _counts(fixtures, anchor)
    assert seven == 1
    assert fourteen == 2
    assert twenty_one == 3

    # No anchor: every count stays 0, not a fabricated default.
    assert _counts(fixtures, None) == (0, 0, 0)


def test_governance_forbids_direct_prediction_mutation():
    governance = load_config()["governance"]
    assert governance["no_blanket_fatigue_penalty"] is True
    assert governance["direct_xpts_mutation_forbidden"] is True
    assert governance["direct_xmins_mutation_forbidden_until_calibrated"] is True
    assert governance["coach_rotation_tendency_must_not_be_inferred_without_evidence"] is True
    assert governance["travel_distance_must_not_be_invented"] is True
