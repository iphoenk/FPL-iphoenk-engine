from src.engines.report_materializer import (
    _analytics_acceptance,
    _full_season_history_acceptance,
)


def test_full_history_acceptance_preserves_production_gate():
    out = _full_season_history_acceptance(
        {
            "full_season_history": {
                "contract": "OFFICIAL_FULL_SEASON_PLAYER_HISTORY_V1",
                "as_of": {"planning_gw": 7, "historical_gws": [1, 2, 3, 4, 5, 6]},
                "universe": {"expected_players": 667, "covered_players": 667},
                "coverage_gate": {
                    "status": "PASS",
                    "fixture_identity_status": "PASS",
                    "all_historical_gws_finalized": True,
                    "available_gw_slots": 4002,
                    "expected_player_slots": 4002,
                    "pending_never_coerced_to_zero": True,
                    "dnp_and_blank_distinguished": True,
                    "double_gameweeks_aggregate_fixture_rows": True,
                },
            }
        },
        7,
    )
    assert out["status"] == "PASS"
    assert out["historical_range"] == "GW1-GW6"
    assert out["expected_players"] == 667
    assert out["pending_never_coerced_to_zero"] is True


def test_analytics_acceptance_separates_evidence_from_resolution_and_lock():
    out = _analytics_acceptance(
        user={
            "rows": [
                {
                    "p_start": 0.83,
                    "p_start_evidence": {
                        "signals": ["season_start_rate", "role_start_probability"]
                    },
                }
            ] * 15,
            "captaincy": {
                "captain_state": "PREPARE",
                "captain_frontier": [{"player": "A"}, {"player": "B"}],
            },
        },
        full_history={
            "status": "PASS",
            "planning_gw": 7,
            "historical_range": "GW1-GW6",
            "covered_players": 667,
            "expected_players": 667,
        },
    )
    assert out["p_start"]["evidence_status"] == "PASS"
    assert out["p_start"]["resolution_status"] == "LIMITED_RESOLUTION"
    assert out["p_start"]["resolution_audit"]["individual_evidence_rows"] == 0
    assert out["p_start"]["acceptance_layers"]["CALIBRATION"] == "NO_SETTLED_SAMPLE"
    assert out["s08_captain"]["evidence_status"] == "PASS"
    assert out["s08_captain"]["decision_state"] == "PREPARE"
    assert out["full_history"]["evidence_status"] == "PASS"

    # Operational source observability is separate from calibrated P(start).
    from src.engines.report_materializer import _bind_current15_official_context_shadow
    rows = [
        {"element": eid, "p_start": 0.83,
         "p_start_evidence": {"signals": ["player_selection_posterior"]}}
        for eid in range(1, 16)
    ]
    projections = {"players": [
        {"element": eid, "team": 1, "xmins": {"expected_minutes": 70},
         "tactical_role": {"profile": "CM", "source": "understat_normalized_exact_identity"}}
        for eid in range(1, 16)
    ]}
    snapshot = {"source_id": "official_fpl", "data": {"bootstrap": {
        "status": "AVAILABLE", "sha256": "a" * 64,
        "json": {"elements": [
            {"id": eid, "team": 1, "status": "a"} for eid in range(1, 16)
        ]},
    }}}
    shadow_rows, shadow = _bind_current15_official_context_shadow(
        rows, projections, snapshot, occurrence_bound=True
    )
    assert shadow["status"] == "OBSERVABILITY_BOUND_ADVISORY_ONLY"
    assert shadow["official_status_observed"] == 15
    assert shadow["advisory_role_profiles"] == 15
    assert shadow["calibrated_role_manager_rows"] == 0
    historic = {"all_clubs_tactical_coverage": {"clubs": [{
        "team_id": 1, "timeline": [{
            "manager_native_id": 12, "source_snapshot_sha256": "b" * 64,
        }],
    }]}}
    _, manager_shadow = _bind_current15_official_context_shadow(
        rows, projections, snapshot, occurrence_bound=True,
        retrospective=historic,
    )
    assert manager_shadow["retrospective_verified_manager_history"] == 15
    assert manager_shadow["calibrated_role_manager_rows"] == 0
    assert shadow["numeric_model_mutation"] is False
    assert [r["p_start"] for r in shadow_rows] == [0.83] * 15
    verified = _analytics_acceptance(
        user={"rows": rows}, full_history={}, projections=projections,
        official_v6=snapshot, occurrence_bound=True,
    )
    assert verified["p_start"]["source_context_shadow"]["official_status_observed"] == 15
    assert verified["p_start"]["resolution_status"] == "LIMITED_RESOLUTION"
    unbound, blocked = _bind_current15_official_context_shadow(
        rows, projections, snapshot, occurrence_bound=False
    )
    assert blocked["status"] == "UNAVAILABLE"
    assert unbound == rows
    conflict = {"source_id": "official_fpl", "data": {"bootstrap": {
        **snapshot["data"]["bootstrap"], "json": {"elements": [
            {"id": eid, "team": 2, "status": "a"} for eid in range(1, 16)
        ]},
    }}}
    mismatch, rejected = _bind_current15_official_context_shadow(
        rows, projections, conflict, occurrence_bound=True
    )
    assert rejected["status"] == "UNAVAILABLE"
    assert rejected["reason"] == "CURRENT_PLAYER_STATUS_OR_TEAM_UNVERIFIED"
    assert mismatch == rows


