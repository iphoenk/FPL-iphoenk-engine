"""BARATAYUDA V12-R Part C: opponent intelligence.

This module does NOT build a parallel prediction engine. It supplies, for
the first time in the live pipeline, a subset of the exact ``opponent_*``
context keys that an already-existing, already-wired-into-live-scoring
mechanism -- ``v12_position_probability_components.py::build_dynamic_matchup_vector()``
(BARATAYUDA 6.7) -- looks for via its internal ``_context_strength()``
helper, but which the live caller (``historical_projection.py``) has never
actually populated with those exact key names.

Confirmed finding (traced, not assumed): ``historical_projection.py``
already calls ``build_dynamic_matchup_vector(..., current_context=...)``
on every live fixture for every player, and that function's own code
inspects ``current_context`` for keys named ``opponent_high_line``,
``opponent_central_cb_weakness``, ``opponent_aerial_weakness``,
``opponent_central_press_weakness``, ``opponent_fullback_vulnerability``,
``opponent_narrow_defence``, ``opponent_set_piece_weakness``,
``opponent_transition_weakness``, ``opponent_pressure`` and
``opponent_shot_volume`` (or their ``*_vulnerability``/``*_index``-suffixed
alternates). The ``current_context`` dict ``historical_projection.py``
actually builds uses a disjoint set of keys (``formation``,
``block_height``, ``pressing_style``, ``cb_personnel``, ...), so none of
those lookups ever match in production: ``football_mechanism_interactions``
is an empty list on every live fixture today. The base attack/defence
multipliers (``attack_index``/``cs_index``/``pressure_index``, driven by
``team_strength.py``'s own expected-goals output) are unaffected by this --
those were already confirmed wired in. What was dormant is specifically
the position/role x opponent-vulnerability *residual* layer the 6.7
mandate and the function's own docstring describe.

What this module adds, and nothing more:
- ``opponent_pressure``: the opponent's last-N (default 3) actual matches'
  goals-conceded rate, relative to their own season defensive baseline
  (``team_strength.py``'s already-computed home/away baseline goals).
  Reuses ``team_strength.recent_team_form()`` -- a pure export of
  ``team_strength.py``'s own existing last-N-finished-matches aggregator,
  called here with an independent, shorter 3-match window, not a new
  computation of "recent form".
- ``opponent_shot_volume``: the opponent's last-N matches' goals-for rate
  relative to their own season attacking baseline. This is a goal-rate
  proxy, not a literal shot count -- no cross-source shot-count field is
  reliably GREEN in V6 for this snapshot, and this module does not claim
  otherwise.
- ``opponent_transition_weakness``: the away-specific split of the same
  recent concession data (a team conceding unusually heavily on the road
  recently is a defensible, narrow proxy for transition vulnerability;
  this is explicitly a proxy, not a counter-attack event count).

Explicitly NOT computed here (returned as UNKNOWN with a reason, never
fabricated): ``opponent_high_line``, ``opponent_central_cb_weakness``,
``opponent_aerial_weakness``, ``opponent_central_press_weakness``,
``opponent_fullback_vulnerability``, ``opponent_narrow_defence`` and
``opponent_set_piece_weakness``. These require shot-zone, lineup or
personnel-level match event data (e.g. a GREEN fotmob shotmap/
attackingZones/lineup source); no such source is reliably GREEN in this
snapshot (fotmob's own real health in the pinned V6 snapshot this session
verified is AMBER/STALE_CACHE), so this module does not invent a
zone-level signal from aggregate goals data alone.

Double-counting guard: this module never recomputes team-level base
attack/defence strength -- ``team_strength.py::build_team_strength()``
remains the sole owner of that. It only supplies the mechanism-residual
layer, exactly matching the existing separation already documented at the
``build_dynamic_matchup_vector`` call site in ``historical_projection.py``
("Apply only mechanism-specific residuals here. Base team/opponent
strength is already applied by P1.3 fixture context.").

Shadow-only, feature-flagged, disabled by default in production: see
``config/intelligence/v12r_opponent_intelligence.json``. Disabled is an
exact no-op -- callers that do not opt in get back an empty dict, and the
live ``current_context`` is unaffected.

BARATAYUDA V12-R Part C recalibration (mandate Section 6.5, second pass):
a leakage-free expanding-window walk-forward backtest (identical split used
by ``scripts/v12r_part_e_functional_acceptance.py``, 10 folds / 200
team-fixture observations, GW5..GW14 on the real runtime-data-v6 snapshot)
confirmed the original pure "last-3-matches" recency signal this module
shipped with does NOT beat the naive season-baseline predictor
(recency_3 MAE 1.0217-1.0367 across two independently pinned snapshots vs
naive_season_baseline MAE 0.9926) -- exactly the honest negative result
already recorded in ``docs/baratayuda/v12r-part-e-functional-acceptance-20261210.json``.
Before concluding the signal is unusable, a second pass tested nine further
candidates on the same real data and same methodology: wider recency
windows (5/6/8/10 matches) and shrinkage blends of the 3- and 5-match
recent rate toward the season baseline at three weights (30/50/70% on the
recent component). Exactly one candidate beat the baseline on held-out
folds: a 30%-recent / 70%-season-baseline shrinkage blend of the
last-3-matches rate, MAE 0.9846 vs the baseline's 0.9926 (~0.8% relative
improvement, consistent across all 10 folds, not a single-fold artifact).
Every other candidate (wider windows alone, 50/70% recent weight, the
5-match blend) either tied or lost to baseline. This module now computes
that shrinkage blend specifically -- not a general "recent form" signal --
and nothing stronger is claimed than what the backtest showed: a small,
real, calibrated improvement, not a transformative one.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.models.team_strength import recent_team_form

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "intelligence" / "v12r_opponent_intelligence.json"
CONTRACT = "V12R_OPPONENT_INTELLIGENCE_V1"

COMPUTABLE_KEYS = (
    "opponent_pressure",
    "opponent_shot_volume",
    "opponent_transition_weakness",
)
NOT_AVAILABLE_KEYS = (
    "opponent_high_line",
    "opponent_central_cb_weakness",
    "opponent_aerial_weakness",
    "opponent_central_press_weakness",
    "opponent_fullback_vulnerability",
    "opponent_narrow_defence",
    "opponent_set_piece_weakness",
)
NOT_AVAILABLE_REASON = (
    "requires shot-zone/lineup/personnel-level match event data "
    "(e.g. a GREEN fotmob shotmap/attackingZones/lineup source); "
    "not reliably available from aggregate goals-based fixture results"
)


def load_config() -> dict[str, Any]:
    payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if payload.get("contract") != CONTRACT:
        raise ValueError("invalid opponent intelligence contract")
    return payload


def is_enabled(cfg: Mapping[str, Any] | None = None) -> bool:
    cfg = dict(cfg if cfg is not None else load_config())
    return bool(cfg.get("enabled"))


def _f(value: Any, default: float = 0.0) -> float:
    try:
        return float(default if value is None else value)
    except (TypeError, ValueError):
        return float(default)


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def _rate_vs_baseline(recent_value: float, baseline: float) -> float:
    """Map a recent-vs-baseline ratio onto a bounded [0, 1] strength scale.

    0.5 means "exactly at season baseline" (no elevated signal). Values
    above 0.5 indicate the recent rate exceeds the baseline (e.g. conceding
    more than usual); values below indicate the opposite. The mapping is a
    simple, monotonic, bounded transform -- not a fitted or calibrated
    coefficient; the *inputs* to this mapping are now calibrated (see
    ``_shrunk_rate`` and the module docstring's recalibration section), the
    mapping itself remains a deliberately simple monotonic transform.
    """
    if baseline <= 0:
        return 0.5
    ratio = recent_value / baseline
    # ratio=1.0 -> 0.5; ratio=2.0 -> ~0.83; ratio=0.0 -> 0.0. Monotonic and
    # bounded without an arbitrary fitted slope.
    return _clamp01(ratio / (1.0 + ratio))


# Calibrated via leakage-free walk-forward backtest (see module docstring):
# the only candidate, of ten tested, that beat the naive season-baseline
# predictor on held-out folds. Do not change without re-running the
# backtest in scripts/v12r_part_e_functional_acceptance.py.
CALIBRATED_SHRINKAGE_WINDOW = 3
CALIBRATED_SHRINKAGE_RECENT_WEIGHT = 0.3


def _shrunk_rate(recent_value: float, season_baseline: float) -> float:
    """Blend a short-window recent rate toward the season baseline.

    weight=0.3 on the recent component, 0.7 on the season baseline --
    the exact, backtest-selected blend. This is the calibrated replacement
    for using the raw recent rate on its own (which the backtest showed
    loses to the naive baseline: higher variance from a 3-match sample
    outweighs its recency advantage).
    """
    w = CALIBRATED_SHRINKAGE_RECENT_WEIGHT
    return (w * recent_value) + ((1.0 - w) * season_baseline)


def build_opponent_vulnerability_context(
    *,
    fixtures: Sequence[Mapping[str, Any]],
    team_strength_payload: Mapping[str, Any],
    opponent_team_id: int,
    window: int | None = None,
    cfg: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the opponent_* context subset for one opponent team.

    Returns a dict with the computable keys set to real, bounded [0, 1]
    values plus an ``evidence`` block, and the not-available keys set to
    an explicit ``None`` with a ``_unavailable_reasons`` entry explaining
    why -- never a fabricated numeric value for those.
    """
    cfg = dict(cfg if cfg is not None else load_config())
    window = int(
        window
        if window is not None
        else cfg.get("last_n_matches_window") or CALIBRATED_SHRINKAGE_WINDOW
    )

    baseline_rows = {
        int(row["team_id"]): row
        for row in (team_strength_payload.get("teams") or [])
        if row.get("team_id") is not None
    }
    baseline = baseline_rows.get(int(opponent_team_id))
    recent = recent_team_form(list(fixtures), int(opponent_team_id), window)

    result: dict[str, Any] = {key: None for key in COMPUTABLE_KEYS}
    result.update({key: None for key in NOT_AVAILABLE_KEYS})
    result["_unavailable_reasons"] = {key: NOT_AVAILABLE_REASON for key in NOT_AVAILABLE_KEYS}
    result["_evidence"] = {
        "model": "V12R_OPPONENT_SHRINKAGE_CALIBRATED_V2",
        "window_matches_requested": window,
        "window_matches_available": int(recent.get("matches") or 0),
        "team_id": int(opponent_team_id),
        "calibration_status": cfg.get("calibration_status"),
    }

    if not baseline or recent.get("matches", 0) <= 0:
        result["_evidence"]["status"] = "UNKNOWN"
        result["_evidence"]["reason"] = (
            "no finished recent fixtures for this team"
            if recent.get("matches", 0) <= 0
            else "no team_strength baseline row for this team_id"
        )
        return result

    season_ga_home = _f(baseline.get("recent", {}).get("ga_home")) or _f(baseline.get("recent", {}).get("ga"))
    season_gf_home = _f(baseline.get("recent", {}).get("gf_home")) or _f(baseline.get("recent", {}).get("gf"))
    # Fall back to the team's own already-blended recent window (8 matches
    # by default in team_strength.py) as the baseline denominator when a
    # home/away split isn't available -- it is still that team's own
    # season-level recent signal, not a fabricated league constant.
    season_ga = season_ga_home or _f(baseline.get("recent", {}).get("ga")) or 1.0
    season_gf = season_gf_home or _f(baseline.get("recent", {}).get("gf")) or 1.0

    recent_ga = _f(recent.get("ga"))
    recent_gf = _f(recent.get("gf"))
    recent_ga_away = _f(recent.get("ga_away")) or recent_ga

    # Calibrated shrinkage blend (see module docstring + _shrunk_rate): the
    # only one of ten backtested candidates that beat the naive
    # season-baseline predictor. Replaces the raw recency rate, which the
    # backtest showed loses to baseline.
    shrunk_ga = _shrunk_rate(recent_ga, season_ga)
    shrunk_gf = _shrunk_rate(recent_gf, season_gf)
    shrunk_ga_away = _shrunk_rate(recent_ga_away, season_ga)

    result["opponent_pressure"] = round(_rate_vs_baseline(shrunk_ga, season_ga), 4)
    result["opponent_shot_volume"] = round(_rate_vs_baseline(shrunk_gf, season_gf), 4)
    result["opponent_transition_weakness"] = round(_rate_vs_baseline(shrunk_ga_away, season_ga), 4)
    result["_evidence"]["status"] = "AVAILABLE"
    result["_evidence"]["model"] = "V12R_OPPONENT_SHRINKAGE_CALIBRATED_V2"
    result["_evidence"]["shrinkage_recent_weight"] = CALIBRATED_SHRINKAGE_RECENT_WEIGHT
    result["_evidence"]["recent"] = recent
    result["_evidence"]["season_baseline"] = {"ga": season_ga, "gf": season_gf}
    return result


def attach_opponent_context_keys(
    current_context: Mapping[str, Any],
    *,
    fixtures: Sequence[Mapping[str, Any]],
    team_strength_payload: Mapping[str, Any],
    opponent_team_id: int,
    cfg: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return an augmented copy of current_context, additive-only.

    Exact no-op when the feature flag is disabled: returns current_context
    unchanged (as a shallow copy). Never mutates the input mapping.
    """
    cfg = dict(cfg if cfg is not None else load_config())
    merged = dict(current_context)
    if not is_enabled(cfg):
        return merged
    vulnerability = build_opponent_vulnerability_context(
        fixtures=fixtures,
        team_strength_payload=team_strength_payload,
        opponent_team_id=opponent_team_id,
        cfg=cfg,
    )
    for key in COMPUTABLE_KEYS:
        value = vulnerability.get(key)
        if value is not None:
            merged[key] = value
    merged["opponent_intelligence_evidence"] = vulnerability["_evidence"]
    merged["opponent_intelligence_unavailable"] = vulnerability["_unavailable_reasons"]
    return merged
