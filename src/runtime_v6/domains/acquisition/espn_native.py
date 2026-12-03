"""Normalize observed ESPN completed match summaries without inferred minutes or joins."""
from __future__ import annotations

import math
from typing import Any
from .espn_recent import native_id, summary_matches, scoreboard_events


def number(value: Any):
    if isinstance(value, bool) or value is None:
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (ValueError, TypeError):
        return None


def stat_map(rows):
    return {row["name"]: number(row.get("value", row.get("displayValue"))) for row in rows or []
            if isinstance(row, dict) and isinstance(row.get("name"), str)}


def normalize_espn_facts(payload):
    fixtures, teams, players, seen = [], [], [], set()
    for key, obs in sorted((payload.get("data") or {}).items()):
        if not isinstance(obs, dict):
            continue
        raw = obs.get("json")
        if key.startswith("history_summary_"):
            slug, eid = "eng.1", key.removeprefix("history_summary_")
        elif key.startswith("recent_summary_"):
            slug, _, eid = key.removeprefix("recent_summary_").rpartition("_")
        else:
            continue
        if not summary_matches(raw, slug, eid) or (slug, eid) in seen:
            continue
        seen.add((slug, eid))
        header = raw["header"]
        contest = header["competitions"][0]
        sides = contest.get("competitors") or []
        if len(sides) != 2 or {s.get("homeAway") for s in sides} != {"home", "away"}:
            continue
        ids = {s.get("homeAway"): native_id((s.get("team") or {}).get("id")) for s in sides}
        if not ids["home"] or not ids["away"] or ids["home"] == ids["away"]:
            continue
        digest = obs.get("sha256")
        common = {"source_id": "espn", "source_request_id": key, "source_snapshot_sha256": digest,
                  "source_checked_at": obs.get("checked_at"), "effective_at": obs.get("checked_at"),
                  "source_data_origin": obs.get("data_origin"), "competition_id": slug,
                  "source_native_fixture_id": eid, "kickoff_time": contest.get("date"), "match_status": "FINAL",
                  "season": (header.get("season") or {}).get("year"),
                  "official_fixture_id": None, "fixture_identity_status": "UNRESOLVED"}
        fixtures.append({**common, "home_team_id": ids["home"], "away_team_id": ids["away"],
                         "home_score": number(next(s.get("score") for s in sides if s["homeAway"] == "home")),
                         "away_score": number(next(s.get("score") for s in sides if s["homeAway"] == "away"))})
        box = {(native_id((t.get("team") or {}).get("id"))): stat_map(t.get("statistics"))
               for t in (raw.get("boxscore") or {}).get("teams") or [] if isinstance(t, dict)}
        for roster in raw.get("rosters") or []:
            if not isinstance(roster, dict):
                continue
            tid = native_id((roster.get("team") or {}).get("id"))
            side = roster.get("homeAway")
            if side not in ids or tid != ids[side]:
                continue
            opp = ids["away" if side == "home" else "home"]
            stats = box.get(tid, {})
            against = box.get(opp, {})
            teams.append({**common, "source_native_team_id": tid, "source_native_opponent_team_id": opp,
                          "official_team_id": None, "identity_status": "UNRESOLVED", "home": side == "home",
                          "formation": roster.get("formation"), "shots": stats.get("totalShots"),
                          "shots_on_target": stats.get("shotsOnTarget"), "shots_conceded": against.get("totalShots"),
                          "shots_on_target_conceded": against.get("shotsOnTarget"), "possession": stats.get("possessionPct"),
                          "xg": None, "xgc": None, "missing_data_reason": "SOURCE_FIELDS_UNSUPPORTED_OR_NOT_OBSERVED"})
            native_players = set()
            for item in roster.get("roster") or []:
                if not isinstance(item, dict):
                    continue
                pid = native_id((item.get("athlete") or {}).get("id"))
                if not pid or pid in native_players:
                    continue
                native_players.add(pid)
                stats = stat_map(item.get("stats"))
                starter = item.get("starter") if isinstance(item.get("starter"), bool) else None
                played = stats.get("appearances")
                state = "STARTED" if starter is True and played == 1 else "USED_SUBSTITUTE" if starter is False and played == 1 and item.get("subbedIn") is True else "OBSERVED_APPEARANCE" if played == 1 else "ZERO_APPEARANCES_REPORTED" if played == 0 else "UNKNOWN"
                players.append({**common, "source_native_player_id": pid, "source_native_team_id": tid,
                                "official_element_id": None, "identity_status": "UNRESOLVED",
                                "home": side == "home", "starter": starter, "participation_status": state,
                                "minutes": stats.get("minutesPlayed"), "starting_position": (item.get("position") or {}).get("name") if starter is True else None,
                                "subbed_in": item.get("subbedIn"), "subbed_out": item.get("subbedOut"),
                                "substitution_in_minute": None, "substitution_out_minute": None,
                                "goals": stats.get("totalGoals"), "assists": stats.get("goalAssists"), "shots": stats.get("totalShots"),
                                "shots_on_target": stats.get("shotsOnTarget"), "saves": stats.get("saves"),
                                "xg": None, "xa": None, "fpl_points": None,
                                "missing_data_reason": "SOURCE_FIELDS_UNSUPPORTED_OR_NOT_OBSERVED"})
    # Scoreboard-only fixtures preserve actual scores and status without pretending
    # that match summaries, minutes or lineups were acquired.
    observations = {}
    for key, obs in sorted((payload.get("data") or {}).items()):
        if not isinstance(obs, dict):
            continue
        if key == "scoreboard" or key.startswith("history_scoreboard_"):
            slug = "eng.1"
        elif key.startswith("recent_scoreboard_"):
            slug = key.removeprefix("recent_scoreboard_")
            # Daily observations retain their own immutable source snapshots.
            # The date suffix is transport metadata, not a competition ID.
            maybe_slug, separator, day = slug.rpartition("_")
            if separator and len(day) == 8 and day.isdecimal():
                slug = maybe_slug
        else:
            continue
        for event in scoreboard_events(obs.get("json"), slug):
            pair = (slug, event["event_id"])
            if pair in seen:
                continue
            candidate = (str(obs.get("checked_at") or ""), key, obs, event)
            if pair not in observations or candidate[:2] > observations[pair][:2]:
                observations[pair] = candidate
    for (slug, eid), (_, key, obs, event) in observations.items():
        status = "FINAL" if event["completed"] else "LIVE" if event["state"] == "in" else "SCHEDULED" if event["state"] == "pre" else "UNKNOWN"
        fixtures.append({"source_id": "espn", "source_request_id": key, "source_snapshot_sha256": obs.get("sha256"),
                         "source_checked_at": obs.get("checked_at"), "effective_at": obs.get("checked_at"),
                         "source_data_origin": obs.get("data_origin"), "competition_id": slug,
                         "source_native_fixture_id": eid, "kickoff_time": event["date"], "match_status": status,
                         "official_fixture_id": None, "fixture_identity_status": "UNRESOLVED",
                         "home_team_id": event["home_team_id"], "away_team_id": event["away_team_id"],
                         "home_score": number(event["home_score"]) if status != "SCHEDULED" else None,
                         "away_score": number(event["away_score"]) if status != "SCHEDULED" else None,
                         "missing_data_reason": "MATCH_SUMMARY_NOT_OBSERVED"})
    for group in (fixtures, teams, players):
        group.sort(key=lambda row: (row.get("kickoff_time") or "", row["competition_id"], row["source_native_fixture_id"],
                                    row.get("source_native_team_id") or "", row.get("source_native_player_id") or ""))
    return {"fixtures": fixtures, "team_matches": teams, "player_matches": players}