def test_report_architecture_binds_owned_player_minutes_evidence():
    from src.engines.report_architecture import _pstart_rows

    rows = _pstart_rows(
        {"team_value_ledger": [{"element": 11, "name": "Alpha", "position": "MID"}]},
        {"players": [{
            "element": 11,
            "xmins": {
                "start_probability": 0.73,
                "expected_minutes": 68,
                "dnp_probability": 0.11,
                "p_start_evidence": {
                    "source": "V12_PLAYER_MINUTES",
                    "signals": ["season_start_rate", "role_start_probability"],
                },
            },
        }]},
    )
    assert rows == [{
        "element": 11,
        "name": "Alpha",
        "position": "MID",
        "p_start": 0.73,
        "p_dnp": 0.11,
        "xmins": 68,
        "p_start_evidence": {
            "source": "V12_PLAYER_MINUTES",
            "signals": ["season_start_rate", "role_start_probability"],
        },
        "pstart_context_evidence": {
            "contract": "V12_PSTART_CONTEXT_OBSERVABILITY_V1",
            "role": {
                "profile": None, "source": None, "status": "UNAVAILABLE",
                "calibrated_start_signal_applied": True,
            },
            "manager": {
                "manager_id": None, "source": None,
                "status": "NO_VERIFIED_MANAGER_TIMELINE",
                "calibrated_start_signal_applied": False,
            },
            "availability": {
                "fpl_status": None,
                "official_status_observed": False,
                "authority": "UNVERIFIED",
                "normalized_gw_state": "UNKNOWN",
                "normalized_start_signal_applied": False,
                "normal_status_no_numeric_adjustment": False,
                "official_status_is_not_start_probability": True,
                "normal_status_is_not_medical_clearance": True,
            },
            "readiness": {
                "role_manager_calibration": "NOT_ESTABLISHED",
                "asof_feature_lineage": "NOT_ESTABLISHED",
                "shadow_only": True,
                "changes_to_canonical_pstart": False,
            },
        },
    }]

    from src.models.v12_pstart_context_evidence import build_pstart_context_observability
    proof = build_pstart_context_observability(
        {
            "element": 11, "status": "a", "position": "MID",
            "tactical_role": {
                "profile": "attacking-midfielder",
                "source": "understat_normalized_exact_identity",
                "decision_influence": "ADVISORY_ONLY",
            },
        },
        {
            "availability_observation": {"gw_availability": "UNKNOWN"},
        },
        {"signals": ["neutral_prior", "player_selection_posterior"]},
    )
    assert proof["role"]["status"] == "PROFILE_ADVISORY_UNCALIBRATED"
    assert proof["availability"]["normal_status_no_numeric_adjustment"] is True
    assert proof["availability"]["official_status_is_not_start_probability"] is True
    assert proof["manager"]["status"] == "NO_VERIFIED_MANAGER_TIMELINE"
    assert proof["readiness"]["changes_to_canonical_pstart"] is False

    no_observation = build_pstart_context_observability(
        {"element": 11, "status": "d"},
        {"availability_observation": {"gw_availability": "DOUBT"}},
        {"signals": ["neutral_prior"]},
    )
    assert no_observation["availability"]["normal_status_no_numeric_adjustment"] is False


