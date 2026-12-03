# V6 Fresh Data Platform

> **Last runtime/documentation sync:** `2026-12-03T10:22:00+07:00`  
> **Runtime contract basis:** `config/v6/schedule_policy.json` schema v6, `config/v6/source_activation.json` schema v4, `.github/workflows/v6-natural-data-ingestion.yml`, and the active `runtime-data-v6` publication model.

## Mission and authority

V6 is the repository's factual fresh-data plane. It acquires, normalizes, validates, joins, health-checks, preserves provenance, and publishes factual/evidence artifacts. It has no transfer, captaincy, chip, optimizer, xPts, xMins, Bayesian, Monte Carlo, tactical, mini-league strategy, or recommendation authority.

Official FPL is the canonical authority for Official-FPL-native player, team, fixture, price, scoring, rule, and submitted-picks facts. External providers remain separate evidence sources. V6 never averages them into hidden consensus and never fabricates missing values.

V6 never reads V3/V4/V5 runtime branches, data trees, caches, manifests, or engine artifacts. It must never import, execute, hydrate, or fall back to V3/V4/V5 runtime data.

## Current production control plane

The active hourly authority is **FPL Master Monitor V12** in ChatGPT Automation:

- timezone: `Asia/Jakarta`;
- physical cadence: every hour at `:30`;
- logical V6 core slot: current `HH:00`;
- current scheduler epoch: `CHATGPT_MASTER_V1`;
- control issue: GitHub issue `#431`;
- preferred transport: **issue title edit**;
- title marker: `FPL_MASTER_SLOT`;
- required reason: `chatgpt_hourly_master`;
- required audit marker: `FPL_MASTER_HOURLY`.

The normal full-core path is:

```text
FPL Master Monitor V12 (:30 Asia/Jakarta)
        |
        | edit issue #431 title for current HH:00 logical slot
        v
GitHub issues:edited event
        |
        v
.github/workflows/v6-natural-data-ingestion.yml
        |
        +--> hydrate last-good runtime-data-v6
        +--> classify governed chatgpt_scheduler occurrence
        +--> guard duplicate logical slot
        +--> acquire active V6 sources
        +--> runtime-control / identity / integrity validation
        +--> isolated V6 publisher GitHub App
        v
runtime-data-v6 atomic factual snapshot
        |
        v
Canonical V12 downstream analytics / report
```

Issue #431 is transport and execution trigger evidence, not methodology authority.

## GitHub schedules

There is **no recurring GitHub acquisition cron** for V6.

`config/v6/schedule_policy.json` explicitly sets:

- `github_natural_schedule.enabled = false`;
- `workflow_schedule_triggers_removed = true`;
- `scheduled_crons_utc = []`;
- `natural_schedule_redundancy_attempts_per_hour = 0`.

Former GitHub acquisition cron expressions are historical evidence only and must not be described as active production cadence.

The only scheduled GitHub V6 control workflow is:

- `.github/workflows/v6-scheduler-watchdog.yml`
- cron: minute `:50` UTC
- role: **monitoring only**
- it cannot acquire V6 data, publish `runtime-data-v6`, mutate issue #431 for a core slot, or advance scheduler proof.

`.github/workflows/v6-core-recovery-guard.yml` is `workflow_dispatch` only. It is non-recurring and may dispatch governed `manual_recovery` only when explicitly invoked and eligible.

## Invocation classes

### chatgpt_scheduler

The normal hourly full-core occurrence is triggered through issue #431 title edit and publishes `schedule_kind=chatgpt_scheduler`.

A valid scheduler proof requires the governed logical slot plus authoritative publication evidence. It is the current scheduler-health authority.

### report_prefetch

Report-prefetch is report-driven, not independently scheduled. It uses the existing V6 workflow and publisher but:

- does not complete a core operational slot;
- does not count as scheduler proof;
- does not substitute for hourly acquisition;
- may refresh exact report scopes such as authenticated personal, mini-league, live, price, or historical scope;
- remains fail-operational with respect to visible report delivery.

