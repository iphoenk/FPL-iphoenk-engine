from __future__ import annotations

from typing import Any

from .artifact_provenance import source_snapshot_ids_for_payload
from .http_client import utc_now
from .identity import external_ids_for_player
from .match_facts import chronology, fixture_status, request_provenance, team_fixture_index

CANONICAL_NORMALIZATION_VERSION = "V6_CANONICAL_FPL_1"


def _official_bootstrap(official_snapshot: dict[str, Any]) -> dict[str, Any]:
    return ((official_snapshot.get("official") or {}).get("bootstrap") or {})


def _canonical_descriptor(
    official_snapshot: dict[str, Any],
    *,
    primary_keys: list[str],
) -> dict[str, Any]:
    generated_at = utc_now()
    return {
        "canonical": True,
        "semantic_class": "NORMALIZED_FACT",
        "authority": "official_fpl",
        "generated_at": generated_at,
        "effective_at": official_snapshot.get("checked_at") or generated_at,
        "normalization_version": CANONICAL_NORMALIZATION_VERSION,
        "primary_keys": primary_keys,
        "source_snapshot_ids": source_snapshot_ids_for_payload(official_snapshot),
    }


def build_canonical_players(
    official_snapshot: dict[str, Any],
    source_ids: list[str],
    identity_map: dict[str, Any] | None = None,
) -> dict[str, Any]:
    bootstrap = _official_bootstrap(official_snapshot)
    identity = identity_map or {}
    rows = []
    for player in bootstrap.get("elements") or []:
        element_id = player.get("id")
        if element_id is None:
            continue
        external_ids, identity_links = external_ids_for_player(identity, int(element_id), source_ids)
        rows.append(
            {
                "canonical_player_id": f"fpl:{element_id}",
                "official_fpl_element_id": element_id,
                "official_code": player.get("code"),
                "web_name": player.get("web_name"),
                "first_name": player.get("first_name"),
                "second_name": player.get("second_name"),
                "team_id": player.get("team"),
                "element_type": player.get("element_type"),
                "status": player.get("status"),
                "external_ids": external_ids,
                "identity_links": identity_links,
                "identity_authority": "official_fpl",
            }
        )
    return {
        "schema_version": 2,
        **_canonical_descriptor(
            official_snapshot,
            primary_keys=["official_fpl_element_id"],
        ),
        "canonical_key": "official_fpl_element_id",
        "player_count": len(rows),
        "identity_map_path": "data/v6/evidence/player_identity_map.json",
        "players": rows,
    }


def build_canonical_teams(official_snapshot: dict[str, Any]) -> dict[str, Any]:
    bootstrap = _official_bootstrap(official_snapshot)
    rows = []
    for team in bootstrap.get("teams") or []:
        team_id = team.get("id")
        if team_id is None:
            continue
        rows.append(
            {
                "canonical_team_id": f"fpl-team:{team_id}",
                "official_fpl_team_id": team_id,
                "code": team.get("code"),
                "name": team.get("name"),
                "short_name": team.get("short_name"),
                "identity_authority": "official_fpl",
            }
        )
    return {
        "schema_version": 1,
        **_canonical_descriptor(
            official_snapshot,
            primary_keys=["official_fpl_team_id"],
        ),
        "team_count": len(rows),
        "teams": rows,
    }


def build_canonical_fixtures(official_snapshot: dict[str, Any]) -> dict[str, Any]:
    fixtures = (official_snapshot.get("official") or {}).get("fixtures") or []
    bootstrap = _official_bootstrap(official_snapshot)
    events = {
        row["id"]: row for row in bootstrap.get("events") or []
        if isinstance(row, dict) and type(row.get("id")) is int
    }
    rows = []
    for fixture in fixtures:
        if not isinstance(fixture, dict):
            continue
        fixture_id = fixture.get("id")
        if fixture_id is None:
            continue
        rows.append({
            "canonical_fixture_id": f"fpl-fixture:{fixture_id}",
            "official_fpl_fixture_id": fixture_id,
            "event": fixture.get("event"),
            "kickoff_time": fixture.get("kickoff_time"),
            "team_h": fixture.get("team_h"),
            "team_a": fixture.get("team_a"),
            "finished": fixture.get("finished"),
            "started": fixture.get("started"),
            "finished_provisional": fixture.get("finished_provisional"),
            "match_status": fixture_status(fixture, events.get(fixture.get("event"))),
            "team_h_score": fixture.get("team_h_score"),
            "team_a_score": fixture.get("team_a_score"),
            "competition_id": "EPL",
            "season": official_snapshot.get("season"),
            "identity_authority": "official_fpl",
        })
    rows.sort(key=chronology)
    team_ids = [
        row["id"] for row in bootstrap.get("teams") or []
        if isinstance(row, dict) and type(row.get("id")) is int
    ]
    fixture_observation = request_provenance(official_snapshot, "fixtures")
    return {
        "schema_version": 1,
        **_canonical_descriptor(official_snapshot, primary_keys=["official_fpl_fixture_id"]),
        "fixture_count": len(rows),
        "fixtures": rows,
        "fixture_observation": fixture_observation,
        "team_fixture_index": team_fixture_index(rows, team_ids, observed_at=fixture_observation["source_revalidated_at"] or fixture_observation["source_checked_at"]),
        "team_match_fact_contract": {
            "version": 1,
            "competition_id": "EPL",
            "chronology": "KICKOFF_TIME_ASCENDING",
            "last_three_completed_includes_provisional": True,
            "scores_from_official_fixture_only": True,
            "unsupported_team_fields": [
                "xg", "xgc", "shots", "shots_conceded", "shots_on_target",
                "big_chances", "possession", "starting_formation", "starting_lineup",
                "substitution_events",
            ],
            "missing_data_reason": "NOT_PROVIDED_BY_OFFICIAL_FPL_FIXTURE_SURFACE",
        },
    }


def build_lineage_catalog(config: dict[str, Any]) -> dict[str, Any]:
    sources = []
    groups: dict[str, list[str]] = {}
    for source in config.get("sources") or []:
        group = str(source.get("independence_group") or source["id"])
        groups.setdefault(group, []).append(source["id"])
        sources.append(
            {
                "source_id": source["id"],
                "source_name": source["name"],
                "category": source["category"],
                "independence_group": group,
                "derived_from": source.get("derived_from"),
                "notes": source.get("notes"),
            }
        )
    return {
        "schema_version": 1,
        "generated_at": utc_now(),
        "rule": "Sources sharing an independence_group must not be counted as independent confirmations.",
        "groups": groups,
        "sources": sources,
    }


def build_evidence_index(results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for source_id, payload in results.items():
        rows.append(
            {
                "source_id": source_id,
                "health": payload.get("health"),
                "availability": payload.get("availability"),
                "effective_state": payload.get("effective_state"),
                "changed": payload.get("changed"),
                "checked_at": payload.get("checked_at"),
                "path": f"data/v6/current/{source_id}.json",
                "independence_group": payload.get("independence_group"),
                "source_snapshot_ids": source_snapshot_ids_for_payload(payload),
            }
        )
    return {
        "schema_version": 2,
        "generated_at": utc_now(),
        "source_count": len(rows),
        "sources": rows,
    }
