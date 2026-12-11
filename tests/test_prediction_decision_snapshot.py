"""Regression tests for src.engines.prediction_decision_snapshot.

Root cause under test: of ~12 real gameweek deadlines that have passed
since this module's capture command was wired into the "reporting"
service batch (config/v3_service_registry.json), exactly one (GW3) ever
produced a persisted snapshot in data/decision_validation_snapshots.json
on the real `runtime-data` branch. module_batch_runner.run_batch() only
catches SystemExit -- any other uncaught exception from a batch command
aborts the entire batch, and "reporting" is marked critical in the
service registry. _persisted_comparator() raises a bare RuntimeError
whenever dss_watchlist.json's owned_challenger_decision is missing,
wrong-contract, or not yet publication-validated -- exactly the state it
is plausibly in during much of the narrow predeadline window these
captures must happen in. These tests confirm run() now degrades
gracefully (returns a status dict, never raises) in both failure modes
this fixes, and still behaves exactly as before on the happy path.
"""
from __future__ import annotations

import json

import pytest

from src.engines import prediction_decision_snapshot as pds


def _write(path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _patch_data(monkeypatch, tmp_path):
    monkeypatch.setattr(pds, "DATA", tmp_path)
    monkeypatch.setattr(pds, "OUT", tmp_path / "decision_validation_snapshots.json")
    return tmp_path


def _valid_comparator() -> dict:
    return {
        "owned_challenger_decision": {
            "contract": "OWNED_CHALLENGER_DECISION_V3",
            "capability_status": "ACTIVE",
            "publication_validation": {"status": "PASS"},
            "decision": {"state": "REVIEW", "execution_authorized": False},
            "top_comparisons": [],
        }
    }


def _latest_lineup_team(deadline_iso: str, planning_gw: int = 3):
    latest = {"phase": {"planning_gw": planning_gw, "deadline_time": deadline_iso}}
    lineup = {
        "planning_gw": planning_gw,
        "starting_xi": [{"element": 1, "position": "GK"}],
        "captain": {"element": 1},
        "vice_captain": {"element": 2},
        "captain_safe_pool": [{"element": 1}],
        "bench": {"gk": {"element": 3}, "order": [{"element": 4}]},
    }
    team = {"team_value_ledger": [{"element": 1, "position": "GK"}, {"element": 2, "position": "DEF"}]}
    return latest, lineup, team


def test_no_predeadline_window_is_a_clean_noop(monkeypatch, tmp_path):
    _patch_data(monkeypatch, tmp_path)
    latest, lineup, team = _latest_lineup_team("2020-01-01T00:00:00Z")  # long past
    _write(tmp_path / "latest.json", latest)
    _write(tmp_path / "lineup_decision.json", lineup)
    _write(tmp_path / "team.json", team)

    out = pds.run()
    assert out == {"status": "NO_PREDEADLINE_CAPTURE", "planning_gw": 3}
    assert json.loads((tmp_path / "decision_validation_snapshots.json").read_text())["records"] == {}


def test_comparator_unavailable_degrades_gracefully_not_raises(monkeypatch, tmp_path):
    _patch_data(monkeypatch, tmp_path)
    latest, lineup, team = _latest_lineup_team("2099-01-01T00:00:00Z")  # future -> predeadline
    _write(tmp_path / "latest.json", latest)
    _write(tmp_path / "lineup_decision.json", lineup)
    _write(tmp_path / "team.json", team)
    _write(tmp_path / "dss_watchlist.json", {"owned_challenger_decision": {}})  # wrong/missing contract

    out = pds.run()  # must not raise
    assert out["status"] == "CAPTURE_SKIPPED_COMPARATOR_UNAVAILABLE"
    assert out["planning_gw"] == 3
    assert "reason" in out
    # File still written, no record persisted for this failed attempt.
    on_disk = json.loads((tmp_path / "decision_validation_snapshots.json").read_text())
    assert on_disk["records"] == {}


def test_comparator_not_publication_validated_degrades_gracefully(monkeypatch, tmp_path):
    _patch_data(monkeypatch, tmp_path)
    latest, lineup, team = _latest_lineup_team("2099-01-01T00:00:00Z")
    _write(tmp_path / "latest.json", latest)
    _write(tmp_path / "lineup_decision.json", lineup)
    _write(tmp_path / "team.json", team)
    unvalidated = _valid_comparator()
    unvalidated["owned_challenger_decision"]["publication_validation"]["status"] = "PENDING"
    _write(tmp_path / "dss_watchlist.json", unvalidated)

    out = pds.run()
    assert out["status"] == "CAPTURE_SKIPPED_COMPARATOR_UNAVAILABLE"
    assert "unvalidated" in out["reason"]


def test_happy_path_still_captures_exactly_as_before(monkeypatch, tmp_path):
    _patch_data(monkeypatch, tmp_path)
    latest, lineup, team = _latest_lineup_team("2099-01-01T00:00:00Z")
    _write(tmp_path / "latest.json", latest)
    _write(tmp_path / "lineup_decision.json", lineup)
    _write(tmp_path / "team.json", team)
    _write(tmp_path / "dss_watchlist.json", _valid_comparator())

    out = pds.run()
    assert out["status"] == "PREDEADLINE_CAPTURED"
    assert out["planning_gw"] == 3
    assert out["xi"] == 1
    assert out["owned"] == 2
    assert out["vice_captured"] is True

    on_disk = json.loads((tmp_path / "decision_validation_snapshots.json").read_text())
    record = on_disk["records"]["3"]
    assert record["status"] == "PREDEADLINE_CAPTURED"
    assert record["lineup"]["captain"] == 1
    assert record["lineup"]["vice_captain"] == 2
    assert record["comparator"]["contract"] == "OWNED_CHALLENGER_DECISION_V3"


def test_malformed_lineup_input_degrades_gracefully_not_raises(monkeypatch, tmp_path):
    _patch_data(monkeypatch, tmp_path)
    latest, _, team = _latest_lineup_team("2099-01-01T00:00:00Z")
    _write(tmp_path / "latest.json", latest)
    # lineup_decision.json has the wrong shape entirely (e.g. a list where a
    # dict is expected) -- simulates a genuinely malformed upstream artifact.
    _write(tmp_path / "lineup_decision.json", {"bench": {"gk": "not-a-dict"}})
    _write(tmp_path / "team.json", team)
    _write(tmp_path / "dss_watchlist.json", _valid_comparator())

    out = pds.run()  # must not raise even on malformed shape
    assert out["status"] == "CAPTURE_SKIPPED_MALFORMED_INPUT"
    assert out["planning_gw"] == 3
    assert "reason" in out
