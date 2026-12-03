"""BARATAYUDA V6 factual contract regressions; no live network required."""
from src.runtime_v6.domains.acquisition.adapters import (
    _accept_event_live_attempt, _attach_finalized_event_live_history,
)
from src.runtime_v6.domains.acquisition.match_facts import (
    completed_observation_eligible, fixture_status, participation, team_fixture_index,
)
from src.runtime_v6.domains.acquisition.source_native import _official_fpl

T0 = "2026-12-02T20:00:00Z"
T1 = "2026-12-02T22:00:00Z"
T2 = "2026-12-02T22:01:00Z"

def observation(value, stamp=T2, origin="CURRENT_CYCLE"):
    return {"json": value, "checked_at": stamp, "data_origin": origin, "sha256": "a"*64}

def fixture(fid=1, gw=13, **kwargs):
    return {"id": fid, "event": gw, "team_h": 1, "team_a": 2,
            "kickoff_time": T0, "started": True, "finished_provisional": True,
            "finished": False, **kwargs}

def element(pid=1, fids=(1,), **stats):
    return {"id": pid, "stats": stats, "explain": [{"fixture": f} for f in fids]}

def payload(elements, fixtures=None, team=1, origin="CURRENT_CYCLE"):
    fixtures = fixtures if fixtures is not None else [fixture()]
    event = {"id": 13, "finished": False, "data_checked": False}
    live = {"elements": elements}
    bootstrap = {"elements": [{"id": 1, "team": team, "element_type": 3}], "events": [event]}
    return {"season": "2026/27", "data": {"fixtures": observation(fixtures, T1),
             "event_live_gw13": observation(live, T2, origin)},
            "official": {"bootstrap": bootstrap, "fixtures": fixtures, "current_event_live": {"13": live}},
            "current_match_coverage": {"expected_gws": [13], "status": "GREEN"}}

def test_current_completed_match_with_explicit_missing_stats():
    out = _official_fpl(payload([element(minutes=74, starts=1, goals_scored=0)]), {})
    row, = out["record_groups"]["current_player_matches"]
    assert not out["record_groups"]["player_matches"]
    assert row["match_status"] == "FINISHED_PROVISIONAL"
    assert row["completed_match_fact_eligible"] is True
    assert row["minutes"] == 74 and row["goals"] == 0
    assert row["saves"] is None and row["substitution_out_minute"] is None
    assert row["canonical_team_id"] is None
    assert row["source_snapshot_id"].endswith("a"*64)

def test_stale_statistics_cannot_be_promoted_by_fixture_flag():
    row, = _official_fpl(payload([element(minutes=45)], origin="LAST_GOOD_CACHE"), {})["record_groups"]["current_player_matches"]
    assert row["match_status"] == "FINISHED_PROVISIONAL"
    assert row["completed_match_fact_eligible"] is False

def test_ambiguous_double_gameweek_and_transfer_fail_closed():
    out = _official_fpl(payload([element(fids=(1,2), minutes=180)], [fixture(), fixture(2)]), {})
    assert not out["record_groups"]["current_player_matches"]
    assert out["record_groups"]["ambiguous_event_aggregates"][0]["missing_data_reason"] == "AMBIGUOUS_GW_AGGREGATE"
    out = _official_fpl(payload([element(minutes=90)], team=3), {})
    row, = out["record_groups"]["unresolved_player_matches"]
    assert row["team_id"] is None and row["minutes"] == 90

def test_zero_minutes_not_confirmed_absence_and_missing_not_zero():
    assert participation(0, 0)["participation_status"] == "ZERO_MINUTES_UNCLASSIFIED"
    assert participation(0, 0)["unused_substitute"] is None
    assert participation(None, None)["participation_status"] == "UNKNOWN"

def test_conflicting_duplicate_not_published():
    out = _official_fpl(payload([element(minutes=60), element(minutes=90)]), {})
    assert not out["record_groups"]["current_player_matches"]
    assert out["record_groups"]["ambiguous_event_aggregates"][0]["missing_data_reason"] == "CONFLICTING_PLAYER_EVENT_ROWS"

def test_fixture_finality_and_future_selection():
    assert fixture_status(fixture()) == "FINISHED_PROVISIONAL"
    assert fixture_status(fixture(finished=True), {"finished": True, "data_checked": True}) == "FINAL"
    assert fixture_status(fixture(started=False, finished_provisional=False, kickoff_time=None)) == "UNKNOWN"
    rows = [{"official_fpl_fixture_id": i, "team_h": 1, "team_a": 2,
             "kickoff_time": f"2026-12-0{i}T20:00:00Z", "match_status": status}
            for i, status in [(1,"FINAL"), (2,"FINAL"), (3,"SCHEDULED"), (4,"SCHEDULED")]]
    index, = team_fixture_index(rows,[1], observed_at="2026-12-04T00:00:00Z")
    assert index["last_three_completed_fixture_ids"] == [1,2]
    assert index["next_scheduled_fixture_id"] == 4

def test_old_observation_does_not_overwrite():
    prior = observation({"elements": []}, T2)
    attempt = {"request_id": "event_live_gw13", "status": "AVAILABLE", **observation({"elements": [{"id": 1}]}, T1)}
    row, fresh = _accept_event_live_attempt({"id": "event_live_gw13"}, attempt, prior)
    assert not fresh and row["json"] == prior["json"]
    assert row["latest_attempt_status"] == "STALE_OBSERVATION_REJECTED"

def test_current_request_and_final_reconciliation():
    source = {"id": "official_fpl", "finalized_event_live_history": {"enabled": True, "current_fixture_live_enabled": True, "max_backfill_requests_per_cycle": 1}}
    class Client:
        def __init__(self): self.requests = []
        def fetch(self, source, request, previous=None):
            self.requests.append(request["id"])
            return {"request_id": request["id"], "status": "AVAILABLE", **observation({"elements": [element(minutes=90)]})}
    client = Client()
    def cycle(final):
        return {"data": {"bootstrap": observation({"events": [{"id": 13, "finished": final, "data_checked": final}, {"id": 14}]}),
                         "fixtures": observation([fixture(finished=final), fixture(2, 14, started=False, finished_provisional=False)])}}
    first = cycle(False)
    _attach_finalized_event_live_history(source, client, first, None)
    assert client.requests == ["event_live_gw13"]
    assert first["current_match_coverage"]["available_gws"] == [13]
    second = cycle(True)
    _attach_finalized_event_live_history(source, client, second, first)
    assert second["official_history"]["available_gws"] == [13]
    assert second["current_match_coverage"]["available_gws"] == []
