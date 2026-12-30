# M2-01B — BigQuery Sandbox: read-only Google Trends evaluation

**Delivery:** BIBLR-MVP2-MOTION-001 · **WIP:** 1 · **Budget:** R$ 0 incremental
**Baseline:** `b7b291cefae02b7b7dbd86a329bb1ce1f1e40c12` (main, PR #177 merged; CI #2345 SUCCESS).
**State:** preparation only. No BigQuery account, project, query, credential, API, billing account, table, or external service was activated by this change.

## 1. Decision and purpose

Use Google's public international Trends dataset as the next zero-cost candidate for country-scoped discovery. This is complementary to the existing manual Google Trends CSV/RSS adapters, not a replacement for them.

Google documents the public dataset as anonymized, indexed, normalized and aggregated. The international tables cover approximately 50 additional countries, provide Top 25 and Top 25 Rising terms, refresh daily, and include a rolling five-year historical window. The query must filter the `refresh_date` partition and country/region to constrain scanning.

- Official dataset guide: https://support.google.com/trends/answer/12764470
- International dataset announcement and example query: https://cloud.google.com/blog/products/data-analytics/international-google-trends-datasets-in-bigquery
- BigQuery Sandbox: https://docs.cloud.google.com/bigquery/docs/sandbox
- Google Trends data FAQ and normalization: https://support.google.com/trends/answer/4365533
- Export and attribution: https://support.google.com/trends/answer/4365538
- Public datasets pricing: https://docs.cloud.google.com/bigquery/public-data

**Important interpretation:** Trends values are sampled, anonymized, aggregated and normalized. An index/score is not an absolute search count. The same score in two countries does not mean the same number of searches. Keep each provider metric, market, region and period separate; never sum raw scores across countries or providers. BigQuery `score`, `rank` and `percent_gain` are retained as provider-native fields, not treated as interchangeable measures.

## 2. Zero-cost boundary

The BigQuery Sandbox is documented to work without a Google Cloud billing account or credit card. Its documented limits include 1 TiB of query processing per month and 10 GiB of lifetime storage; sandbox tables and partitions expire automatically after 60 days. We do not need to store anything in BigQuery.

1. Open BigQuery Studio while signed in to the Google account you choose.
2. Use the **BigQuery Sandbox** path. Do not link or enable a billing account, add a payment method, or select an upgrade.
3. If the interface requests billing activation or a card, stop; do not proceed.
4. Run only the read-only `SELECT` statements below. Do not create datasets/tables, use DML, streaming, transfers, scheduled queries or other paid services.
5. In query settings, set a maximum billed/processed-bytes guard of 1 GB if the UI exposes it. If the query estimate exceeds that guard, stop and inspect the partition and geography filters; do not raise the guard as a workaround.
6. Export the result grid to CSV locally. No Biblr runtime network collector or Google API client is enabled by this work.

The Sandbox's free quota is a documented ceiling, not a reason to run broad scans. Each query filters one `refresh_date` partition, restricts one country (`BR` or `IN`), selects explicit columns and returns at most 25 result rows (inventory queries are capped at 100).

## 3. Query sequence

Run each SQL file separately in BigQuery Studio:

1. `sql/google-trends-br-region-inventory.sql` — identify the actual region codes available for Brazil for the selected refresh date.
2. `sql/google-trends-br-country-top-terms.sql` — attempt the national aggregate rows (`region_code` and `region_name` both NULL).
3. `sql/google-trends-br-country-rising-terms.sql` — same scope for rising terms.
4. If the country-level query returns no rows, do not convert that absence into zero demand. Choose an actual region code returned by step 1 and replace the placeholder in:
   - `sql/google-trends-br-region-top-terms.sql`
   - `sql/google-trends-br-region-rising-terms.sql`

The Brazil region queries deliberately require a code returned by the inventory query; they do not assume a state-code convention. A regional result is evidence for that region only, not for all of Brazil.

### India pilot (new)

Run the following separately in the same Sandbox session:

1. `sql/google-trends-in-country-top-terms.sql` — national Top 25, if the dataset exposes national rows.
2. `sql/google-trends-in-country-rising-terms.sql` — national Top 25 Rising, if exposed.
3. `sql/google-trends-in-region-inventory.sql` — discover actual India region codes.
4. If national rows are absent, do not convert absence into zero demand. Choose a region code returned by step 3 and replace the placeholder in:
   - `sql/google-trends-in-region-top-terms.sql`
   - `sql/google-trends-in-region-rising-terms.sql`

Do not assume the inventory contains every Indian state or that a region code follows a familiar naming convention. A regional result is evidence for that region only. The India queries are prepared, not executed; actual row availability and schema remain NOT_RUN.


The exact public tables are:
- `bigquery-public-data.google_trends.international_top_terms`
- `bigquery-public-data.google_trends.international_top_rising_terms`

The first table query exports `refresh_date, week, country_code, country_name, region_code, region_name, term, score, rank`. The rising table additionally exports `percent_gain`. If the live schema differs or a column is unavailable, stop and record the schema returned by BigQuery; do not silently drop or rename fields.

## 4. Capture and provenance

For each exported CSV, preserve the original file privately and record:

| Field | Required value |
|---|---|
| Provider/table | Exact fully qualified BigQuery table |
| Query | Exact SQL text actually executed, including any region-code replacement |
| Query SHA-256 | Hash of the exact saved SQL text |
| Payload SHA-256 | Hash of the exported CSV bytes |
| Country | Exact `BR` or `IN`, plus returned `country_name` |
| Region | Exact returned `region_code` and `region_name`, or explicit national NULL scope |
| `refresh_date` | Source partition date returned by the dataset |
| `week` | Historical period returned by the dataset; do not substitute capture time |
| Captured at | Actual export time in ISO 8601 with offset, e.g. `2026-12-19T09:30:00-03:00` (example only) |
| Rows / bytes | Actual exported row count and BigQuery bytes processed shown by the UI |
| Access mode | BigQuery Sandbox; no billing account/card linked |
| Schema | Exact column names and types shown by the live table/result |

Windows CMD hash examples (replace paths with the real files):

```cmd
certutil -hashfile "C:\private\trends-in-country-top-terms.csv" SHA256
certutil -hashfile "C:\private\google-trends-in-country-top-terms.sql" SHA256
```

Keep the original CSV, exact SQL and capture notes together in a private local folder. Do not commit raw exports, private feed URLs, credentials or account details to this public repository. Google asks users to attribute reused Trends information to Google Trends and to comply with Google's Terms of Service.

## 5. How this enters Biblr

This is a source-discovery sample, not an editorial ranking:

- Keep the original table, country, region, refresh date, week, query, native score/rank and payload/query hashes.
- Preserve missing rows and NULL fields as unknown; never synthesize zeroes or infer country-level coverage from a region-level sample.
- Do not merge BigQuery score, manual CSV relative indices, RSS presence, Wikimedia pageviews or GDELT media counts into one raw score.
- The current source registry entry `trends.bigquery` remains `UNVERIFIED` / `not_approved`; India is a candidate market, not a homologated production source. A successful Sandbox query does not itself verify source coverage, rights, operational reliability or permission for production collection.
- The existing `vbp.trend_observations` converter is for Google Trends UI historical CSV/RSS. BigQuery exports have a different row contract; do not feed them into that converter. Implement a dedicated adapter only after inspecting the first actual export and its exact live schema.
- M2-01C remains NOT_RUN until real evidence is converted, provenance/terms/coverage reviewed, and canonical topic identity is resolved. An unresolved term is not a candidate winner.

## 6. Acceptance and rollback

**PASS** when the Sandbox runs the bounded query without billing activation, returns an actual country/region-scoped CSV, the exact query and payload hashes are recorded, and the result schema is preserved.
**BLOCKED** if Sandbox access requires billing/card, the table/partition is unavailable, the query exceeds the 1 GB guard, or the source returns an unrecognized schema.
**NOT_RUN** until the owner executes the query in the account-controlled Sandbox; this session cannot access the owner's Google Cloud console.

Rollback: remove the SQL/runbook files. No runtime code, database, credential, cloud resource, recurring job, dependency or provider configuration changes.

## 7. Fresh transversal audit

| Project | Evidence refreshed | Decision for this slice |
|---|---|---|
| Biblr | `vbp/intelligence_registry.py`, `vbp/registry_reporting.py`, `vbp/trend_observations.py`, `docs/DEVELOPMENT-CYCLE.md` | Reuse existing registry and fail-closed readiness. Do not force BigQuery's distinct row schema into the UI CSV adapter before a real export. |
| ICS | `src/affiliate_automation/studio/marketplace_trends.py` at `4076a1044e555706259d3317003d157f273d2497` | Its Mercado Livre Trends adapter is authenticated, explicitly gated and commercial-marketplace-specific. Reuse only the principle of bounded, source-specific signals; no code, token, data or provider is transferred. ICS remains paused. |
| PIA | `archive/v0.1.1/Portfolio-Intelligence-Agent-v0.1.1/docs/OPPORTUNITY-LEARNING-SPEC.md` at `d09aad50e5fc128c3cb2f22fdd12604f003c3605` | Reuse sanitized Learning Pattern and no automatic promotion; unknown evidence stays unknown. PIA remains frozen; no code or raw data is copied. |
| AVP | `portfolio/active-delivery.yml` at `ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f`, `portfolio/EXECUTION_BOARD.md` at `2f2e3beb52ce08b923cf473768d2f4bba9dd3cd0`, focus lock at `834ca42f3012f35e2bc30bdc60d0e442692a9c8f` | WIP=1 unchanged: Biblr active, ICS paused, PIA frozen. No second delivery or portfolio-state edit. |
| External | Google Trends dataset guide, BigQuery Sandbox docs, FAQ and export/attribution guide (links above) | Sandbox is the zero-card path; one-partition read-only queries selected. No paid service, API, scraper, new dependency or third-party code. |

**Measured:** repository baseline and cross-project file SHAs; PR #177 and CI #2345 status.
**Not measured:** live BigQuery access, bytes processed, query result, source coverage, legal review and editorial performance.
**Independent review:** false (single-agent implementation/review).
**Next action:** run the bounded Brazil and India Sandbox queries separately, return the real CSV(s) plus capture metadata, and implement/test the dedicated BigQuery adapter only against the actual export schema.
