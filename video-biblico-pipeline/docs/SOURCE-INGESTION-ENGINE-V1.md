# Source Ingestion Engine V1 — provider-neutral collection

**Delivery:** BIBLR-MVP2-MOTION-001 · **WIP:** 1 · **Budget:** R$ 0 incremental
**Baseline:** main `250d846719ce7e2a4428448b7326a64a920273cc` (PR #180 merged; post-merge CI #2362 SUCCESS).
**State:** implementation candidate in PR #181; exact-head CI must pass before merge. No live source homologation, provider promotion, scheduler or deployment.

## 1. Objective

Coordinate the source collectors that already exist in Biblr without creating a second research catalog, source registry, observation contract or editorial ranking engine.

This is a **source federation**, not a web-search scraper. Each provider keeps its own semantics, limits, failure boundary and provenance.

## 2. First-wave providers

| Source ID | Access | Persisted signal | Market semantics |
|---|---|---|---|
| `trends.rss` | Public Google Trends Trending Now RSS | Presence of each returned trend item | Country-specific feed. Presence/traffic label is not absolute search volume. |
| `alerts.rss` | Existing registered RSS/Atom feeds | Existing alert entries and run summary | Feed-specific; registration remains explicit. |
| `gdelt.events` | Official GDELT DOC 2.0 TimelineVolRaw JSON | Matching and monitored article counts | Optional `sourcecountry:india` (or another curated market) filters publisher country; the observation remains `ZZ`, not audience demand. |
| `wikimedia.pageviews` | Official Wikimedia Analytics Pageviews REST | Per-article daily pageviews | Page attention only; API has no audience-country field, so country is `ZZ`. |

GitHub repository search was removed after the transversal audit: repository stars/rank are developer-ecosystem activity, not a useful Biblr editorial-demand signal.

## 3. International coverage and India

Biblr's existing `trend_intelligence.DEFAULT_GEOS` is `BR, US, GB, CA, AU, IN, JP`. The source engine now reuses that exact default instead of defining a smaller independent list.

- India (`IN`) is included in the default Trends RSS collection; locale `en`.
- Japan (`JP`) is included; locale `ja` was added to the intelligence-query registry only. This does not enable Japanese content localization.
- Additional curated Trends markets: `ES`, `MX`, `CN` and `RU`; their query locales are `es`, `zh-CN` and `ru`. The full curated market set is `BR, US, GB, CA, AU, IN, JP, ES, MX, CN, RU`. Other ISO markets fail closed until a locale mapping and registry entry are reviewed.
- The default RSS list can be overridden with repeated `--geo` arguments; the existing 32-market bound remains.

**India is not yet full country-targeted web search.** The Biblr DuckDuckGo HTML adapter accepts a query only and does not set a market. India coverage in V1 means Google Trends RSS `IN`, a prepared BigQuery Sandbox Top/Rising sample, and GDELT's publisher-country filter for Indian news coverage. It does not mean India-specific general-web ranking or marketplace access.

### BigQuery international Trends candidate

Google's public international dataset documents Top 25 and Top 25 Rising terms for approximately 50 countries, with daily granularity and a rolling five-year history. Data is anonymized, indexed, normalized and aggregated. Scores are not absolute search counts and must not be compared as equal volumes across countries.

Added read-only SQL:
- `docs/sql/google-trends-in-country-top-terms.sql`
- `docs/sql/google-trends-in-country-rising-terms.sql`
- `docs/sql/google-trends-in-region-inventory.sql`
- `docs/sql/google-trends-in-region-top-terms.sql`
- `docs/sql/google-trends-in-region-rising-terms.sql`

These are Sandbox query templates only. No query, account, project, export, credential or billing configuration was accessed in this delivery. Confirm the live schema, actual country/region rows, partition date, bytes processed and CSV hash before building an importer.

### India news coverage through GDELT

The GDELT DOC 2.0 API supports the documented `sourcecountry:india` query operator. The CLI accepts `--gdelt-source-country IN` and composes that operator into the provider query. This filters the country where monitored publishers are located; it does **not** identify the audience's country or prove Indian search demand. The canonical Observation therefore remains `country=ZZ`, with the publisher-country filter preserved in details. Official operator documentation: https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/.

### Regional web search gate

- Biblr's existing DuckDuckGo adapter has no country targeting. DuckDuckGo documents `kl=in-en` for India, but says URL parameters are intended for individual use; apps/extensions must preserve branding and advertising. Do not treat the HTML endpoint as a supported regional API. Official guidance: https://duckduckgo.com/duckduckgo-help-pages/settings/params.
- Brave Search API supports country and search-language parameters, but its current quickstart requires an API key and credit card to activate; the $5 monthly credits still require payment details. The current R$0/no-card boundary blocks activation. See https://api-dashboard.search.brave.com/documentation/services/web-search and https://api-dashboard.search.brave.com/documentation/quickstart. ICS's existing adapter also does not set those parameters.
- Meesho, Flipkart/Shopsy, ShareChat and Moj remain SIRO candidate sources, not verified official API connectors. No scraping, authenticated-dashboard extraction, undocumented endpoints or account-session reuse.

## 4. Existing Biblr contracts reused

- `trend_intelligence.collect` — existing country RSS collector and canonical seven-market default.
- `alert_intelligence.collect_feed` — existing registered feed store and collector.
- `gdelt_observations.convert` and `wikimedia_observations.convert` — existing offline converters.
- `SafeWebFetcher` — existing hardened HTTPS/DNS/redirect/timeout/byte-bounded fetcher, extended to accept JSON.
- `intelligence_registry.Observation` — canonical observation fields and validation.
- `intelligence_registry.SourceRegistry` and `registry_reporting` — canonical source/topic readiness and human-review boundary.
- Existing local SQLite `State` — one database, no new database or dependency.

The ingestion table stores the existing Observation fields (source, query, country, locale, metric, unit, date window, capture timestamp, payload hash, value, coverage, series and granularity). Source-specific metadata is stored separately as detail JSON. Runs and observations are append-only and deduplicated by canonical identity plus payload hash.

The `sources readiness` command evaluates stored observations against the existing SourceRegistry/CanonicalTopicRegistry. It does not homologate sources, authorize ranking or publish content.

## 5. Bounded operation

- Network collection requires `--confirm-network` on every invocation.
- Maximum 32 Trends markets per run; only the 11 curated country/locale mappings listed above are accepted in V1.
- Maximum 5 GDELT queries, 10 Wikimedia pages and 20 registered Alerts feeds per run.
- GDELT/Wikimedia windows: 8–90 completed UTC days; default 14.
- One provider/query failure does not cancel the other selected sources.
- Strict JSON duplicate-key/non-finite-number rejection, response content-type checks and the existing safe fetcher limits remain active.
- Optional unconfigured sources return `skipped`; they do not fail the entire run.
- Calls are sequential and bounded; no automatic retry storm, parallel fan-out, proxy rotation or undocumented endpoint fallback. Per-source daily quota reservations and resumable scheduling remain a later gated slice.

### CLI

From `video-biblico-pipeline`:

```cmd
python scripts/vbp.py sources collect --source trends.rss --geo IN --confirm-network
python scripts/vbp.py sources collect --source trends.rss --source alerts.rss --source gdelt.events --gdelt-query "Dead Sea Scrolls" --gdelt-source-country IN --source wikimedia.pageviews --wiki-page pt.wikipedia:Rute --confirm-network
python scripts/vbp.py sources status
python scripts/vbp.py sources readiness --registry config/intelligence-registry.example.json --as-of 2026-12-19
```

The examples show command syntax; this PR does not execute live collection. The readiness command returns a metadata-only report and a non-zero review status while source grants, terms, evidence coverage or topic resolution remain unverified.

## 6. What is intentionally not implemented

1. No full country-aware web search provider. Current Biblr DDG adapter is query-only; Brave is gated by card/zero-cost constraints.
2. No automated BigQuery client. The Sandbox SQL pack is the zero-card path; scheduled/programmatic execution requires a separately reviewed OAuth and durable-storage design.
3. No India marketplace/social connectors. SIRO candidate names do not prove API access, terms, quota or zero-cost eligibility.
4. No adaptive scheduler. It requires versioned source grants, verified quota/reset windows, hard reservation, 429 handling and resumable checkpoints.
5. No global topic ranking changes. Existing Global Topic remains the editorial triage consumer; GDELT/Wikimedia do not silently become demand metrics.
6. No new dependency, cloud service, paid provider, OAuth credential, deployment, recurring job or spend.

## 7. Transversal audit and decisions

See [Transversal Source Intelligence Audit — 2026-12-19](SOURCE-INGESTION-TRANSVERSAL-AUDIT-2026-12-19.md).

- SIRO-001 is a documentation-only architecture reference, not a running engine. Reuse source grants, quota governance, benchmarking and evidence semantics; do not copy ICS code or commercial scoring.
- ICS remains paused; no ICS files changed.
- PIA remains frozen and read-only; reuse provenance/epistemic-state patterns only.
- AVP remains the portfolio governance authority. Its machine-readable active-delivery YAML says Biblr WIP=1 active and ICS paused; the human-readable board is stale and is recorded for separate AVP reconciliation. No AVP files changed.
- All sources remain UNVERIFIED/not_approved pending real capture, terms, coverage, freshness, reliability and owner review.
- No cross-repository code or private data was transferred.

## 8. Acceptance and next steps

- [x] Restore all seven existing Trends RSS markets, including India.
- [x] Remove the unrelated GitHub repository-search connector.
- [x] Align persistent observations with the canonical Observation contract.
- [x] Add metadata readiness through the existing registry.
- [x] Add India BigQuery Sandbox Top/Rising and region-inventory SQL.
- [ ] Pass exact-head CI and merge PR #181.
- [ ] Build the market-aware canonical query planner using curated aliases, explicit country and query language; unresolved aliases must abstain.
- [ ] Validate actual India BigQuery export and schema before importer implementation.
- [ ] Select a country-targeted web-search provider only after verified no-card/R$0 access, terms and quotas.
- [ ] Add per-source grants, quota reservations, rate-limit handling and resumable scheduling before recurring collection.

No ranking or editorial decision is authorized by source ingestion alone.
