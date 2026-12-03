from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from .http_client import AcquisitionClient, utc_now

_SUCCESS_STATUSES = {"AVAILABLE", "NOT_MODIFIED"}
_MODEL_SIGNAL_CATEGORIES = {
    "fpl_model_reference",
    "market_model_reference",
    "lineup_probability_reference",
}


def _previous_data(previous: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    return dict((previous or {}).get("data") or {})


def _merge_last_good(
    request_cfgs: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    previous: dict[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    previous_data = _previous_data(previous)
    by_attempt = {str(row["request_id"]): row for row in attempts}
    merged: dict[str, dict[str, Any]] = {}

    for request_cfg in request_cfgs:
        request_id = str(request_cfg["id"])
        attempt = by_attempt.get(request_id) or {}
        status = attempt.get("status")

        if status == "AVAILABLE":
            row = dict(attempt)
            row["data_origin"] = "CURRENT_CYCLE"
            merged[request_id] = row
        elif status == "NOT_MODIFIED" and request_id in previous_data:
            row = dict(previous_data[request_id])
            row["data_origin"] = "REVALIDATED_CACHE"
            row["latest_attempt_status"] = status
            row["latest_attempt_checked_at"] = attempt.get("checked_at")
            row["revalidated_at"] = attempt.get("checked_at")
            row["etag"] = attempt.get("etag") or row.get("etag")
            row["last_modified"] = attempt.get("last_modified") or row.get("last_modified")
            merged[request_id] = row
        elif request_id in previous_data:
            row = dict(previous_data[request_id])
            row["data_origin"] = "LAST_GOOD_CACHE"
            row["latest_attempt_status"] = status
            row["latest_attempt_checked_at"] = attempt.get("checked_at")
            merged[request_id] = row

    return merged


def _source_health(
    source: dict[str, Any],
    attempts: list[dict[str, Any]],
    merged_data: dict[str, dict[str, Any]],
) -> tuple[str, str, str]:
    expected = len(source.get("requests") or [])
    succeeded_now = sum(row.get("status") in _SUCCESS_STATUSES for row in attempts)
    usable = len(merged_data)
    config_required = bool(attempts) and all(row.get("status") == "CONFIG_REQUIRED" for row in attempts)
    degraded_success = any(
        row.get("status") in _SUCCESS_STATUSES and row.get("health") != "GREEN"
        for row in attempts
    )

    if expected and succeeded_now == expected and not degraded_success:
        changed = any(row.get("content_changed") is True for row in attempts if row.get("status") == "AVAILABLE")
        return "GREEN", "AVAILABLE", "LIVE_CHANGED" if changed else "LIVE_UNCHANGED"
    if expected and succeeded_now == expected and degraded_success:
        return "AMBER", "PARTIAL", "LIVE_PARTIAL"
    if config_required:
        return "AMBER", "CONFIG_REQUIRED", "CONFIG_REQUIRED"
    if usable == expected and expected:
        return "AMBER", "PARTIAL", "STALE_CACHE"
    if usable > 0:
        return "AMBER", "PARTIAL", "PARTIAL_CACHE"
    if source.get("critical"):
        return "RED", "UNAVAILABLE", "MISSING"
    return "AMBER", "UNAVAILABLE", "MISSING"


def _current_run_action(
    attempts: list[dict[str, Any]],
    merged_data: dict[str, dict[str, Any]],
) -> str:
    statuses = {str(row.get("status") or "") for row in attempts}
    origins = {str(row.get("data_origin") or "") for row in merged_data.values() if isinstance(row, dict)}
    if "AVAILABLE" in statuses:
        return "FETCHED"
    if statuses and statuses <= {"NOT_MODIFIED"}:
        return "REVALIDATED"
    if "LAST_GOOD_CACHE" in origins:
        return "LAST_GOOD_CACHE"
    if "REVALIDATED_CACHE" in origins:
        return "REVALIDATED"
    return "FETCHED" if attempts else "REUSED"


def _model_signal_metadata(source: dict[str, Any]) -> dict[str, Any]:
    if str(source.get("category") or "") not in _MODEL_SIGNAL_CATEGORIES:
        return {}
    return {
        "semantic_class": "OFFICIAL_FPL_PREDICTOR_MODEL",
        "model_author": str(source.get("name") or source.get("id") or "UPSTREAM_SOURCE"),
        "v6_computation": "NONE",
        "v6_transformation": "SOURCE_NATIVE_PRESERVATION",
    }


def _failed_attempt(source: dict[str, Any], request_cfg: dict[str, Any], exc: Exception) -> dict[str, Any]:
    return {
        "request_id": request_cfg["id"],
        "status": "UNAVAILABLE",
        "health": "RED" if source.get("critical") else "AMBER",
        "url": str(request_cfg["url"]),
        "checked_at": utc_now(),
        "error": type(exc).__name__,
        "content_changed": None,
    }


def collect_http(
    source: dict[str, Any],
    client: AcquisitionClient,
    previous: dict[str, Any] | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    request_cfgs = list(source.get("requests") or [])
    previous_data = _previous_data(previous)

    if request_cfgs:
        request_workers = min(
            len(request_cfgs),
            max(1, int(source.get("request_workers") or client.request_workers)),
        )
        attempts_by_id: dict[str, dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=request_workers) as pool:
            futures = {
                pool.submit(
                    client.fetch,
                    source,
                    request_cfg,
                    previous=previous_data.get(str(request_cfg["id"])),
                ): request_cfg
                for request_cfg in request_cfgs
            }
            for future in as_completed(futures):
                request_cfg = futures[future]
                request_id = str(request_cfg["id"])
                try:
                    attempts_by_id[request_id] = future.result()
                except Exception as exc:
                    attempts_by_id[request_id] = _failed_attempt(source, request_cfg, exc)
        attempts = [attempts_by_id[str(request_cfg["id"])] for request_cfg in request_cfgs]
    else:
        attempts = []

    data = _merge_last_good(request_cfgs, attempts, previous)
    health, availability, effective_state = _source_health(source, attempts, data)
    elapsed = round((time.perf_counter() - started) * 1000.0, 3)
    action = _current_run_action(attempts, data)

    return {
        "schema_version": 4,
        "source_id": source["id"],
        "source_name": source["name"],
        "category": source["category"],
        "adapter": source["adapter"],
        "critical": bool(source.get("critical")),
        "independence_group": source.get("independence_group"),
        "entity_scopes": list(source.get("entity_scopes") or []),
        "checked_at": utc_now(),
        "duration_ms": elapsed,
        "current_run_action": action,
        "health": health,
        "availability": availability,
        "effective_state": effective_state,
        "changed": any(
            row.get("content_changed") is True
            for row in attempts
            if row.get("status") == "AVAILABLE"
        ),
        "attempts": attempts,
        "data": data,
        "coverage": {
            "expected_requests": len(request_cfgs),
            "successful_checks_this_cycle": sum(row.get("status") in _SUCCESS_STATUSES for row in attempts),
            "downloaded_this_cycle": sum(row.get("status") == "AVAILABLE" for row in attempts),
            "revalidated_not_modified": sum(row.get("status") == "NOT_MODIFIED" for row in attempts),
            "usable_requests": len(data),
            "degraded_successes": sum(
                row.get("status") in _SUCCESS_STATUSES and row.get("health") != "GREEN"
                for row in attempts
            ),
            "truncated_attempts": sum(row.get("truncated") is True for row in attempts),
        },
        **_model_signal_metadata(source),
        "governance": {
            "data_only": True,
            "decision_authority": "NONE",
            "prediction_authority": "NONE",
            "optimizer_authority": "NONE",
            "auth_bypass_used": False,
            "values_not_invented": True,
            "last_good_cache_is_explicit": True,
            "conditional_revalidation": client.conditional_revalidation,
            "request_failures_are_isolated": True,
        },
    }


def _usable_event_live(row: dict[str, Any] | None) -> bool:
    payload = (row or {}).get("json")
    return bool(
        isinstance(payload, dict)
        and isinstance(payload.get("elements"), list)
    )


def _finalized_event_live_request(
    source: dict[str, Any],
    gw: int,
) -> dict[str, Any]:
    history = dict(source.get("finalized_event_live_history") or {})
    template = str(
        history.get("endpoint_template")
        or "https://fantasy.premierleague.com/api/event/{gw}/live/"
    )
    return {
        "id": f"event_live_gw{int(gw)}",
        "url": template.format(gw=int(gw)),
        "expect": "json",
        "validation": {"required_json_paths": ["elements"]},
        "max_body_bytes": int(source.get("max_body_bytes") or 4000000),
    }


def _event_live_timestamp(value: Any):
    from datetime import datetime, timezone

    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return stamp.astimezone(timezone.utc) if stamp.tzinfo else None
    except ValueError:
        return None


def _accept_event_live_attempt(
    request: dict[str, Any],
    attempt: dict[str, Any],
    previous: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, bool]:
    """Retain the actual source observation time; do not relabel a failed poll."""
    previous = previous if _usable_event_live(previous) else None
    previous_stamp = _event_live_timestamp(
        (previous or {}).get("revalidated_at") or (previous or {}).get("checked_at")
    )
    attempt_stamp = _event_live_timestamp(attempt.get("checked_at"))
    if previous_stamp is not None and (
        attempt_stamp is None or attempt_stamp < previous_stamp
    ):
        attempt = {**attempt, "status": "STALE_OBSERVATION_REJECTED"}
    if attempt.get("status") == "AVAILABLE" and _usable_event_live(attempt):
        row = {**attempt, "data_origin": "CURRENT_CYCLE"}
        old_digest = (previous or {}).get("sha256")
        if old_digest and old_digest != row.get("sha256"):
            row["supersedes_sha256"] = old_digest
        return row, True
    if attempt.get("status") == "NOT_MODIFIED" and previous is not None:
        row = _merge_last_good([request], [attempt], {"data": {
            request["id"]: previous,
        }})[request["id"]]
        return row, True
    if previous is not None:
        return {
            **previous,
            "data_origin": "LAST_GOOD_CACHE",
            "latest_attempt_status": attempt.get("status"),
            "latest_attempt_checked_at": attempt.get("checked_at"),
        }, False
    return None, False


def _attach_finalized_event_live_history(
    source: dict[str, Any],
    client: AcquisitionClient,
    payload: dict[str, Any],
    previous: dict[str, Any] | None,
) -> None:
    history_cfg = dict(source.get("finalized_event_live_history") or {})
    if history_cfg.get("enabled") is not True:
        return

    data = payload.setdefault("data", {})
    previous_data = _previous_data(previous)
    bootstrap = (data.get("bootstrap") or {}).get("json")
    bootstrap = bootstrap if isinstance(bootstrap, dict) else {}
    fixture_payload = (data.get("fixtures") or {}).get("json")
    fixtures = fixture_payload if isinstance(fixture_payload, list) else []
    event_rows = {
        row["id"]: row for row in bootstrap.get("events") or []
        if isinstance(row, dict) and type(row.get("id")) is int and row["id"] > 0
    }
    # Event settlement and actual fixture completion are separate facts.
    settled = {
        gw for gw, event in event_rows.items()
        if event.get("finished") is True and event.get("data_checked") is True
    }
    cached_final = {
        gw for gw in event_rows
        if (previous_data.get(f"event_live_gw{gw}") or {}).get("finalized_gw") is True
        and _usable_event_live(previous_data.get(f"event_live_gw{gw}"))
    }
    # A stale/regressed bootstrap cannot downgrade a previously settled payload.
    finished_gws = sorted(settled | cached_final)
    finality_conflicts = sorted(cached_final - settled)
    active: dict[int, str] = {}
    if history_cfg.get("current_fixture_live_enabled") is True:
        for fixture in fixtures:
            if not isinstance(fixture, dict):
                continue
            gw = fixture.get("event")
            kickoff = fixture.get("kickoff_time")
            if (
                type(gw) is int and gw in event_rows and gw not in finished_gws
                and isinstance(kickoff, str)
                and (
                    fixture.get("started") is True
                    or fixture.get("finished_provisional") is True
                    or fixture.get("finished") is True
                )
            ):
                active[gw] = max(active.get(gw, ""), kickoff)
    # The existing eight-request history budget is shared, not increased.
    max_backfill = max(1, int(history_cfg.get("max_backfill_requests_per_cycle") or 8))
    fetched = reused = 0
    history_attempts: list[dict[str, Any]] = []
    current_attempts: list[dict[str, Any]] = []
    current_fresh: set[int] = set()
    current_candidates = set(active)
    final_missing: list[int] = []

    for gw in finished_gws:
        request_id = f"event_live_gw{gw}"
        previous_row = previous_data.get(request_id)
        if gw in cached_final:
            data[request_id] = {
                **previous_row,
                "data_origin": "FINALIZED_IMMUTABLE_CACHE",
                "latest_attempt_status": "FINALIZED_CACHE_REUSE",
            }
            reused += 1
        else:
            final_missing.append(gw)

    # New current observations first; remaining capacity backfills finalized history.
    # Failed finalization retains the last provisional payload, never promotes it.
    ordered_current = sorted(active, key=lambda gw: (active[gw], gw), reverse=True)
    targets = ([(gw, False) for gw in ordered_current] +
               [(gw, True) for gw in final_missing])
    for index, (gw, final) in enumerate(targets):
        request = _finalized_event_live_request(source, gw)
        request_id = request["id"]
        prior = previous_data.get(request_id)
        if index < max_backfill:
            try:
                attempt = client.fetch(source, request, previous=prior)
            except Exception as exc:
                attempt = _failed_attempt(source, request, exc)
            attempt["gw"] = gw
            (history_attempts if final else current_attempts).append(attempt)
        else:
            attempt = {"status": "HISTORY_BUDGET_DEFERRED"}
        row, fresh = _accept_event_live_attempt(request, attempt, prior)
        if row is None:
            continue
        row["finalized_gw"] = bool(final and fresh)
        if row["finalized_gw"]:
            row["finalized_at"] = row.get("revalidated_at") or row.get("checked_at")
            fetched += 1
        else:
            current_candidates.add(gw)
            if fresh:
                current_fresh.add(gw)
        data[request_id] = row

    available_gws = [
        gw for gw in finished_gws
        if (data.get(f"event_live_gw{gw}") or {}).get("finalized_gw") is True
        and _usable_event_live(data.get(f"event_live_gw{gw}"))
    ]
    missing = sorted(set(finished_gws) - set(available_gws))
    complete = not missing and not finality_conflicts
    current_available = [
        gw for gw in sorted(current_candidates)
        if _usable_event_live(data.get(f"event_live_gw{gw}"))
        and not (data.get(f"event_live_gw{gw}") or {}).get("finalized_gw")
    ]
    core_stale = any(
        (data.get(key) or {}).get("data_origin") == "LAST_GOOD_CACHE"
        or not (data.get(key) or {}).get("json")
        for key in ("bootstrap", "fixtures")
    )
    current_status = (
        "NOT_APPLICABLE" if not current_candidates and not core_stale else
        "GREEN" if current_candidates == current_fresh and not core_stale else "AMBER"
    )
    payload["history_attempts"] = history_attempts
    payload["current_match_attempts"] = current_attempts
    payload["official_history"] = {
        "authority": "OFFICIAL_FPL",
        "surface": "EVENT_LIVE_FINALIZED_GW",
        "status": "GREEN" if complete else "AMBER",
        "finished_gws": finished_gws,
        "available_gws": available_gws,
        "missing_gws": missing,
        "fetched_this_cycle": fetched,
        "reused_finalized_cache": reused,
        "max_backfill_requests_per_cycle": max_backfill,
        "future_gws_requested": False,
        "finalized_payloads_are_immutable_cache": True,
        "finality_conflict_gws": finality_conflicts,
    }
    payload["current_match_coverage"] = {
        "authority": "OFFICIAL_FPL",
        "surface": "EVENT_LIVE_CURRENT_FIXTURES",
        "status": current_status,
        "expected_gws": sorted(current_candidates),
        "available_gws": current_available,
        "fresh_gws": sorted(current_fresh),
        "missing_gws": sorted(current_candidates - set(current_available)),
        "stale_gws": sorted(set(current_available) - current_fresh),
        "fixture_or_bootstrap_stale": core_stale,
        "shared_history_request_budget": max_backfill,
        "requests_attempted": len(history_attempts) + len(current_attempts),
        "future_gws_requested": False,
    }
    payload.setdefault("coverage", {}).update({
        "finalized_event_live_expected_gws": len(finished_gws),
        "finalized_event_live_available_gws": len(available_gws),
        "finalized_event_live_missing_gws": missing,
        "finalized_event_live_complete": complete,
        "current_event_live_status": current_status,
        "current_event_live_expected_gws": len(current_candidates),
        "current_event_live_available_gws": len(current_available),
    })
    if any(
        row.get("status") == "AVAILABLE" and row.get("content_changed") is True
        for row in history_attempts + current_attempts
    ):
        payload["changed"] = True


def collect_official(
    source: dict[str, Any],
    client: AcquisitionClient,
    previous: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = collect_http(source, client, previous)
    _attach_finalized_event_live_history(source, client, payload, previous)
    data = payload.get("data") or {}
    event_live = {
        str(gw): (data.get(f"event_live_gw{gw}") or {}).get("json")
        for gw in (payload.get("official_history") or {}).get("available_gws") or []
    }
    current_event_live = {
        str(gw): (data.get(f"event_live_gw{gw}") or {}).get("json")
        for gw in (payload.get("current_match_coverage") or {}).get("available_gws") or []
    }
    payload["semantic_class"] = "FACT"
    payload["official"] = {
        "bootstrap": (data.get("bootstrap") or {}).get("json"),
        "fixtures": (data.get("fixtures") or {}).get("json"),
        "event_status": (data.get("event_status") or {}).get("json"),
        "event_live": event_live,
        "current_event_live": current_event_live,
    }
    return payload


def collect_price_predictor(
    source: dict[str, Any],
    upstream_payload: dict[str, Any],
    previous: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Expose the verified 2026/27 Official FPL Price Change Predictor fields.

    Premier League/FPL officially documents the Price Change Predictor as a Fantasy
    feature. The predictor fields are source-native Official FPL model outputs carried
    in the Official FPL payload. Consumers must still distinguish predictor guidance
    from confirmed overnight price-change facts because the predictor is explicitly
    a guide and does not guarantee a price change.
    """
    started = time.perf_counter()
    bootstrap = ((upstream_payload.get("official") or {}).get("bootstrap") or {})
    elements = list(bootstrap.get("elements") or [])
    fields = [str(field) for field in source.get("fields") or []]
    rows = [{key: player.get(key) for key in fields if key in player} for player in elements]
    required = {"price_change_percent", "price_change_projections"}
    covered = sum(required.issubset(row.keys()) for row in rows)
    upstream_live = upstream_payload.get("health") == "GREEN"
    action = "DERIVED" if rows else "NO_DATA"

    if rows and covered == len(rows) and upstream_live:
        health, availability, effective_state = "GREEN", "AVAILABLE", "LIVE_DERIVED"
    elif rows and covered == len(rows):
        health, availability, effective_state = "AMBER", "PARTIAL", "CACHED_DERIVED"
    elif rows:
        health, availability, effective_state = "AMBER", "PARTIAL", "PARTIAL_DERIVED"
    elif previous and (previous.get("data") or {}).get("players"):
        health, availability, effective_state = "AMBER", "UNAVAILABLE", "STALE_CACHE"
        rows = list((previous.get("data") or {}).get("players") or [])
        covered = int((previous.get("coverage") or {}).get("covered_player_count") or 0)
        action = "LAST_GOOD_CACHE"
    else:
        health, availability, effective_state = "RED", "UNAVAILABLE", "MISSING"

    previous_rows = list(((previous or {}).get("data") or {}).get("players") or [])
    changed = rows != previous_rows if action == "DERIVED" and previous_rows else None

    return {
        "schema_version": 4,
        "source_id": source["id"],
        "source_name": "Official FPL Price Change Predictor",
        "legacy_source_name": source.get("name"),
        "legacy_source_identifier": source.get("id"),
        "category": source.get("category") or "market",
        "adapter": source["adapter"],
        "critical": bool(source.get("critical")),
        "independence_group": source.get("independence_group"),
        "entity_scopes": list(source.get("entity_scopes") or ["PLAYER", "TEAM"]),
        "checked_at": utc_now(),
        "duration_ms": round((time.perf_counter() - started) * 1000.0, 3),
        "current_run_action": action,
        "health": health,
        "availability": availability,
        "effective_state": effective_state,
        "changed": changed,
        "semantic_class": "UPSTREAM_MODEL_SIGNAL",
        "authority_class": "OFFICIAL_FPL_MODEL",
        "model_author": "OFFICIAL_FPL",
        "predictor_official_status": "VERIFIED_OFFICIAL_FPL_PRODUCT",
        "independent_official_product_evidence": True,
        "provenance_label": "OFFICIAL_FPL_PRICE_CHANGE_PREDICTOR",
        "v6_computation": "NONE",
        "v6_transformation": "SOURCE_NATIVE_PRESERVATION",
        "derived_from": source.get("derived_from"),
        "source_snapshot_ids": ["official_fpl"],
        "upstream_health": upstream_payload.get("health"),
        "upstream_effective_state": upstream_payload.get("effective_state"),
        "fields": fields,
        "data": {"players": rows},
        "coverage": {
            "player_count": len(rows),
            "covered_player_count": covered,
            "coverage_ratio": round(covered / len(rows), 6) if rows else 0.0,
        },
        "authority": {
            "current_price_facts": "OFFICIAL_FPL_BOOTSTRAP",
            "ownership_and_transfer_facts": "OFFICIAL_FPL_BOOTSTRAP",
            "price_change_model_signal": "OFFICIAL_FPL_BOOTSTRAP_MODEL_FIELDS",
            "official_fpl_predictor_product_verified": True,
        },
        "governance": {
            "data_only": True,
            "decision_authority": "NONE",
            "prediction_authority": "NONE",
            "optimizer_authority": "NONE",
            "source": "OFFICIAL_FPL",
            "ui_scraping": False,
            "auth_bypass_used": False,
            "values_not_invented": True,
            "inherits_upstream_freshness": True,
            "v6_authors_prediction": False,
            "current_run_action_is_truthful": True,
            "official_product_documented_by_premierleague_com": True,
            "may_be_described_as_official_fpl_predictor_product": True,
            "consumer_must_label_model_vs_fact": True,
        },
    }


def _single_dependency_payload(
    source: dict[str, Any],
    dependency_payloads: dict[str, dict[str, Any]] | None,
) -> dict[str, Any]:
    required = [str(dependency) for dependency in source.get("depends_on") or []]
    if len(required) != 1:
        raise ValueError(f"adapter {source['adapter']} requires exactly one declared dependency")
    payloads = dependency_payloads or {}
    dependency_id = required[0]
    if dependency_id not in payloads:
        raise ValueError(f"missing dependency payload: {source['id']} -> {dependency_id}")
    return payloads[dependency_id]


def collect_source(
    source: dict[str, Any],
    client: AcquisitionClient,
    *,
    previous: dict[str, Any] | None = None,
    dependency_payloads: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    adapter = source["adapter"]
    if adapter == "official_fpl":
        return collect_official(source, client, previous)
    if adapter == "official_price_predictor":
        return collect_price_predictor(
            source,
            _single_dependency_payload(source, dependency_payloads),
            previous,
        )
    if adapter == "http":
        if source.get("id") == "fotmob":
            from .fotmob_backfill import collect_fotmob
            return collect_fotmob(source, client, previous)
        if source.get("id") == "espn":
            from .espn_historical import collect_espn_history
            return collect_espn_history(source, client, previous)
        return collect_http(source, client, previous)
    raise ValueError(f"unsupported V6 adapter: {adapter}")