The current preferred report-prefetch transport is the issue #431 comment command `/v6-report-prefetch`.

### manual_recovery

Manual recovery is an explicit emergency path only:

- `workflow_dispatch`;
- confirmation phrase `RECOVER_V6`;
- repository-owner restricted;
- reuses the dedicated V6 publisher;
- `authoritative_runtime_snapshot=false`;
- does not complete a scheduled/core operational slot;
- cannot become scheduler-health proof.

## Production workflow boundary

`.github/workflows/v6-natural-data-ingestion.yml` owns the production execution path.

The `collect` job is read-only against the repository and:

1. authorizes the governed invocation;
2. hydrates the latest `runtime-data-v6` last-good snapshot;
3. classifies the invocation;
4. guards already-fulfilled logical slots;
5. runs V6 acquisition or exact-scope report-prefetch;
6. updates runtime-control evidence;
7. validates publish integrity;
8. packages one verified runtime tree.

The `publish` job is the only runtime writer. It uses the protected `v6-runtime-publisher` environment and a dedicated V6 GitHub App token, publishes atomically to `runtime-data-v6`, and verifies the exact published tree.

There is no generic workflow-token publication fallback.

## Dependency ownership

V6 runtime dependencies are pinned in `requirements-v6.lock` and installed with hash verification on the production acquisition path. V6 CI/test dependencies are pinned separately in `requirements-v6-ci.lock`. The V12/repository CI surface uses its own governed lock where applicable. Documentation must name these owned lock files explicitly because dependency ownership is part of V6 isolation and reproducibility.

## Effective source membership

Effective production membership is owned by:

1. `config/v6/source_registry.json` — source definitions;
2. `config/v6/source_additions.json` — additive definitions;
3. `config/v6/source_overrides.json` — repair/incubation overrides;
4. `config/v6/source_activation.json` — active/reference-only/disabled policy.

A source being defined in `source_registry.json` does not mean it is currently active.

Examples currently outside active acquisition include paid/access-restricted/unstable sources listed in `source_activation.json`.

### Weather

`open_meteo` is currently **disabled/retired from V6 production acquisition** with policy reason:

`RETIRED_CHATGPT_REPORT_TIME_WEATHER_NOT_V6_DEPENDENCY`

Therefore Open-Meteo must not be shown as an active V6 runtime dependency. Report-time weather may be obtained downstream when the Canonical report contract requires it; it is not a V6 data-plane authority.

## Identity semantics

Official FPL element ID is the canonical player key.

External records may participate in canonical joins only when the identity map provides a deterministic `EXACT` or `VERIFIED_MANUAL` link. Silent fuzzy matching is forbidden.

Transport/data health and join completeness are distinct dimensions. Secondary provider identity gaps may remain truthfully RED/partial without corrupting Official FPL canonical identity or blocking factual publication, provided no hard identity conflict/corruption exists.

The current runtime truth for identity must be read from:

- `data/v6/evidence/player_identity_map.json`;
- `data/v6/evidence/player_identity_coverage.json` when present;
- `data/v6/health/source_health.json`;
- `data/v6/health/publish_integrity.json`.

Do not hard-code mutable player-universe or provider-coverage counts in this document.

## Runtime publication tree

The governed runtime branch is `runtime-data-v6`.

Representative artifacts include:

```text
data/v6/
├── manifest.json
├── current/
│   ├── official_fpl.json
│   └── official_price_predictor.json
├── personal/
│   ├── current_team.json
│   ├── memberships.json
│   └── submitted_picks.json
├── mini_leagues/
├── normalized/
│   ├── canonical_players.json
│   ├── canonical_teams.json
│   └── canonical_fixtures.json
├── evidence/
│   ├── lineage.json
│   ├── latest_index.json
│   ├── resolved_registry.json
│   └── player_identity_map.json
└── health/
    ├── source_health.json
    ├── runtime_control.json
    ├── operational_slots.json
    ├── report_prefetch.json
    └── publish_integrity.json
```

