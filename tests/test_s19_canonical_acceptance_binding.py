import json
from pathlib import Path

from src.engines.v12_integrated_report_runner import (
    _analytics_production_acceptance,
    _s08_acceptance_from_canonical,
)
from src.engines.v12_deep_delivery import validate_s19_canonical_binding


def test_historical_coverage_rolls_forward_past_gw7_instead_of_staying_partial(tmp_path: Path):
    """Part A fix: HISTORICAL_COVERAGE in the live integrated-report runner

    previously re-derived its own check against a hardcoded
    `historical_range == "GW1-GW6"` literal, which only ever matched during
    the early-season GW7 planning window this was written for. Past GW7 it
    would always read PARTIAL regardless of real, verified coverage. It
    must now reuse the already-correct, dynamically computed
    `PLANNING_GW_HISTORY_RANGE_MISMATCH` gate (`historical_gws ==
    list(range(1, required_gw))`), so a fully verified late-season
    occurrence reads PASS.
    """
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True)
    (data_dir / "official_detail.json").write_text(json.dumps({
        "full_season_history": {
            "contract": "OFFICIAL_FULL_SEASON_PLAYER_HISTORY_V1",
            "as_of": {"planning_gw": 16, "historical_gws": list(range(1, 16))},
            "universe": {"expected_players": 667, "covered_players": 667},
            "coverage_gate": {
                "status": "PASS",
                "fixture_identity_status": "PASS",
                "all_historical_gws_finalized": True,
            },
        }
    }), encoding="utf-8")
    _, acceptance = _analytics_production_acceptance(
        runtime_data_root=tmp_path,
        official={},
        rows=[],
        captain_surface={"decision_state": "PREPARE", "captain_frontier": []},
        target_planning_gw=16,
    )
    assert acceptance["p_start"]["acceptance_layers"]["HISTORICAL_COVERAGE"] == "PASS"


def test_historical_coverage_still_rejects_genuinely_unfinalized_late_season_history(tmp_path: Path):
    """The rolled-forward fix must not become a blanket PASS: genuinely

    unfinalized or mismatched late-season coverage must still read PARTIAL.
    """
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True)
    (data_dir / "official_detail.json").write_text(json.dumps({
        "full_season_history": {
            "contract": "OFFICIAL_FULL_SEASON_PLAYER_HISTORY_V1",
            "as_of": {"planning_gw": 16, "historical_gws": list(range(1, 16))},
            "universe": {"expected_players": 650, "covered_players": 667},
            "coverage_gate": {
                "status": "PARTIAL",
                "fixture_identity_status": "PASS",
                "all_historical_gws_finalized": False,
            },
        }
    }), encoding="utf-8")
    _, acceptance = _analytics_production_acceptance(
        runtime_data_root=tmp_path,
        official={},
        rows=[],
        captain_surface={"decision_state": "PREPARE", "captain_frontier": []},
        target_planning_gw=16,
    )
    assert acceptance["p_start"]["acceptance_layers"]["HISTORICAL_COVERAGE"] == "PARTIAL"


def test_s08_acceptance_is_bound_to_the_canonical_frontier_object(tmp_path: Path):
    frontier = [
        {"element_id": 11, "player": "Haaland"},
        {"element_id": 12, "player": "De Cuyper"},
    ]
    _, acceptance = _analytics_production_acceptance(
        runtime_data_root=tmp_path,
        official={},
        rows=[],
        captain_surface={
            "decision_state": "LOCK",
            "captain_frontier": frontier,
            "s08_acceptance": {
                "evidence_status": "PASS",
                "decision_state": "LOCK",
                "frontier_count": 2,
                "frontier_source": "S08_CANONICAL_CAPTAIN_FRONTIER",
                "canonical_binding": True,
            },
        },
    )
    actual = acceptance["s08_captain"]
    assert actual["evidence_status"] == "PASS"
    assert actual["decision_state"] == "LOCK"
    assert actual["frontier_count"] == 2
    assert actual["frontier_source"] == "S08_CANONICAL_CAPTAIN_FRONTIER"
    assert actual["canonical_binding"] is True


