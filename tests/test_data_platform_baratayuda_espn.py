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

def test_failed_scope_not_fabricated_or_retried_same_day():
    from datetime import datetime, timezone
    class Client:
        def __init__(self): self.calls = 0
        def fetch(self, source, request):
            self.calls += 1
            return {"status": "UNAVAILABLE", "http_status": 403}
    source = {"historical_tactics": {"recent_competitions": {"enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3}}}
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    client = Client()
    first = {"data": {}}
    first["recent_competition_coverage"] = collect_recent_competitions(source, client, first, None, slots=3, now=now)
    assert not first["data"] and client.calls == 1
    second = {"data": {}}
    collect_recent_competitions(source, client, second, first, slots=3, now=now)
    assert client.calls == 1

def test_scoreboard_only_not_a_player_appearance():
    raw = {"leagues": [{"slug": "eng.1"}], "events": [{"id": "10", "competitions": [contest()]}]}
    groups = normalize_espn_facts({"data": {"scoreboard": {"json": raw}}})
    assert groups["fixtures"][0]["match_status"] == "FINAL"
    assert groups["fixtures"][0]["missing_data_reason"] == "MATCH_SUMMARY_NOT_OBSERVED"
    assert not groups["player_matches"]


def test_range_http_400_uses_bounded_single_day_without_claiming_window():
    from datetime import datetime, timezone
    class Client:
        def __init__(self): self.urls = []
        def fetch(self, source, request):
            self.urls.append(request["url"])
            if len(self.urls) == 1:
                return {"status": "UNAVAILABLE", "http_status": 400}
            return {"status": "AVAILABLE", "http_status": 200, "sha256": "a"*64,
                    "json": {"leagues": [{"slug": "eng.1"}], "events": []}}
    source = {"historical_tactics": {"recent_competitions": {"enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3}}}
    client = Client()
    result = collect_recent_competitions(source, client, {"data": {}}, None, slots=2, now=datetime(2026,12,3,tzinfo=timezone.utc))
    assert result["requests_this_cycle"] == 2
    assert client.urls[1].endswith("scoreboard?dates=20261203")
    assert result["scope"]["eng.1"]["window_start"] == "2026-12-03"
    assert result["scope"]["eng.1"]["requested_window_complete"] is False
    client = Client()
    result = collect_recent_competitions(source, client, {"data": {}}, None, slots=1, now=datetime(2026,12,3,tzinfo=timezone.utc))
    assert result["requests_this_cycle"] == 1


def test_valid_completed_recent_summary_retained_outside_discovery_window():
    class Client:
        def fetch(self, *args, **kwargs): raise AssertionError("budget exhausted")
    raw = {"header": {"id": "10", "league": {"slug": "uefa.champions"}, "competitions": [contest()]}}
    key = "recent_summary_uefa.champions_10"
    previous = {"data": {key: {"status": "AVAILABLE", "sha256": "a"*64, "json": raw, "checked_at": "2026-12-02T22:00Z"},
                         "recent_summary_uefa.champions_11": {"status": "AVAILABLE", "sha256": "b"*64, "json": raw}}}
    payload = {"data": {}}
    source = {"historical_tactics": {"recent_competitions": {"enabled": True, "slugs": ["uefa.champions"], "max_requests_per_cycle": 3}}}
    collect_recent_competitions(source, Client(), payload, previous, slots=0)
    assert list(payload["data"]) == [key]
    assert payload["data"][key]["checked_at"] == "2026-12-02T22:00Z"
    assert payload["data"][key]["data_origin"] == "RECENT_ESPN_CACHE"


def test_range_400_scans_earlier_days_without_claiming_full_window():
    from datetime import datetime, timezone

    class Client:
        def __init__(self): self.urls = []
        def fetch(self, source, request):
            self.urls.append(request["url"])
            if "-" in request["url"].split("dates=")[-1]:
                return {"status": "UNAVAILABLE", "http_status": 400}
            event = {"id": "10", "competitions": [contest()]}
            return {"status": "AVAILABLE", "http_status": 200, "sha256": "a"*64,
                    "checked_at": "2026-12-03T00:00:00Z",
                    "json": {"leagues": [{"slug": "eng.1"}], "events": [event]}}

    source = {"historical_tactics": {"recent_competitions": {
        "enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3, "lookback_days": 2}}}
    client = Client()
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    first = {"data": {}}
    first["recent_competition_coverage"] = collect_recent_competitions(
        source, client, first, None, slots=2, now=now)
    assert len(client.urls) == 2
    assert first["recent_competition_coverage"]["scope"]["eng.1"]["requested_window_complete"] is False
    second = {"data": {}}
    second["recent_competition_coverage"] = collect_recent_competitions(
        source, client, second, first, slots=1, now=now)
    assert client.urls[-1].endswith("scoreboard?dates=20261202")
    assert second["recent_competition_coverage"]["requests_this_cycle"] == 1
    assert second["recent_competition_coverage"]["scope"]["eng.1"]["observed_day_count"] == 2
    assert len(normalize_espn_facts(second)["fixtures"]) == 1  # same event in both days is deduplicated
    third = {"data": {}}
    third["recent_competition_coverage"] = collect_recent_competitions(
        source, client, third, second, slots=1, now=now)
    assert client.urls[-1].endswith("scoreboard?dates=20261201")
    assert third["recent_competition_coverage"]["scope"]["eng.1"]["requested_window_complete"] is True
    assert third["recent_competition_coverage"]["requests_this_cycle"] == 1


def test_cached_same_day_scoreboard_does_not_claim_freshness():
    from datetime import datetime, timezone

    class Client:
        def fetch(self, *args, **kwargs): raise AssertionError("budget exhausted")

    source = {"historical_tactics": {"recent_competitions": {
        "enabled": True, "slugs": ["eng.1"], "lookback_days": 1, "max_requests_per_cycle": 3}}}
    prior = {"status": "AVAILABLE", "sha256": "a"*64, "checked_at": "2026-12-03T00:00:00Z",
             "json": {"leagues": [{"slug": "eng.1"}], "events": []},
             "window_start": "2026-12-03", "window_end": "2026-12-03"}
    previous = {"data": {"recent_scoreboard_eng.1_20261203": prior},
                "recent_competition_coverage": {"attempted_dates": {"eng.1": ["2026-12-03"]}}}
    result = collect_recent_competitions(source, Client(), {"data": {}}, previous, slots=0,
                                         now=datetime(2026, 12, 3, 14, tzinfo=timezone.utc))
    assert result["scope"]["eng.1"]["freshness"] == "STALE_OR_MISSING"
    assert result["scope"]["eng.1"]["requested_window_complete"] is False


def test_empty_daily_scoreboards_use_remaining_existing_budget():
    from datetime import datetime, timezone

    class Client:
        def __init__(self): self.urls = []
        def fetch(self, source, request):
            self.urls.append(request["url"])
            if "-" in request["url"].split("dates=")[-1]:
                return {"status": "UNAVAILABLE", "http_status": 400}
            return {"status": "AVAILABLE", "http_status": 200, "sha256": "a"*64,
                    "checked_at": "2026-12-03T14:00:00Z",
                    "json": {"leagues": [{"slug": "eng.1"}], "events": []}}

    source = {"historical_tactics": {"recent_competitions": {
        "enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3, "lookback_days": 2}}}
    client = Client()
    result = collect_recent_competitions(source, client, {"data": {}}, None, slots=3,
                                         now=datetime(2026, 12, 3, 14, tzinfo=timezone.utc))
    assert result["requests_this_cycle"] == 3
    assert client.urls[-1].endswith("scoreboard?dates=20261202")
    assert result["scope"]["eng.1"]["observed_day_count"] == 2
    assert result["scope"]["eng.1"]["requested_window_complete"] is False


def test_completed_event_keeps_remaining_slot_for_summary():
    from datetime import datetime, timezone

    class Client:
        def __init__(self): self.urls = []
        def fetch(self, source, request):
            self.urls.append(request["url"])
            if "summary?" in request["url"]:
                return {"status": "AVAILABLE", "http_status": 200, "sha256": "a"*64,
                        "json": {"header": {"id": "10", "league": {"slug": "eng.1"},
                                             "competitions": [contest()]}}}
            if "-" in request["url"].split("dates=")[-1]:
                return {"status": "UNAVAILABLE", "http_status": 400}
            return {"status": "AVAILABLE", "http_status": 200, "sha256": "a"*64,
                    "json": {"leagues": [{"slug": "eng.1"}],
                             "events": [{"id": "10", "competitions": [contest()]}]}}

    source = {"historical_tactics": {"recent_competitions": {
        "enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3, "lookback_days": 2}}}
    client = Client()
    payload = {"data": {}}
    result = collect_recent_competitions(source, client, payload, None, slots=3,
                                         now=datetime(2026, 12, 3, 14, tzinfo=timezone.utc))
    assert result["requests_this_cycle"] == 3
    assert client.urls[-1].endswith("summary?event=10")
    assert result["scope"]["eng.1"]["summary_count"] == 1


def test_response_checked_seconds_after_cycle_start_is_fresh():
    from datetime import datetime, timezone

    class Client:
        def fetch(self, source, request):
            return {"status": "AVAILABLE", "http_status": 200, "sha256": "a"*64,
                    "checked_at": "2026-12-03T14:00:07Z",
                    "json": {"leagues": [{"slug": "eng.1"}], "events": []}}

    source = {"historical_tactics": {"recent_competitions": {
        "enabled": True, "slugs": ["eng.1"], "lookback_days": 1, "max_requests_per_cycle": 3}}}
    result = collect_recent_competitions(source, Client(), {"data": {}}, None, slots=1,
                                         now=datetime(2026, 12, 3, 14, tzinfo=timezone.utc))
    assert result["scope"]["eng.1"]["freshness"] == "CURRENT_DAY"


def test_stale_same_day_scoreboard_refreshes_and_discovers_completed_match():
    from datetime import datetime, timezone

    class Client:
        def __init__(self): self.urls = []
        def fetch(self, source, request):
            self.urls.append(request["url"])
            if "summary?" in request["url"]:
                return {"status": "AVAILABLE", "http_status": 200, "sha256": "b" * 64,
                        "json": {"header": {"id": "10", "league": {"slug": "eng.1"},
                                            "competitions": [contest()]}}}
            return {"status": "AVAILABLE", "http_status": 200, "sha256": "a" * 64,
                    "checked_at": "2026-12-03T14:00:00Z",
                    "json": {"leagues": [{"slug": "eng.1"}],
                             "events": [{"id": "10", "competitions": [contest()]}]}}

    source = {"historical_tactics": {"recent_competitions": {
        "enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3, "lookback_days": 1}}}
    prior = {"status": "AVAILABLE", "sha256": "a" * 64,
             "checked_at": "2026-12-03T00:00:00Z", "window_start": "2026-12-03",
             "window_end": "2026-12-03", "json": {"leagues": [{"slug": "eng.1"}], "events": []}}
    previous = {"data": {"recent_scoreboard_eng.1_20261203": prior},
                "recent_competition_coverage": {"attempted_dates": {"eng.1": ["2026-12-03"]},
                                                "range_probe_days": {"eng.1": "2026-12-03"}}}
    client = Client()
    payload = {"data": {}}
    result = collect_recent_competitions(source, client, payload, previous, slots=2,
                                         now=datetime(2026, 12, 3, 14, tzinfo=timezone.utc))
    assert result["requests_this_cycle"] == 2
    assert client.urls[0].endswith("scoreboard?dates=20261203")
    assert client.urls[1].endswith("summary?event=10")
    assert result["scope"]["eng.1"]["freshness"] == "CURRENT_DAY"
    assert result["scope"]["eng.1"]["summary_count"] == 1


def test_non_400_range_failure_stops_without_spinning_or_fabricating_coverage():
    from datetime import datetime, timezone

    class Client:
        def __init__(self): self.calls = 0
        def fetch(self, source, request):
            self.calls += 1
            return {"status": "UNAVAILABLE", "http_status": 500}

    source = {"historical_tactics": {"recent_competitions": {
        "enabled": True, "slugs": ["eng.1"], "max_requests_per_cycle": 3}}}
    client = Client()
    result = collect_recent_competitions(source, client, {"data": {}}, None, slots=3,
                                         now=datetime(2026, 12, 4, tzinfo=timezone.utc))
    assert client.calls == 1
    assert result["requests_this_cycle"] == 1
    assert result["scope"]["eng.1"]["requested_window_complete"] is False
