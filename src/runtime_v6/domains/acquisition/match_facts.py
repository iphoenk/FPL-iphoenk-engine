"""Source-native fixture and participation facts; no decision authority."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

COMPLETED = {"FINAL", "FINISHED_PROVISIONAL"}


def parse_kickoff(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo is not None else None
    except ValueError:
        return None


def chronology(row: dict[str, Any]) -> tuple:
    stamp = parse_kickoff(row.get("kickoff_time"))
    fixture_id = row.get("official_fixture_id", row.get("official_fpl_fixture_id", row.get("id")))
    return (stamp is None, stamp or datetime.max.replace(tzinfo=timezone.utc),
            fixture_id if type(fixture_id) is int else -1,
            row.get("official_element_id") or 0)


def fixture_status(fixture: dict[str, Any], event: dict[str, Any] | None = None,
                   *, final_observation: bool | None = None) -> str:
    event = event or {}
    if fixture.get("finished") is True:
        if event.get("finished") is True and event.get("data_checked") is True and final_observation is not False:
            return "FINAL"
        return "FINISHED_PROVISIONAL"
    if fixture.get("finished_provisional") is True:
        return "FINISHED_PROVISIONAL"
    if fixture.get("started") is True:
        return "LIVE"
    if fixture.get("started") is False and parse_kickoff(fixture.get("kickoff_time")) is not None:
        return "SCHEDULED"
    return "UNKNOWN"


def request_provenance(payload: dict[str, Any], request_id: str) -> dict[str, Any]:
    raw = (payload.get("data") or {}).get(request_id) or {}
    digest = raw.get("sha256")
    origin = raw.get("data_origin")
    freshness = {
        "CURRENT_CYCLE": "CURRENT",
        "REVALIDATED_CACHE": "REVALIDATED",
        "LAST_GOOD_CACHE": "STALE",
        "FINALIZED_IMMUTABLE_CACHE": "IMMUTABLE_FINAL",
    }.get(origin, "UNKNOWN")
    return {
        "source_request_id": request_id,
        "source_snapshot_id": f"official_fpl:{request_id}:{digest}" if digest else None,
        "source_checked_at": raw.get("checked_at"),
        "source_revalidated_at": raw.get("revalidated_at"),
        "effective_at": raw.get("checked_at"),
        "freshness_classification": freshness,
        "source_data_origin": origin,
        "source_supersedes_sha256": raw.get("supersedes_sha256"),
    }


def completed_observation_eligible(status: str, stats: dict[str, Any], fixture: dict[str, Any]) -> bool:
    """Never treat cached pre-completion statistics as completed match evidence."""
    if status == "FINAL":
        return stats.get("freshness_classification") in {"CURRENT", "REVALIDATED", "IMMUTABLE_FINAL"}
    if status != "FINISHED_PROVISIONAL":
        return False
    if stats.get("freshness_classification") not in {"CURRENT", "REVALIDATED"} or fixture.get("freshness_classification") not in {"CURRENT", "REVALIDATED"}:
        return False
    observed = parse_kickoff(stats.get("source_revalidated_at") or stats.get("source_checked_at"))
    fixture_observed = parse_kickoff(fixture.get("source_revalidated_at") or fixture.get("source_checked_at"))
    return observed is not None and fixture_observed is not None and observed >= fixture_observed


def participation(minutes: int | None, starts: int | None) -> dict[str, Any]:
    if minutes is None or minutes < 0:
        state = "UNKNOWN"
    elif minutes == 0:
        state = "ZERO_MINUTES_UNCLASSIFIED"
    elif starts == 1:
        state = "STARTED"
    elif starts == 0:
        state = "USED_SUBSTITUTE"
    else:
        state = "PLAYED_START_UNKNOWN"
    return {
        "participation_status": state,
        "starter": starts == 1 if starts in (0, 1) else None,
        "used_substitute": state == "USED_SUBSTITUTE" if state in {"STARTED", "USED_SUBSTITUTE"} else None,
        "unused_substitute": None,
        "not_in_squad": None,
        "confirmed_injury": None,
        "confirmed_suspension": None,
        "starting_position": None,
        "substitution_in_minute": None,
        "substitution_out_minute": None,
        "substitution_stoppage_time": None,
        "full_match_indicator": None,
        "minutes_at_least_90": minutes >= 90 if minutes is not None and minutes >= 0 else None,
    }


def team_fixture_index(fixtures: list[dict[str, Any]], team_ids: list[int], *, observed_at: str | None = None) -> list[dict[str, Any]]:
    """References into canonical fixtures, not a duplicate acquisition dataset."""
    result = []
    for team_id in sorted(set(team_ids)):
        rows = sorted(
            [row for row in fixtures if team_id in (row.get("team_h"), row.get("team_a"))],
            key=chronology,
        )
        completed = [row for row in rows if row.get("match_status") in COMPLETED
                     and parse_kickoff(row.get("kickoff_time")) is not None]
        as_of = parse_kickoff(observed_at)
        scheduled = [row for row in rows if row.get("match_status") == "SCHEDULED"
                     and as_of is not None and parse_kickoff(row.get("kickoff_time")) is not None
                     and parse_kickoff(row.get("kickoff_time")) >= as_of]
        last = completed[-3:]
        result.append({
            "team_id": team_id,
            "last_three_completed_fixture_ids": [row["official_fpl_fixture_id"] for row in last],
            "next_scheduled_fixture_id": scheduled[0]["official_fpl_fixture_id"] if scheduled else None,
            "completed_fixture_count": len(completed),
            "last_three_score_coverage": sum(
                row.get("team_h_score") is not None and row.get("team_a_score") is not None for row in last
            ),
            "coverage_classification": "COMPLETE" if len(last) == 3 and scheduled else "PARTIAL",
        })
    return result


def player_match_coverage(rows: list[dict[str, Any]], player_ids: set[int]) -> dict[str, Any]:
    appearance_counts = {player: 0 for player in player_ids}
    observed = set()
    zero = set()
    for row in rows:
        player = row.get("official_element_id")
        if player not in player_ids or row.get("completed_match_fact_eligible") is not True:
            continue
        minutes = row.get("minutes")
        if type(minutes) is int and minutes >= 0:
            observed.add(player)
            if minutes > 0:
                appearance_counts[player] += 1
            else:
                zero.add(player)
    counts = {
        "three_completed_appearances": sum(n >= 3 for n in appearance_counts.values()),
        "one_or_two_completed_appearances": sum(0 < n < 3 for n in appearance_counts.values()),
        "observed_zero_minutes_only": sum(n == 0 and player in zero for player, n in appearance_counts.items()),
        "missing_or_unknown_participation": len(player_ids - observed),
    }
    return {
        "canonical_player_count": len(player_ids),
        "counts": counts,
        "coverage_percent": round(100 * len(observed) / len(player_ids), 4) if player_ids else None,
        "zero_minutes_does_not_identify_absence_reason": True,
        "completed_appearances_only": True,
    }


def completed_player_fact_view(groups: dict[str, Any]) -> list[dict[str, Any]]:
    """Read-only factual view, not the legacy training input or a prediction."""
    chosen: dict[tuple[int, int], dict[str, Any]] = {}
    rejected: set[tuple[int, int]] = set()
    for group in ("player_matches", "current_player_matches", "unresolved_player_matches"):
        for row in groups.get(group) or []:
            if not isinstance(row, dict) or row.get("completed_match_fact_eligible") is not True:
                continue
            pid, fid = row.get("official_element_id"), row.get("official_fixture_id")
            if type(pid) is not int or type(fid) is not int or parse_kickoff(row.get("kickoff_time")) is None or row.get("match_status") not in COMPLETED:
                continue
            key = (pid, fid)
            prior = chosen.get(key)
            if prior is None:
                chosen[key] = row
            elif prior == row:
                continue
            elif prior.get("match_status") != row.get("match_status"):
                if row["match_status"] == "FINAL":
                    chosen[key] = row
                    # Conflicts in lower-authority provisional observations must
                    # not suppress a later authoritative finalized observation.
                    rejected.discard(key)
            else:
                rejected.add(key)
    return sorted((row for key, row in chosen.items() if key not in rejected), key=chronology)


def player_recent_fixture_index(groups: dict[str, Any], player_current_clubs: dict[int, int | None]) -> list[dict[str, Any]]:
    """Index factual appearances separately from zero-minute observations."""
    by_player: dict[int, list[dict[str, Any]]] = {}
    for row in completed_player_fact_view(groups):
        by_player.setdefault(row["official_element_id"], []).append(row)
    result = []
    for pid, club in sorted(player_current_clubs.items()):
        observations = by_player.get(pid, [])
        appeared = [r for r in observations if type(r.get("minutes")) is int and r["minutes"] > 0]
        zero = [r for r in observations if type(r.get("minutes")) is int and r["minutes"] == 0]
        unknown = [r for r in observations if r.get("minutes") is None]
        result.append({
            "official_element_id": pid, "canonical_player_id": f"fpl:{pid}",
            "current_bootstrap_team_id": club,
            "current_team_semantics": "CURRENT_ROSTER_NOT_HISTORICAL_MATCH_CLUB",
            "last_three_actual_appearance_fixture_ids": [r["official_fixture_id"] for r in appeared[-3:]],
            "last_three_completed_observation_fixture_ids": [r["official_fixture_id"] for r in observations[-3:]],
            "last_three_zero_minute_fixture_ids": [r["official_fixture_id"] for r in zero[-3:]],
            "eligible_completed_observation_count": len(observations),
            "actual_appearance_count": len(appeared),
            "zero_minute_observation_count": len(zero),
            "unknown_minutes_count": len(unknown),
            "appearance_history_coverage": "THREE_OR_MORE" if len(appeared) >= 3 else
                "INSUFFICIENT_APPEARANCES" if appeared else
                "ZERO_MINUTES_OBSERVED" if zero else "MISSING_OR_UNKNOWN",
            "absence_reason": None,
            "absence_reason_semantics": "ZERO_MINUTES_ALONE_DOES_NOT_PROVE_ABSENCE_REASON",
        })
    return result
