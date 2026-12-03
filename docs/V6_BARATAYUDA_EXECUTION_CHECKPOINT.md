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

## Implementation checkpoint (candidate, not production)

Commits: 7de6ab805026742fa690d9274d2e40342e42302f (bounded current acquisition); 506e3e282b6f3d9e8ea64af6f974fb9feda902be (normalized facts and fixture index). Subsequent commit adds observation eligibility, conflict rejection, freshness-aware next fixture, tests and documentation. No CI result yet. Baseline provider evidence: Understat league HTTP 200 invalid payload and POST 405; Opta 403; FotMob 401 (60 cached GW1–6 match details); Vaastav merged_gw HTTP 200 decoded body truncated at 1 MB, other three requests 304. No provider recovery claimed. Historical appearance coverage: 412/675 at least three, 50 one or two, 213 zero-only. Raw fixture last-three/next coverage 20/20. Barnes 453, Groß 124, Verbruggen 109 official identities confirmed; GW13 facts absent from baseline. Next: open PR, inspect exact-head CI, resolve failures, verify governed review and deploy only if eligible. All-competition and identity-specific tactical gaps remain open.

## P0 release and follow-up

PR #1214 merged to main ad470a214e6639c026031cda343490beb8c702c7 after exact-head verify success, 911 V6 regression tests and 23 chaos tests passed; governance run 47025272939. Runtime publication not verified. Follow-up branch feat/baratayuda-v6-source-coverage-20261203 extends the existing ESPN historical request budget to recent club competitions and normalized native observations, and repairs observed Vaastav decoded body truncation with bounded 4 MB per-request cap. No live recovery, international coverage or canonical ESPN identity asserted. Next: run follow-up CI and validate real runtime artifacts.

## Consumer follow-up

PR #1215 merged to main 6de9e27245747d18638cde40d22858378d3bed9c; exact-head CI 916 V6 tests plus 23 chaos tests passed. Provider/runtime acceptance pending. Independent SHA256 checks on four baseline catalog files passed. Branch feat/baratayuda-v6-consumer-facts-20261203 adds read-only completed factual view, last-three appearance and zero-minute indexes, and fail-closed reconciliation tests. No V12 decision changes. Next: CI, governed release, actual runtime validation.

## Runtime revalidation and targeted recovery candidate

Last runtime/documentation sync: 2026-12-03T15:36:00+07:00

Runtime 0e949a1de32b0451f7552ea01f599a4ddb6ed0fd (run 47045981175, report-prefetch) publishes 467 checked files with PASS integrity, 677 players, 20 teams, 380 fixtures, 7,886 final legacy rows, 607 eligible provisional GW13 rows and 25 unresolved historical-club rows. All 20 teams have three completed fixtures and one next fixture; 414 players have at least three observed actual appearances. Vaastav transport recovered (three 304 responses, merged_gw 200); Understat 200 invalid/405, Opta 403, FotMob 401 remain degraded. ESPN recent scoreboard HTTP 400 and zero current competition scope observations; candidate adds bounded single-day fallback on 400 only, explicitly incomplete requested window, retention of previously verified native completed summaries, and final-over-conflicting-provisional reconciliation. No new provider or budget, schedule, identity admission, privacy or V12 scoring changes. Candidate not deployed; CI and live verification required. Natural ledger remains RED, last natural proof October 16 UTC, 1/3 consecutive passes. No report-prefetch counted as natural.

## Incremental freshness repair candidate

Last runtime/documentation sync: 2026-12-03T21:20:00+07:00

PR #1217 merged as c1d5f912fa8d1375b072be2db9b8dd296f8786af. Post-merge V6 CI and governance passed. Controlled manual recovery run 47122391466 published runtime 3963f54d68d77368b27c56a86bfceea180083b95 with 467 checked files and integrity PASS, but source runtime, external identity joins and consumer readiness remained RED. ESPN single-day UCL response HTTP 200 produced no relevant completed events. The existing HH:30 ChatGPT automation was repaired to restore governed issue #431 title edit; no natural scheduled occurrence has yet been observed after that edit. The present candidate retains source-native daily scoreboard snapshots across cycles and checks their actual observation age. After a range HTTP 400, it scans missing dates in the existing lookback window using the same per-cycle and daily request budgets, without treating an old cache as fresh or declaring a partly scanned window complete. A daily 401/403/429 is not retried within that calendar day. No canonical ESPN join or player minutes are inferred. Local relevant V6 suite: 970 passed; CI, governed release and live acceptance remain pending for this candidate. Rollback: governed revert.

## Live follow-up and clock-skew correction

Last runtime/documentation sync: 2026-12-03T21:35:00+07:00

PR #1218 merged to main b1edd23e22ae1be8af6a5262a0f9df72cbad9400; post-merge V6 CI passed. Controlled manual run 47127968231 published 467 checked files with integrity PASS. ESPN EPL range returned HTTP 400; bounded one-day fallback returned HTTP 200, with one of 22 requested days observed. First live artifact exposed a small clock skew: the HTTP response checked_at is seconds later than the acquisition cycle's captured now, so the scope incorrectly labelled the successful same-day observation stale. Follow-up candidate allows at most two minutes of in-cycle timestamp skew, while keeping the 90-minute age cap and explicit incomplete requested-window status. A regression covers this exact case. The 21:30 natural ChatGPT run completed without editing issue #431; the same automation prompt now explicitly requires a GitHub update_issue mutation on its next genuine HH:30 occurrence and must report the actual tool error if unavailable. That run has not been counted as natural proof.
