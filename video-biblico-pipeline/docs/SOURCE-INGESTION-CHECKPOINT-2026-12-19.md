# BIBLR Source Ingestion Engine — Operational Checkpoint

**Checkpoint:** 2026-12-19
**Repository:** `Mayerikson/Biblr`
**PR:** [#181](https://github.com/Mayerikson/Biblr/pull/181) — open, not merged
**Branch:** `feat/source-ingestion-engine-v1`
**Current branch head:** `07fc6af212c9065f78db0759ed3c7e02eb008acf`
**Base:** `main` at the reviewed baseline `250d846719ce7e2a4428448b7326a64a920273cc`
**Last known successful baseline CI:** PR #180 post-merge CI #2362 SUCCESS.
**Current delivery status:** implementation substantially present; exact-head CI is failing one test; do not merge yet.

## 1. Purpose and architecture

Build a provider-neutral orchestration layer for Biblr's existing source collectors. It coordinates independent providers; it is not a single web scraper, a new research catalog, or an editorial-ranking engine.

V1 providers:
- `trends.rss`: Google Trends Trending Now RSS, using Biblr's existing collector.
- `alerts.rss`: explicitly registered RSS/Atom feeds, using the existing Alerts store/collector.
- `gdelt.events`: official GDELT DOC 2.0 JSON observations.
- `wikimedia.pageviews`: official Wikimedia Pageviews REST observations.

The engine reuses the existing `SafeWebFetcher`, `intelligence_registry.Observation`, SourceRegistry, CanonicalTopicRegistry, Research Discovery and SQLite state. It stores append-only run/observation records, payload hashes, request/provenance metadata and per-provider outcomes. It deduplicates using canonical identity and payload hash, isolates failures per provider, and exposes `sources collect/status/readiness`.

Network collection requires explicit `--confirm-network` on each invocation. Current bounded limits: up to 32 Trends markets technically (only 11 curated country/locale mappings accepted), 20 registered Alerts feeds, 5 GDELT queries and 10 Wikimedia pages per run. Calls are sequential; no retry storm, proxy rotation or undocumented endpoint fallback.

## 2. Transversal audit findings

- **ICS / SIRO-001:** the remembered SIRO is the documentation-only source-intelligence architecture in ICS PR #194, not a deployed search engine. Reusable ideas: source grants, quota reservations, provider benchmarking, provenance, evidence semantics and adaptive scheduling. No ICS runtime code, credentials or private data were copied.
- **Biblr:** existing collectors and canonical research contracts are the correct implementation base. The first PR draft introduced a separate observation shape and narrowed the Trends markets; both were corrected in later commits.
- **PIA:** remains frozen/read-only. Reuse its provenance and epistemic-state patterns; do not turn it into another collector.
- **AVP:** remains portfolio governance. Machine-readable active-delivery state says Biblr WIP=1 active and ICS paused; human-readable board was stale and is a separate documentation-reconciliation item. No AVP files changed.
- Removed GitHub repository search from the Biblr ingestion plan because developer repository activity is not a reliable editorial-demand signal.

Detailed audit: [SOURCE-INGESTION-TRANSVERSAL-AUDIT-2026-12-19.md](SOURCE-INGESTION-TRANSVERSAL-AUDIT-2026-12-19.md).

## 3. India and international coverage

- Biblr's original default Trends markets are `BR, US, GB, CA, AU, IN, JP`; the revised branch restores all seven.
- Four additional curated market mappings are available: `ES, MX, CN, RU`. The complete curated V1 set is `BR, US, GB, CA, AU, IN, JP, ES, MX, CN, RU`. Unsupported markets must fail closed until country/locale mapping and registry coverage are reviewed.
- India Trends RSS (`IN`, English) is included by default.
- India BigQuery Sandbox Top/Rising and region-inventory SQL templates were added. No query, export, account, project, credential or billing configuration was executed. Validate actual schema, country/region rows, partition date, bytes processed and CSV SHA-256 before writing an importer.
- GDELT is a media-coverage signal, not audience search demand. A publisher-country filter for India was explored after the last branch commit but is **not committed, not CI-tested and not part of the current PR acceptance**. If resumed, preserve `country=ZZ` in the canonical Observation and record publisher country separately; publisher location is not audience location.
- The Biblr DuckDuckGo HTML adapter is query-only; documented region parameters are for individual use and do not establish a supported application API. Brave Search supports country/language parameters but its current activation requires an API key and card. No verified no-card/R$0 country-targeted general-web-search connector is enabled.
- India marketplace/social sources remain candidates only. No scraping, dashboard extraction, undocumented endpoints or account-session reuse.

## 4. Current CI and exact blocker

Current head: `07fc6af212c9065f78db0759ed3c7e02eb008acf`.

Latest exact-head Actions attempts:
- `charon-windows`: PASS.
- `authority-worker`: PASS.
- `testes`: FAIL.

The failing job log reports **1 failed, 1033 passed, 26 subtests passed**. The single failure is in `tests/test_source_ingestion.py::test_trends_market_limit`: the test expects the market-count limit error, but the new curated-locale validation runs first and returns `selected Trends market has no curated locale mapping`.

**Smallest correction:** in `vbp/source_ingestion.py`, validate the maximum number of requested markets before validating each market's curated locale mapping. Keep both guards. Then rerun the full exact-head CI. Do not weaken or delete the test.

A prior head `3a154eb42ea1d128b1237b9d739316b6f1164ea1` passed the full suite (1,032 tests + 26 subtests) and the three CI jobs, before the additional curated-market fail-closed validation was added. The current head is not green.

## 5. Completed in this delivery

- Audited the relevant ICS, Biblr, PIA and AVP architecture and recorded reuse decisions.
- Implemented the four-provider orchestration path and per-source failure isolation.
- Reused the canonical Observation contract and existing registry/readiness logic.
- Added append-only ingestion records, payload/request hashes and deduplication.
- Restored the seven-market default and added curated locale mappings for four additional markets.
- Added India BigQuery Sandbox SQL and operational documentation.
- Added bounds for Alerts/GDELT/Wikimedia and explicit network confirmation.
- Updated the PR description and recorded the transversal audit in Biblr docs.

## 6. Remaining work, in order

1. Fix validation order for the market-count guard; preserve the curated-locale fail-closed guard.
2. Run exact-head CI and inspect all jobs/logs. Merge PR #181 only when every required check passes and review confirms the diff.
3. After merge, implement an international query planner with curated aliases per country/language, explicit locale, and abstention when mapping is unknown. Do not silently translate or transliterate.
4. Manually validate the India BigQuery Sandbox SQL and export metadata before designing an importer.
5. Design versioned source grants, quota reservations, rate-limit/backoff policy and resumable checkpoints before any recurring scheduler.
6. Re-evaluate country-targeted general web search only if an official provider offers permitted access under the no-card/R$0 constraint.
7. Perform real source captures, provenance/coverage/freshness/reliability checks and owner review before any source is marked approved.
8. Only after source readiness is proven, consider feeding observations into editorial triage. Ingestion itself must never authorize ranking or publication.

## 7. Explicitly not done / constraints

- No live source homologation or production source approval.
- No recurring scheduler, cron, adaptive run loop or quota reservation service yet.
- No OAuth, new credential, deployment, remote storage, new dependency, paid provider, billing activation or cost.
- No change to editorial ranking, Global Topic policy or publication authorization.
- ICS stays paused; PIA stays frozen/read-only; AVP stays governance-only.
- No cross-repository code or private data transfer.

## 8. Resume instructions

Resume from PR #181 and branch `feat/source-ingestion-engine-v1`, current head `07fc6af212c9065f78db0759ed3c7e02eb008acf`. First inspect the branch head and PR checks again, then fix only the validation-order regression, run exact-head CI, and continue from the ordered remaining-work list above. Do not repeat the transversal audit or rebuild the collectors.

## 2026-12-20 — PR #181: Trends market validation order

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE. PR #181 branch `feat/source-ingestion-engine-v1` resumed at `959126f0ff48251a5105e2d7a6dcdc3123b6ad54`; CI #2375 stopped at the PR-wide whitespace check in `testes`; `authority-worker` and `charon-windows` passed.
- `vbp/source_ingestion.py` checks the deduplicated market count before the curated locale mapping. Both validations still reject invalid requests before network use. No test was weakened. Removed trailing spaces in the prior checkpoint that blocked the PR-wide whitespace check.
- Reproduced the market-limit error on the original head. After the fix, `python -m pytest -o addopts='' -q tests/test_source_ingestion.py`: 15 passed. `python -m pytest -o addopts='' -q`: 1,034 passed, 26 subtests passed. `git diff --check`: PASS. Independent review: false.
- AVP canonical focus unchanged; the existing ICS/PIA transversal audit remains applicable to this validation-only fix. No cross-repository changes, new dependency, live source collection, billing or publication. BigQuery export and source approval still pending; M2-01C NOT_RUN.
- Next action: verify required GitHub Actions jobs on the exact new PR head before any merge.