def test_analytics_acceptance_historical_coverage_rolls_forward_past_gw7():
    """Part A fix: HISTORICAL_COVERAGE must not be frozen to a literal

    "GW1-GW6" comparison. Previously it read from `user["historical_coverage"]`
    (never populated anywhere -- always {}) and compared against a hardcoded
    "GW1-GW6" literal, so it was always PARTIAL regardless of real coverage,
    and would have stayed PARTIAL forever past the early-season GW7 window
    even with perfect coverage. It must now reuse the already-correct,
    dynamically-computed `full_history["historical_range_matches_target"]`
    / `full_history["all_historical_gws_finalized"]` fields instead.
    """
    base_user = {
        "rows": [{"p_start": 0.8, "p_start_evidence": {"signals": []}}] * 15,
        "captaincy": {"captain_state": "PREPARE", "captain_frontier": []},
    }
    # A late-season occurrence (GW16 planning, GW1-15 history) with fully
    # verified coverage must read PASS, not the permanently-stuck PARTIAL
    # the old literal comparison produced for any range past GW1-GW6.
    rolled_forward = _analytics_acceptance(
        user=base_user,
        full_history={
            "status": "PASS",
            "planning_gw": 16,
            "historical_range": "GW1-GW15",
            "historical_range_matches_target": True,
            "all_historical_gws_finalized": True,
            "covered_players": 667,
            "expected_players": 667,
        },
    )
    assert rolled_forward["p_start"]["acceptance_layers"]["HISTORICAL_COVERAGE"] == "PASS"

    # Genuinely unfinalized or mismatched coverage must still reject, even
    # at the same late-season range -- this is not a blanket PASS override.
    unfinalized = _analytics_acceptance(
        user=base_user,
        full_history={
            "status": "PARTIAL",
            "planning_gw": 16,
            "historical_range": "GW1-GW15",
            "historical_range_matches_target": True,
            "all_historical_gws_finalized": False,
            "covered_players": 650,
            "expected_players": 667,
        },
    )
    assert unfinalized["p_start"]["acceptance_layers"]["HISTORICAL_COVERAGE"] == "PARTIAL"


def test_gw7_history_rejects_v6_gw1_to_gw5_nominal_pass():
    source = {
        "full_season_history": {
            "contract": "OFFICIAL_FULL_SEASON_PLAYER_HISTORY_V1",
            "as_of": {"planning_gw": 6, "historical_gws": [1, 2, 3, 4, 5]},
            "coverage_gate": {
                "status": "PASS",
                "fixture_identity_status": "PASS",
                "all_historical_gws_finalized": True,
            },
            "universe": {"expected_players": 667, "covered_players": 667},
        },
    }
    out = _full_season_history_acceptance(source, 7)
    assert out["status"] == "PARTIAL"
    assert out["source_planning_gw"] == 6
    assert out["required_planning_gw"] == 7
    assert out["historical_range_matches_target"] is False
    assert "PLANNING_GW_HISTORY_RANGE_MISMATCH" in out["coverage_rejection_reasons"]


def test_gw7_history_rejects_unsettled_gw6_even_when_all_slots_present():
    source = {
        "full_season_history": {
            "as_of": {"planning_gw": 7, "historical_gws": [1, 2, 3, 4, 5, 6]},
            "coverage_gate": {
                "status": "PASS",
                "fixture_identity_status": "PASS",
                "all_historical_gws_finalized": False,
                "pending_historical_gws": [6],
            },
        },
    }
    out = _full_season_history_acceptance(source, 7)
    assert out["status"] == "PARTIAL"
    assert "HISTORICAL_GW_NOT_FINALIZED" in out["coverage_rejection_reasons"]


def test_gw7_history_rejects_legacy_missing_fixture_identity():
    source = {
        "full_season_history": {
            "as_of": {"planning_gw": 7, "historical_gws": [1, 2, 3, 4, 5, 6]},
            "coverage_gate": {"status": "PASS", "all_historical_gws_finalized": True},
        },
    }
    out = _full_season_history_acceptance(source, 7)
    assert out["status"] == "PARTIAL"
    assert "OFFICIAL_FIXTURE_IDENTITY_UNVERIFIED" in out["coverage_rejection_reasons"]