def test_missing_canonical_frontier_is_partial_not_text_based_pass(tmp_path: Path):
    _, acceptance = _analytics_production_acceptance(
        runtime_data_root=tmp_path,
        official={},
        rows=[],
        captain_surface={
            "decision_state": "LOCK",
            "captain_frontier": [],
            "rendered_text": "frontier CLOSE Haaland De Cuyper",
        },
    )
    assert acceptance["s08_captain"]["evidence_status"] == "PARTIAL"
    assert acceptance["s08_captain"]["frontier_count"] == 0
    assert acceptance["s08_captain"]["canonical_binding"] is False


def test_s08_acceptance_is_rebuilt_from_rendered_canonical_content():
    actual = _s08_acceptance_from_canonical({
        "decision_state": "LOCK",
        "captain_frontier": [
            {"element_id": 11, "player": "Haaland"},
            {"element_id": 12, "player": "De Cuyper"},
        ],
        "s08_acceptance": {
            "evidence_status": "PARTIAL",
            "frontier_count": 0,
            "canonical_binding": False,
        },
    })
    assert actual == {
        "evidence_status": "PASS",
        "decision_state": "LOCK",
        "frontier_count": 2,
        "frontier_source": "S08_CANONICAL_CAPTAIN_FRONTIER",
        "canonical_binding": True,
    }


def _valid_sections():
    frontier = [{"element_id": 11}, {"element_id": 12}]
    s08 = {
        "decision_state": "LOCK",
        "captain": {"element_id": 11},
        "vice_captain": {"element_id": 12},
        "captain_frontier": frontier,
    }
    s19 = {
        "final_judgement": {
            "captain_state": "LOCK",
            "final_captain": {"element_id": 11},
            "vice": {"element_id": 12},
            "captain_frontier": frontier,
            "consumed_sections": ["S08", "S15B"],
        }
    }
    return s08, s19, frontier


def test_s19_cvc_and_frontier_are_pass_when_all_bindings_match():
    s08, s19, _ = _valid_sections()
    assert validate_s19_canonical_binding(
        s06={"captain": {"element_id": 11}, "vice_captain": {"element_id": 12}, "starting_xi": [11, 12]},
        s08=s08,
        s15b={},
        s19=s19,
        s08_acceptance={
            "evidence_status": "PASS",
            "decision_state": "LOCK",
            "frontier_count": 2,
            "frontier_source": "S08_CANONICAL_CAPTAIN_FRONTIER",
            "canonical_binding": True,
        },
    ) == []


def test_s19_fails_closed_on_cvc_mismatch_and_missing_consumers():
    s08, s19, _ = _valid_sections()
    s19["final_judgement"]["vice"] = {"element_id": 11}
    s19["final_judgement"]["consumed_sections"] = ["S08"]
    failures = validate_s19_canonical_binding(
        s06={"captain": {"element_id": 99}, "vice_captain": {"element_id": 12}, "starting_xi": [11, 12]},
        s08=s08,
        s15b={},
        s19=s19,
        s08_acceptance={"evidence_status": "PARTIAL", "frontier_count": 0, "canonical_binding": False},
    )
    assert "S19_S06_S08_CVC_MISMATCH" in failures
    assert "S19_S08_FINAL_CVC_MISMATCH" in failures
    assert "S19_REQUIRED_CONSUMERS_MISSING" in failures
    assert "S19_S08_ACCEPTANCE_BINDING_NOT_PASS" in failures


def test_s19_prepare_cannot_be_marked_executable():
    s08, s19, frontier = _valid_sections()
    s08["decision_state"] = "PREPARE"
    s19["final_judgement"]["captain_state"] = "PREPARE"
    s19["final_judgement"]["recommendation_status"] = "EXECUTABLE_LOCK"
    failures = validate_s19_canonical_binding(
        s06={"captain": {"element_id": 11}, "vice_captain": {"element_id": 12}, "starting_xi": [11, 12]},
        s08=s08,
        s15b={},
        s19=s19,
        s08_acceptance={
            "evidence_status": "PASS", "decision_state": "PREPARE",
            "frontier_count": len(frontier), "frontier_source": "S08_CANONICAL_CAPTAIN_FRONTIER",
            "canonical_binding": True,
        },
        rendered_text="CAPTAIN NOT FINAL",
    )
    assert "S19_PREPARE_MARKED_EXECUTABLE" in failures
