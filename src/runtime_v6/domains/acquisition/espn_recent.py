"""Bounded ESPN extension inside the existing historical poll and request budget.

Competition and identity coverage are source-native; no fuzzy FPL joins.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

_ALLOWED = {"eng.1", "uefa.champions", "uefa.europa", "uefa.europa.conf",
            "eng.fa", "eng.league_cup"}
_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"


def native_id(value: Any) -> str | None:
    text = str(value or "")
    return text if text.isascii() and text.isdecimal() and int(text) > 0 else None


def scoreboard_events(raw: Any, slug: str) -> list[dict[str, Any]]:
    if not isinstance(raw, dict):
        return []
    leagues = [x for x in raw.get("leagues") or [] if isinstance(x, dict)]
    if len(leagues) != 1 or leagues[0].get("slug") != slug:
        return []
    out = {}
    conflicts = set()
    for event in raw.get("events") or []:
        if not isinstance(event, dict):
            continue
        eid = native_id(event.get("id"))
        contests = event.get("competitions") or []
        if eid is None or len(contests) != 1 or not isinstance(contests[0], dict):
            continue
        contest = contests[0]
        if native_id(contest.get("id")) != eid:
            continue
        sides = contest.get("competitors") or []
        home = [s for s in sides if isinstance(s, dict) and s.get("homeAway") == "home"]
        away = [s for s in sides if isinstance(s, dict) and s.get("homeAway") == "away"]
        if len(home) != 1 or len(away) != 1:
            continue
        home_id = native_id((home[0].get("team") or {}).get("id"))
        away_id = native_id((away[0].get("team") or {}).get("id"))
        if not home_id or not away_id or home_id == away_id:
            continue
        status = (contest.get("status") or {}).get("type") or {}
        row = {"event_id": eid, "competition_id": slug, "date": contest.get("date") or event.get("date"),
               "home_team_id": home_id, "away_team_id": away_id,
               "completed": status.get("completed") is True and status.get("state") == "post",
               "state": status.get("state"), "home_score": home[0].get("score"), "away_score": away[0].get("score")}
        if eid in out and out[eid] != row:
            conflicts.add(eid)
        out[eid] = row
    return [row for eid, row in out.items() if eid not in conflicts]


def summary_matches(raw: Any, slug: str, eid: str) -> bool:
    if not isinstance(raw, dict):
        return False
    header = raw.get("header") or {}
    contests = header.get("competitions") or []
    if native_id(header.get("id")) != eid or (header.get("league") or {}).get("slug") != slug:
        return False
    if len(contests) != 1 or not isinstance(contests[0], dict):
        return False
    status = (contests[0].get("status") or {}).get("type") or {}
    return native_id(contests[0].get("id")) == eid and status.get("completed") is True and status.get("state") == "post"


def collect_recent_competitions(source, client, payload, previous, *, slots, now=None):
    from .adapters import _failed_attempt
    cfg = (source.get("historical_tactics") or {}).get("recent_competitions") or {}
    if cfg.get("enabled") is not True:
        return {}
    slugs = list(dict.fromkeys(cfg.get("slugs") or []))
    if not slugs or any(slug not in _ALLOWED for slug in slugs):
        return {"status": "CONFIG_INVALID", "requests_this_cycle": 0}
    now = now or datetime.now(timezone.utc)
    days = min(31, max(1, int(cfg.get("lookback_days") or 21)))
    end = now.date().isoformat()
    start = (now.date() - timedelta(days=days)).isoformat()
    date_range = start.replace("-", "") + "-" + end.replace("-", "")
    cap = min(max(0, int(slots)), max(0, int(cfg.get("max_requests_per_cycle") or 0)), 3)
    data = payload.setdefault("data", {})
    old = (previous or {}).get("data") or {}
    attempts, fetched = [], 0
    previous_coverage = (previous or {}).get("recent_competition_coverage") or {}
    last_attempt_days = dict(previous_coverage.get("last_attempt_days") or {})
    attempted_dates = {slug: set(previous_coverage.get("attempted_dates", {}).get(slug) or [])
                       for slug in slugs}
    range_unsupported = set(previous_coverage.get("range_unsupported_400") or [])
    range_probe_days = dict(previous_coverage.get("range_probe_days") or {})
    access_denied_days = dict(previous_coverage.get("access_denied_days") or {})

    def fetch(request):
        nonlocal fetched
        key = request["id"]
        try:
            result = client.fetch(source, request)
        except Exception as exc:
            result = _failed_attempt(source, request, exc)
        attempts.append({"request_id": key, "status": result.get("status"), "http_status": result.get("http_status")})
        if result.get("status") != "AVAILABLE" or not isinstance(result.get("json"), dict) or len(str(result.get("sha256") or "")) != 64:
            return None
        return result

    # Preserve the last successful native observation, without advancing its as-of.
    for slug in slugs:
        key = "recent_scoreboard_" + slug
        prior = old.get(key)
        if isinstance(prior, dict) and isinstance(prior.get("json"), dict):
            data[key] = {**prior, "data_origin": "RECENT_ESPN_CACHE"}
            if prior.get("window_start") == prior.get("window_end") == end:
                attempted_dates[slug].add(end)
                data[f"{key}_{end.replace('-', '')}"] = {**prior, "data_origin": "RECENT_ESPN_CACHE"}
    for key, prior in old.items():
        if not isinstance(prior, dict) or not key.startswith("recent_scoreboard_"):
            continue
        slug, _, compact = key.removeprefix("recent_scoreboard_").rpartition("_")
        if (slug in slugs and len(compact) == 8 and compact.isdecimal()
                and start.replace("-", "") <= compact <= end.replace("-", "")
                and prior.get("status") == "AVAILABLE"
                and len(str(prior.get("sha256") or "")) == 64
                and isinstance(prior.get("json"), dict)
                and len(prior["json"].get("leagues") or []) == 1
                and (prior["json"]["leagues"][0] or {}).get("slug") == slug):
            data[key] = {**prior, "data_origin": "RECENT_ESPN_CACHE"}
            attempted_dates[slug].add(f"{compact[:4]}-{compact[4:6]}-{compact[6:]}")
    # Retry unsupported ranges with a real day, then walk backward across
    # subsequent natural cycles. Each date has its own retained source snapshot.
    dates = [(now.date() - timedelta(days=n)).isoformat() for n in range(days + 1)]
    refreshed_this_cycle = set()

    def current_day_stale(slug):
        key = f"recent_scoreboard_{slug}_{end.replace('-', '')}"
        record = data.get(key) or data.get("recent_scoreboard_" + slug)
        if not isinstance(record, dict):
            return True
        try:
            checked = datetime.fromisoformat(record["checked_at"].replace("Z", "+00:00"))
            age = now - checked
            return not (-timedelta(minutes=2) <= age < timedelta(minutes=90))
        except (KeyError, AttributeError, TypeError, ValueError):
            return True

    def pending_days():
        return [(slug, day) for day in dates for slug in slugs
                if access_denied_days.get(slug) != end
                and (day not in attempted_dates[slug]
                     or (day == end and slug not in refreshed_this_cycle and current_day_stale(slug)))]

    due = pending_days()
    # Spend unused shared slots on other missing dates. A completed event
    # reserves the remaining slots for its summary below; otherwise a single
    # daily scoreboard per cycle needlessly starves the rolling window.
    while due and len(attempts) < cap:
        attempts_before = len(attempts)
        slug, day = due[0]
        refreshing_today = day == end and day in attempted_dates[slug]
        key = "recent_scoreboard_" + slug
        daily_key = f"{key}_{day.replace('-', '')}"
        row = None
        daily_fetched = False
        if day == end and range_probe_days.get(slug) != end:
            row = fetch({"id": key, "url": f"{_BASE}/{slug}/scoreboard?dates={date_range}&limit=200",
                         "expect": "json", "max_body_bytes": 3000000,
                         "validation": {"required_json_paths": ["leagues", "events"]}})
            range_probe_days[slug] = end
            refreshed_this_cycle.add(slug)
            if row is None and attempts[-1]["http_status"] == 400:
                range_unsupported.add(slug)
            elif row is not None:
                range_unsupported.discard(slug)
                attempted_dates[slug].update(dates)
                refreshed_this_cycle.add(slug)
            else:
                # An access denial or rate limit is never retried as another
                # endpoint format within the same daily acquisition window.
                attempted_dates[slug].add(day)
                if attempts[-1]["http_status"] in {401, 403, 429}:
                    access_denied_days[slug] = end
        if row is None and access_denied_days.get(slug) != end and (not attempts or attempts[-1]["http_status"] == 400 or slug in range_unsupported
                            or refreshing_today) and len(attempts) < cap:
            daily_fetched = True
            if day == end:
                refreshed_this_cycle.add(slug)
            row = fetch({"id": daily_key, "url": f"{_BASE}/{slug}/scoreboard?dates={day.replace('-', '')}",
                         "expect": "json", "max_body_bytes": 3000000,
                         "validation": {"required_json_paths": ["leagues", "events"]}})
            attempted_dates[slug].add(day)
            if row is None and attempts[-1]["http_status"] in {401, 403, 429}:
                access_denied_days[slug] = end
        last_attempt_days[slug] = end
        valid = row and len(row["json"].get("leagues") or []) == 1 and isinstance(row["json"]["leagues"][0], dict) and row["json"]["leagues"][0].get("slug") == slug
        if valid:
            origin = "RECENT_ESPN_CYCLE"
            if daily_fetched:
                data[daily_key] = {**row, "data_origin": origin, "window_start": day, "window_end": day, "last_attempt_day": end}
            else:
                data[key] = {**row, "data_origin": origin, "window_start": start, "window_end": end, "last_attempt_day": end}
            fetched += 1
        elif key in data:
            data[key] = {**data[key], "last_attempt_day": end, "data_origin": "LAST_GOOD_CACHE",
                         "latest_attempt_status": attempts[-1]["status"] if not row else "SCOPE_MISMATCH"}
        due = pending_days()
        # A non-400 range failure can leave older days pending while the
        # endpoint format is still unknown. Stop this cycle if no request was
        # possible; otherwise the same pending day spins without using budget.
        if len(attempts) == attempts_before:
            break
        if valid and any(event["completed"] for event in scoreboard_events(row["json"], slug)):
            break
    # Preserve previously admitted, identity-checked completed summaries even
    # when their event ages out of the rolling discovery window. No new requests.
    for key, prior in old.items():
        if not key.startswith("recent_summary_") or not isinstance(prior, dict):
            continue
        slug, _, eid = key.removeprefix("recent_summary_").rpartition("_")
        if (slug in slugs and native_id(eid) is not None
                and prior.get("status") == "AVAILABLE"
                and len(str(prior.get("sha256") or "")) == 64
                and summary_matches(prior.get("json"), slug, eid)):
            data[key] = {**prior, "data_origin": "RECENT_ESPN_CACHE"}
    # Source-native EPL membership only, never equivalent to a canonical FPL link.
    epl_teams = set()
    for key, record in data.items():
        if key == "scoreboard" or key.startswith("history_scoreboard_") or key == "recent_scoreboard_eng.1" or key.startswith("recent_scoreboard_eng.1_"):
            for event in scoreboard_events(record.get("json"), "eng.1"):
                epl_teams.update((event["home_team_id"], event["away_team_id"]))
    candidates = {}
    scope = {}
    for slug in slugs:
        records = [record for key, record in data.items() if key == "recent_scoreboard_" + slug
                   or key.startswith("recent_scoreboard_" + slug + "_")]
        observed = [event for record in records for event in scoreboard_events(record.get("json"), slug)]
        observed_ids = {event["event_id"] for event in observed}
        completed_days = {day for day in dates if day in attempted_dates[slug]
                          and f"recent_scoreboard_{slug}_{day.replace('-', '')}" in data}
        range_record = data.get("recent_scoreboard_" + slug) or {}
        range_complete = range_record.get("window_start") == start and range_record.get("window_end") == end
        current_day = data.get(f"recent_scoreboard_{slug}_{end.replace('-', '')}") or (range_record if range_complete else {})
        checked_at = current_day.get("checked_at")
        try:
            age = now - datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
            # The HTTP check completes after the cycle's `now` was captured.
            # Allow that small in-cycle skew, never an arbitrarily future date.
            fresh = -timedelta(minutes=2) <= age <= timedelta(minutes=90)
        except (AttributeError, TypeError, ValueError):
            fresh = False
        relevant = [row for row in observed if row["completed"] and isinstance(row["date"], str)
                    and start <= row["date"][:10] <= end
                    and (slug == "eng.1" or {row["home_team_id"], row["away_team_id"]} & epl_teams)]
        observed_end = max((record.get("window_end") for record in records
                            if isinstance(record.get("window_end"), str)), default=None)
        scope[slug] = {"scoreboard_observed": bool(records), "window_end": observed_end,
                       "window_start": start if range_complete else min(completed_days) if completed_days else None,
                       "requested_window_complete": range_complete or len(completed_days) == len(dates),
                       "observed_day_count": len(completed_days), "requested_day_count": len(dates),
                       "scoreboard_effective_at": max((str(record.get("checked_at") or "") for record in records), default="") or None,
                       "freshness": "CURRENT_DAY" if fresh and (end in completed_days or range_complete) else "STALE_OR_MISSING",
                       "relevant_completed_events": len(observed_ids & {row["event_id"] for row in relevant}), "summary_count": 0}
        for row in relevant:
            candidates[(slug, row["event_id"])] = row
    for (slug, eid), row in candidates.items():
        key = f"recent_summary_{slug}_{eid}"
        prior = old.get(key) or {}
        if summary_matches(prior.get("json"), slug, eid):
            data[key] = {**prior, "data_origin": "RECENT_ESPN_CACHE"}
    pending = sorted(candidates, key=lambda pair: (candidates[pair]["date"], pair), reverse=True)
    for slug, eid in pending:
        if len(attempts) >= cap:
            break
        key = f"recent_summary_{slug}_{eid}"
        if key in data:
            continue
        row = fetch({"id": key, "url": f"{_BASE}/{slug}/summary?event={eid}",
                     "expect": "json", "max_body_bytes": 3000000})
        if row and summary_matches(row["json"], slug, eid):
            data[key] = {**row, "data_origin": "RECENT_ESPN_CYCLE"}
            fetched += 1
    for slug, eid in candidates:
        if f"recent_summary_{slug}_{eid}" in data:
            scope[slug]["summary_count"] += 1
    return {"status": "PARTIAL", "scope": scope, "window_start": start, "window_end": end,
            "native_epl_team_ids_observed": len(epl_teams), "canonical_team_identity": "NOT_ESTABLISHED",
            "international_coverage": "UNSUPPORTED", "all_season_coverage": "NOT_ESTABLISHED",
            "requests_this_cycle": len(attempts), "fetched_this_cycle": fetched, "attempts": attempts,
            "last_attempt_days": last_attempt_days,
            "attempted_dates": {slug: sorted(day for day in attempted_dates[slug] if day in dates) for slug in slugs},
            "range_unsupported_400": sorted(range_unsupported),
            "range_probe_days": {slug: day for slug, day in range_probe_days.items() if day == end},
            "access_denied_days": {slug: day for slug, day in access_denied_days.items() if day == end},
            "shared_existing_history_budget": True}
