# BARATAYUDA V6 Last 3 + Next 1 — execution checkpoint

Task: BARATAYUDA-V6-20261203. Owner mandate approved. Status: audit evidence verified; implementation in progress; not production-ready.

- Baseline main: 297b7866e5004fd45cf2f0df2201c514e0a257fa
- Baseline runtime: afe6f738e1ba6f7028c586977535992f6d6e4191
- Branch: feat/baratayuda-v6-last3-next1-20261203
- Runtime run: 46980702063 (report_prefetch, not natural).
- Manifest generated 2026-12-02T22:02:18Z. Integrity PASS, 464 checked files, 13 active sources, 675 players, 20 clubs, 380 fixtures. Official core and canonical identity GREEN; data availability AMBER; source, joins and consumer readiness RED.
- At that snapshot GW13 had nine started fixtures: five explicitly finished_provisional, four live by source flags, one scheduled. All 7,886 normalized player-match records were GW1–12; 25 rows excluded by current-team mismatch. Official current raw event_live map likewise contained GW1–12 only.
- Root cause P0: adapters.collect_official only requests finalized GW event-live; source_native._official_fpl only uses this map. It also assigns current bootstrap team to historic rows, coerces missing integer stats to zero, lacks fixture status and excludes multi-fixture aggregate records.
- League 9477: standings 58/58, 2 pages, complete; GW13 picks 58/58 disclosed, 100%, collection 2026-12-02T22:02:45Z. Individual pick validation pending.
- Provider fallback: Understat, Opta, FotMob, Vaastav. No recovery claimed. ESPN current registry is EPL scoreboard plus historical tactics; cross-competition workload not verified.
- #431 authority inspected: no mutation permitted; three consecutive natural PASS required. Current snapshot does not count.
- Branch protection main and runtime confirmed; direct protection detail returns 403 from integration. No bypass.
- Local git network DNS unavailable; connector Git objects/CI available.
- Inspected acquisition adapters, source_native, normalizer, collector, official_fpl_client, espn_historical, fotmob_backfill/tactics, rotowire_normalizer, source registry/activation/overrides, season, crosswalk inventory, identity/observation modules, publication catalog/integrity, authority contract, report consumer/official_gw_history, V12 native/analytics/minutes/tactical modules, v6 CI and natural workflow, existing P1 normalization and fixture-finality tests; further detailed provider and consumer audits pending.
- Gap classifications: final history EXISTING_VERIFIED (GW1–12, incomplete transferred players); current match MISSING; minutes/starts/performance EXISTING_INCOMPLETE (missing/null semantics); canonical fixtures EXISTING_INCOMPLETE (provisional flag/score not exposed); all competitions EXISTING_INCOMPLETE/unverified; tactical provider evidence EXISTING_INCOMPLETE; league aggregate EXISTING_VERIFIED, individual picks pending; V12 prospective current-match consumption EXISTING_NOT_CONSUMED.
- Compatibility decision: keep legacy finalized-history group unchanged in scope; expose current facts in additive disjoint group with explicit finality and provenance. No V12 scoring change. Use existing acquisition budget, existing artifact/catalog pipeline. Do not infer player historical club from current team when conflicting.
- Next action: implement bounded current event-live acquisition, fixture finality, null-aware normalization, deterministic reconciliation and synthetic regressions; verify actual CI and real-data coverage. No deployment/PR/test PASS yet.