The publication tree is factual/evidence output only. V6 must not publish transfer recommendations, xPts/xMins decisions, tactical scores, optimizer decisions, or mini-league strategic conclusions.

## Freshness and consumer trust

A stored GREEN label is not sufficient by itself. Consumers must evaluate current runtime evidence, including:

- current age/freshness;
- governed trigger provenance;
- `authoritative_runtime_snapshot`;
- publish-integrity status;
- exact source/registry consistency;
- canonical identity health;
- relevant source failures;
- logical-slot/scheduler evidence.

Mode-specific report freshness may be stricter than the generic V6 freshness target.

`assess_snapshot` measures `state` and `age_minutes` from the manifest publication time (`generated_at`) only. Since F01 it states this explicitly: `freshness_basis` is `PUBLICATION_TIME_ONLY` and `source_time_semantics` separates `publication_generated_at` and `checked_at` from `source_acquired_at` / `source_published_at`. The manifest carries no authoritative source times, so those two are `null` with `source_time_status` `UNKNOWN`; they are never reconstructed from fetch or publish timestamps. A republished old source therefore still shows FRESH, and consumers must not read FRESH as source freshness. The 90-minute limit and 5-minute clock skew are unchanged.

A degraded secondary source must degrade only the affected claims. It must not erase healthy Official FPL facts or force a due report to disappear.

## Runtime branch governance

`runtime-data-v6` is a publication branch, not a development branch.

Normal publication is performed only by the governed dedicated V6 publisher integration/app. Manual human writes or generic workflow-token writes are not part of the accepted production path.

## V6 and V12 boundary

```text
Official / factual providers
        |
        v
V6 factual acquisition + validation + publication
        |
        v
runtime-data-v6
        |
        v
Canonical V12
  - Gate0
  - Bayesian / event models
  - P(start) / xMins
  - tactical / role
  - fixture adjustment
  - price interpretation
  - full-universe search
  - package / XI / bench / CVC
  - Monte Carlo when supportable
  - mini-league overlay
  - WAIT / PREPARE / ACT
        |
        v
Visible report
```

V6 tells V12 what is factually supportable. V12 owns interpretation and decision logic.

## Documentation synchronization

This file is a runtime projection, not a runtime authority.

Whenever scheduler ownership, trigger transport, V6 workflow behavior, source activation, runtime publication, recovery semantics, authority boundaries, or production governance changes, this document and any affected README/architecture document must be updated in the **same pull request**.

Every PR must carry the timestamp and documentation-sync metadata defined in `docs/REPOSITORY_DOCUMENTATION_SYNC_POLICY.md`. Repository governance enforces the contract.

## League membership context (F02)

`build_league_membership_context` (report_plane/league_prefetch.py) turns official standings pages into `FPL_LEAGUE_CONTEXT_V1`: unique members, coverage (`COMPLETE`/`PARTIAL`/`EMPTY` with reasons), rank ties and provenance. Membership is `CURRENT_AT_OBSERVED_AT`; joins/leavers are computed only against an explicit baseline and are otherwise null (`NO_BASELINE_EVIDENCE`), so a current membership is never presented as historical. Pages from another league, repeated pages and an empty page that still claims a next page make coverage `PARTIAL`. `fetch_all_standings` now de-duplicates entries and stops on a repeated or premature-empty page instead of running to the page cap. No Awards utility or forecast is computed here.

## Provider identity regression coverage (F03)

`tests/test_data_platform_identity_field_coverage.py` pins that provider joins are anchored on the official FPL `code`: duplicate display names across clubs, club moves, reused element ids in a new season and Unicode names (for example "Groß") never create or move a link; unconfigured external players are not fuzzy-mapped; a conflicting existing link or a duplicated official code fails closed; and a missing `coverage_ratio` is never read as full coverage. No production code changed for F03 because none of these behaviors were reproducible as defects.

## Official event context (F04)

