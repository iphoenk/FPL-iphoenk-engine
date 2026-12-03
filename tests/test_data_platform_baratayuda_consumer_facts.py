from src.runtime_v6.domains.acquisition.match_facts import completed_player_fact_view, player_recent_fixture_index

def row(fid, minute, status="FINAL", eligible=True, pid=1):
    return {"official_element_id": pid, "official_fixture_id": fid,
            "kickoff_time": f"2026-12-0{fid}T12:00:00Z", "minutes": minute,
            "match_status": status, "completed_match_fact_eligible": eligible}

def test_actual_appearance_not_team_fixture_or_zero_minutes():
    groups = {"player_matches": [row(1,90),row(2,0),row(3,70)],
              "current_player_matches": [row(4,20,"FINISHED_PROVISIONAL"),row(5,50,"LIVE",False)]}
    index = player_recent_fixture_index(groups, {1: 7, 2: 8})
    assert index[0]["last_three_actual_appearance_fixture_ids"] == [1,3,4]
    assert index[0]["last_three_completed_observation_fixture_ids"] == [2,3,4]
    assert index[0]["last_three_zero_minute_fixture_ids"] == [2]
    assert index[0]["current_bootstrap_team_id"] == 7
    assert index[1]["appearance_history_coverage"] == "MISSING_OR_UNKNOWN"

def test_reconciliation_final_wins_and_conflicting_duplicate_fails_closed():
    groups = {"player_matches": [row(1,90),row(2,80),row(2,60)],
              "current_player_matches": [row(1,60,"FINISHED_PROVISIONAL"),row(3,80,"FINISHED_PROVISIONAL",False)]}
    view = completed_player_fact_view(groups)
    assert [(r["official_fixture_id"],r["minutes"]) for r in view] == [(1,90)]

def test_unresolved_historical_team_does_not_erase_actual_appearance():
    groups = {"unresolved_player_matches": [row(1,90)]}
    idx, = player_recent_fixture_index(groups,{1:3})
    assert idx["last_three_actual_appearance_fixture_ids"] == [1]
    assert idx["appearance_history_coverage"] == "INSUFFICIENT_APPEARANCES"


def test_final_observation_supersedes_conflicting_provisional_records():
    groups = {"current_player_matches": [row(1, 20, "FINISHED_PROVISIONAL"), row(1, 40, "FINISHED_PROVISIONAL")],
              "unresolved_player_matches": [row(1, 90)]}
    assert completed_player_fact_view(groups) == [row(1, 90)]
    groups["unresolved_player_matches"].append(row(1, 80))
    assert completed_player_fact_view(groups) == []
