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
    last_attempt_days = dict(((previous or {}).get("recent_competition_coverage") or {}).get("last_attempt_days") or {})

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
    due = [slug for slug in slugs if last_attempt_days.get(slug) != end]
    due.sort(key=lambda slug: (last_attempt_days.get(slug) or "", slugs.index(slug)))
    if due and cap:
        slug = due[0]
        key = "recent_scoreboard_" + slug
        row = fetch({"id": key, "url": f"{_BASE}/{slug}/scoreboard?dates={date_range}&limit=200",
                     "expect": "json", "max_body_bytes": 3000000,
                     "validation": {"required_json_paths": ["leagues", "events"]}})
        observed_start = start
        # A rejected range query can be retried using the existing supported
        # single-day scoreboard format, never exceeding the shared request cap.
        # Do not retry access denials or rate limits and do not claim range coverage.
        if row is None and attempts[-1]["http_status"] == 400 and len(attempts) < cap:
            row = fetch({"id": key, "url": f"{_BASE}/{slug}/scoreboard?dates={end.replace('-', '')}",
                         "expect": "json", "max_body_bytes": 3000000,
                         "validation": {"required_json_paths": ["leagues", "events"]}})
            observed_start = end
        last_attempt_days[slug] = end
        valid = row and len(row["json"].get("leagues") or []) == 1 and isinstance(row["json"]["leagues"][0], dict) and row["json"]["leagues"][0].get("slug") == slug
        if valid:
            data[key] = {**row, "data_origin": "RECENT_ESPN_CYCLE", "window_start": observed_start, "window_end": end, "last_attempt_day": end}
            fetched += 1
        elif key in data:
            data[key] = {**data[key], "last_attempt_day": end, "data_origin": "LAST_GOOD_CACHE",
                         "latest_attempt_status": attempts[-1]["status"] if not row else "SCOPE_MISMATCH"}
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
        if key == "scoreboard" or key.startswith("history_scoreboard_") or key == "recent_scoreboard_eng.1":
            for event in scoreboard_events(record.get("json"), "eng.1"):
                epl_teams.update((event["home_team_id"], event["away_team_id"]))
    candidates = {}
    scope = {}
    for slug in slugs:
        record = data.get("recent_scoreboard_" + slug) or {}
        observed = scoreboard_events(record.get("json"), slug)
        relevant = [row for row in observed if row["completed"] and isinstance(row["date"], str)
                    and start <= row["date"][:10] <= end
                    and (slug == "eng.1" or {row["home_team_id"], row["away_team_id"]} & epl_teams)]
        scope[slug] = {"scoreboard_observed": bool(record.get("window_end")), "window_end": record.get("window_end"),
                       "window_start": record.get("window_start"),
                       "requested_window_complete": record.get("window_start") == start and record.get("window_end") == end,
                       "scoreboard_effective_at": record.get("checked_at"),
                       "freshness": "CURRENT_DAY" if record.get("window_end") == end and record.get("data_origin") != "LAST_GOOD_CACHE" else "STALE_OR_MISSING",
                       "relevant_completed_events": len(relevant), "summary_count": 0}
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
            "last_attempt_days": last_attempt_days, "shared_existing_history_budget": True}