`official_event_context(bootstrap_event, fixtures, as_of=...)` (report_plane/official_gw_history.py) returns `OFFICIAL_FPL_EVENT_CONTEXT_V1`: per-fixture ids, status, `checked`, coverage and an `observation_class`. A finished event that is not `data_checked` is `PENDING_CHECK`, never final; some-but-not-all finished fixtures is `PARTIAL_FINALITY`; `fixtures=None` (failed fetch) is `UNAVAILABLE` with unknown counts, while `[]` is a valid `BLANK_GAMEWEEK`. Postponed fixtures are listed separately; a double gameweek keeps two fixture entries per team; malformed, duplicate or other-event rows are rejected one by one and make coverage `PARTIAL`. Facts observed at or after the deadline are `RETROSPECTIVE_POST_DEADLINE_FACTS`, never prospective, and fixture ids do not depend on the timezone of `as_of`. It is a pure function: it triggers no backfill and has no consumer yet.

## Resilience evidence and consumer impact (F06)

`classify_evidence` (observability/current_health.py) classifies proof checks as tri-state: all `True` is `VERIFIED`; any check that ran and found the evidence absent is `MISSING`; any check that could not run or an incomplete proof (`None`/absent) is `UNKNOWN`. Failed or incomplete evidence collection is never reported as `MISSING` or `VERIFIED`. `consumer_impact` states which capability survives which failure: a report-plane outage does not invalidate official facts that were validated on their own, and direct fallback is only eligible when the facts are not usable. The chaos matrix (`tests/test_data_platform_wave3_chaos_matrix.py`) now also covers source 429/timeout, a stale cached source, a missing manifest, a partial publish, a corrupt manifest, a readback digest mismatch, and report-plane outage with valid facts, all with fixtures: nothing dispatches workflows, refreshes credentials or touches production.

## Dashboard facts projection (F05)

`build_dashboard_facts_projection(validated_snapshot, allowlist, *, now)` (publication/dashboard_facts_projection.py) returns `FPL_V6_DASHBOARD_FACTS_V1`, an allowlisted facts-only view: only the sections `health`, `identity`, `coverage`, `provenance` and `official_facts` can be requested, and only the listed fields are copied. A forbidden field name (picks, plans, tokens, scheduler control, licensed/raw provider data) or a secret-like value inside requested content raises `ProjectionBoundaryError` with a message that never contains the value. The core `status` (`FRESH`, `STALE`, `INVALID`, `IDENTITY_UNVERIFIED`, `UNKNOWN`) depends only on the validated snapshot, never on optional news. The role carries zero authority and `publication.public_export` is `false`. It is pure (no network, no logging) and is a schema/fixture boundary only: it is not wired into `artifact_catalog` or any workflow and does not export anything.

## BARATAYUDA candidate contract (not deployed)

The existing Official FPL acquisition budget is shared by finalized history and started, unsettled gameweeks. Normalized `player_matches` remains the legacy finalized group; `current_player_matches` is opt-in, disjoint and provisional/live. Use only `completed_match_fact_eligible` for completed current statistics; stale pre-completion observations are ineligible. Exact fixture and player identities are retained; historical club membership is not proven by bootstrap. Ambiguous aggregate and unresolved club groups are explicitly separate. Canonical fixture rows expose source flags, scores and status; team index lists chronological last three and future scheduled fixture as of the fixture observation. Null means unsupported/missing, not zero. No tactical predictions or decision logic are introduced. Non-EPL coverage and provider recovery remain unverified.

Provider follow-up: Vaastav merged CSV per-request decoded cap 4 MB (no request count increase). ESPN recent 21-day club competition observation shares the existing historical daily/cycle budget; one scoreboard scope per cycle, bounded summaries, source-native IDs, explicit missing minutes, no canonical FPL join, no international or full-season completeness claim. Real provider responses remain to be verified.

The read-only completed-player fact view admits only explicit observation-time-eligible completed facts; same-key final records take precedence, same-status conflicts fail closed. The player index exposes actual appearances and zero-minute observations separately from the team fixture index, with current club explicitly not historical match membership. No V12 prediction, weighting, or tactical scoring is performed.
