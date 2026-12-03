from src.runtime_v6.domains.acquisition.espn_recent import scoreboard_events, collect_recent_competitions
from src.runtime_v6.domains.acquisition.espn_native import normalize_espn_facts

def contest():
    return {"id": "10", "date": "2026-12-02T20:00Z", "status": {"type": {"completed": True, "state": "post"}},
            "competitors": [{"homeAway": "home", "team": {"id": "1"}, "score": "2"},
                            {"homeAway": "away", "team": {"id": "2"}, "score": "0"}]}

def test_scope_and_identity_validation():
    raw = {"leagues": [{"slug": "uefa.champions"}], "events": [{"id": "10", "competitions": [contest()]}]}
    assert scoreboard_events(raw, "eng.1") == []
    assert scoreboard_events(raw, "uefa.champions")[0]["home_team_id"] == "1"

def test_non_epl_summary_preserves_missing_minutes_and_unresolved_identity():
    raw = {"header": {"id": "10", "league": {"slug": "uefa.champions"}, "competitions": [contest()]},
           "rosters": [{"homeAway": "home", "team": {"id": "1"}, "formation": "4-3-3",
                        "roster": [{"athlete": {"id": "99"}, "starter": True, "stats": [{"name": "appearances", "value": 1}]}]}]}
    groups = normalize_espn_facts({"data": {"recent_summary_uefa.champions_10": {"json": raw, "sha256": "a"*64}}})
    row, = groups["player_matches"]
    assert row["minutes"] is None and row["fpl_points"] is None
    assert row["official_element_id"] is None and row["participation_status"] == "STARTED"
    assert row["competition_id"] == "uefa.champions"

def test_shared_slots_zero_prevents_requests():
    class Client:
        def fetch(self, *args, **kwargs): raise AssertionError("budget exhausted")
    source = {"historical_tactics": {"recent_competitions": {"enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3}}}
    result = collect_recent_competitions(source, Client(), {"data": {}}, None, slots=0)
    assert result["requests_this_cycle"] == 0
    assert result["status"] == "PARTIAL"
