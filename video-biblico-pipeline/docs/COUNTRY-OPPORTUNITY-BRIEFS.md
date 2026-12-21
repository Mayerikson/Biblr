# Country opportunity briefs (offline)

This first integration connects validated country-list replay to the existing
editorial opportunity assessment. It accepts any subject; the application
does not preselect a market niche or production theme.

## Two modes

`sources country-opportunities` reads the same bounded local Wikimedia country
fixtures as `sources country-discovery`. It generates a review queue:
registered canonical topics are grouped by curated aliases while unresolved
or ambiguous pages remain independent review candidates. Provider rank and
approximate pageviews remain attached to each exact edition/page/country. The
queue is deterministic and paginated by identity, never relevance or views.

Adding `--topic` accepts a free-text owner proposal, whether or not it appears
in discovery, and `--locale` chooses its curated alias locale (default pt-BR).
An exact uncurated title can surface an identity-review suggestion but does
not prove the topic. An unlisted, unresolved, or ambiguous proposal receives
a report with unknown evidence, not a zero score or negative recommendation.
A canonical proposal links to a matching discovery candidate even if that
candidate falls outside the selected page of results.

Both modes use the same versioned `editorial_opportunity.assess_topic`
contract. The current source is unhomologated and provides only censored,
same-day attention. Accordingly the normalized dimensions remain empty, the
index is null, confidence is unknown, and the advisory action is
`RESEARCH_MORE`. Each brief lists the evidence needed to reconsider the
assessment. There is no automatic claim that a candidate merits production.

## Example local invocation

With a directory of locally available read-only country fixtures for the
chosen day (see `WIKIMEDIA-COUNTRY-DISCOVERY-PILOT.md`):

```text
python scripts/vbp.py sources country-opportunities --as-of 2026-12-20 --replay-dir fixtures --captured-at 2026-12-20T12:00:00+00:00
python scripts/vbp.py sources country-opportunities --as-of 2026-12-20 --replay-dir fixtures --captured-at 2026-12-20T12:00:00+00:00 --registry config/intelligence-registry.example.json --topic "Tema de minha escolha" --locale pt-BR --limit 10
```

The date and capture timestamp are example inputs, not evidence of actual
capture. No fixture files are created by this command; the caller supplies
them. Missing or invalid country data produce a partial replay (exit code 3)
and unknown evidence. A complete syntactically valid replay returns exit code
0, even though editorial data are insufficient for ranking. Invalid arguments
return exit code 2. No configured State, network, live provider, database
write, approval or publication is involved.

Run `python -m unittest discover -s tests -p 'test_country_opportunities.py' -v`
for synthetic tests of both modes, missing/corrupt data, exact identity,
pagination, metric separation and CLI boundaries.

## Next integration

Connect distinct reviewed demand and time-series signals, bibliographic
candidates, competitive evidence and an explicit target-audience profile.
Only comparable eligible dimensions can enter the existing score; evidence
coverage and risk remain distinct. The consultation must not convert a
bibliographic record count into popularity, or treat third-party pageviews
as the actual audience. Until these prerequisites are present, neither the
discovery order nor the owner's proposal is a recommended video topic.

## Evidence projection (local, optional)

The same candidate card can now include a local observation bundle using
`--observations <bundle.json>` and/or an existing one-shot pilot receipt
using `--pilot-db <existing-state.sqlite3> --pilot-as-of YYYY-MM-DD`. Provide
a curated `--registry` for either input. The pilot date is the original
plan date, not the date of a later report. No transport, retry, network
approval, database initialization or mutation is triggered.

The pilot verifier validates the ledger and artifacts before projecting the
same verified bytes into cards. The normal receipt CLI remains count-only.
Wikimedia raw bytes are reverifiable; Crossref normalized candidates are
checked against their receipt, but the original payload is not retained.
Bibliographic relevance requires review; bibliographic counts never express
demand. A pilot query attaches only via the exact, unambiguous curated
Wikipedia article alias in the appropriate locale, not a guessed title or
an assumed pilot topic ID. Unmatched evidence is counted, not scored.

Temporal groups preserve exact source, query, country, locale, metric, unit,
series identity, payload hash, capture time and granularity. Two or more
adjacent complete windows with valid values and supported semantics are
structurally comparable; gaps, overlaps, unknown metrics and missing or
invalid values remain explicit. Independent exports, markets and editions
are never summed. Wikimedia remains global-edition attention (ZZ), not
market demand. Trends relative search interest is not absolute volume.
Observation bundles are metadata-only, not independently verified capture
receipts. A structurally comparable series is not source homologation.
Readiness and score remain distinct; no dimensions are normalized yet.

The report may include local topics and bibliographic metadata. Keep the
runtime output and capture files private; do not commit them. The standard
CLI exit code still describes the geographic replay, not editorial readiness.
No provider change or collection is included. Next integration: assess
source eligibility using real comparable market evidence and reviewed
factual relevance before constructing normalized dimensions.

## Operator review of the already consumed pilot

When the existing private pilot State is available but country fixtures are
not, run from the pipeline root:

```text
python scripts/vbp.py sources pilot-opportunities --as-of 2026-12-20
```

Use the original pilot plan date, not today's date. The command resolves the
configured existing workspace in the same way as `pilot-receipt`, opens the
ledger and verified capture artifacts read-only, and does not create State,
dispatch, retry, or require a geographic fixture. Exit 0 means receipt PASS,
3 means verified partial receipt, and 2 means missing or invalid evidence.
None means an editorial ranking is ready.

The two pilot subjects are explicitly review subjects, not suggested themes.
The summary distinguishes complete edition-specific daily windows, missing
captures and bibliographic candidate counts; no demographic market is
inferred. It does not emit captured titles, DOI, raw view values, local paths
or capture hashes. To evaluate a free proposal, add `--topic "Tema de minha escolha"`;
optional `--registry <curated-manifest.json>` and `--locale pt-BR` enable exact
curated identity links. An unlinked proposal remains unknown, not rejected.
Keep private registry contents and self-chosen unpublished topics private
when sharing even a summarized report.

Read the report alongside the existing full local country briefs when
appropriate. Source suitability, factual relevance, actual market demand,
competitive evidence and target audience are still pending. The previous
one-shot ledger remains consumed; never rerun it to obtain a summary.

## Review persisted market trends (offline)

`sources market-opportunities` opens an existing Biblr State in SQLite
read-only mode. It reuses the source ingestion ledger's `trends.rss`
observations and the same editorial assessment, rather than running another
collector or importing CSV.

```text
python scripts/vbp.py sources market-opportunities --as-of 2026-12-20
python scripts/vbp.py sources market-opportunities --as-of 2026-12-20 --country BR --country US --topic "Tema de minha escolha"
```

Select up to two supported markets, default BR/US (technical review defaults,
not a commercial audience decision). Optional `--registry` supplies curated
topic identities; `--locale` specifies the proposal locale. Up to 50 cards,
default 20, in identity order, never relevance order. The report uses the
latest stored exact UTC snapshot at or before the requested calendar date;
it rejects ambiguous hashes and invalid observation contracts, and never
mixes snapshots. At most 500 observations per country are accepted.
Snapshots can have different ages; the report shows age and coverage.

Feed membership indicates a term was listed in a limited trending-query
feed, not absolute search volume. Missing terms, unidentified translations,
missing snapshots and invalid snapshots are unknown, not zero demand.
Uncurated text matches are suggestions for identity review only.
Provenance is persisted metadata, not raw capture verification. Even when
both snapshots exist, recommendation and normalized score remain unavailable.
Exit 0 means all requested snapshots are available, 3 incomplete snapshots,
2 invalid arguments/State. No API request, SQLite creation, or collection
is issued. Keep local reports containing unpublished topics or raw trend
terms private; do not commit them to the public repo.

Next evidence gate: separately authorized bounded RSS validation on an allowed
runtime. Google Trends API alpha and BigQuery Sandbox remain candidates for
future longitudinal/geographic evidence when access and schema are verified.

### Temporal review of persisted feed listings

The same command now includes a bounded descriptive UTC date window
(default 14 calendar days up to and including `--as-of`). Override it with
`--lookback-days 1..30`:

```text
python scripts/vbp.py sources market-opportunities --as-of 2026-12-20 --country BR --country US --lookback-days 14 --topic "Tema de minha escolha"
```

The report still discovers cards from the latest persisted snapshot per
market; it adds `temporal_window` with valid, missing and invalid dates
and `temporal_presence` for each returned card and owner proposal.
Only the latest persisted observation timestamp in each requested UTC
date is considered, with the same source/locale/metric/unit/hash
validation and 500-row bound. A missing or invalid selected snapshot
is UNKNOWN; do not use an earlier snapshot as fallback, interpolate days,
or imply full-day feed coverage. Same-day identical payloads may be
deduplicated by ingestion: latest persisted snapshot is not necessarily
latest actual transport attempt.

Classification is descriptive, **not a demand score**:

| Status | Meaning |
|---|---|
| SINGLE_LISTING_DAY | Listed on exactly one selected snapshot date; does not prove an isolated peak. |
| MULTIPLE_LISTING_DAYS_SAME_PAYLOAD | Listed across dates with the same feed payload digest; not independent evidence. |
| MULTIPLE_LISTING_DAYS_DISTINCT_PAYLOADS | Listed across dates with multiple distinct feed digests; digest changes may be unrelated to the term. |
| NO_LISTING_OBSERVED_UNKNOWN | Not seen in available selected snapshots, not zero interest. |
| NO_VALID_SNAPSHOT_UNKNOWN / IDENTITY_NOT_RESOLVED_UNKNOWN | Insufficient coverage or identity, no inference. |

Dates, payload counts, and days without valid snapshots stay separate
by country. Multiple aliases of one curated identity in one daily
snapshot count once; uncurated terms stay exact market/locale-term
identities, never inferred across languages. A curated owner proposal
can link to historical listings even when it is not on the latest feed.
Exact-text matches for an unresolved owner proposal are separate
identity-review hints, not evidence of topic identity. Discovery remains
deterministic, unranked, and bounded; historical-only topics are not
automatically promoted to the current queue.

Consistent demand remains UNKNOWN even with repeated listings. Use an
authorized, comparable historical-interest series through existing
`trend_observations` / `opportunity_evidence` contracts, with coverage,
market identity and source review, before inferring demand. RSS alone is
censored trend presence, not search volume, audience fit, statistical
independence, or a reliable time-series of interest magnitude. No network,
data mutation, provider activation, new dependency or source promotion.

### Unified research evidence in market opportunity cards

The same market command can now opt into the already-implemented local
research-evidence projection, without requiring Wikimedia geographic
fixtures or initiating another collection. It uses the existing
`opportunity_evidence.build_index` and `for_identity` contract shared by
country opportunity briefs.

```text
python scripts/vbp.py sources market-opportunities --as-of 2026-12-21 --country BR --country US --registry config/intelligence-registry.example.json --topic "Tema de minha escolha" --observations observations.json --pilot-as-of 2026-12-20
```

The paths and dates are examples; use an existing locally curated registry
and supplied observation bundle, not invented or default production
identity. Either evidence option can be omitted independently.
`--observations` accepts the existing bounded local observation bundle.
`--pilot-as-of` explicitly requests verification of an existing one-shot
receipt at the configured State path; optional `--pilot-db` points to a
different existing private State and requires the original pilot date.
No automatic receipt lookup, retry, default date or live request occurs.
An invalid, missing or mismatched requested receipt/bundle fails closed
(exit 2), instead of silently fabricating evidence. Registry is required
when either option is used; report date cannot precede the pilot date.
The RSS State must still exist, even if there are no RSS snapshots.

Each returned discovery card and optional owner proposal gets the same
`research_evidence` schema: independently scoped historical relative
interest, edition attention (ZZ rather than invented country audience),
and normalized bibliographic candidates from the verified receipt.
Only an unambiguous curated alias links evidence to a topic; sources,
countries, locales, windows, export/capture payloads and units remain
separate. Structural comparability and metadata eligibility are distinct;
partial receipt status and unmatched rows are reported. Original Crossref
raw capture is not claimed reverified. Existing source and editorial
approval gates are unchanged. An unmatched topic gets empty evidence,
not a negative judgment. A curated owner proposal can receive research
evidence even when no RSS candidates are available.

Discovery remains latest saved RSS, unranked; the evidence bundle does
not promote historical or technical pilot subjects as suggestions.
`matches_discovered_candidate_id` links a curated owner proposal to the
current RSS candidate if present, even outside the returned card limit.
One-shot receipt date is independent of the temporal RSS lookback window.
Research evidence is a separate review input, not an automatic score,
factual claim approval, audience attribution or consistent-demand proof.
The report can contain local unpublished topic names, research titles,
DOIs, capture metadata and temporal values: keep the full report and
State private, share only approved sanitized summaries.

### Validate the specific collection before interpreting the cards

The existing `sources collect` result now includes
`metadata.market_results` for each requested RSS country, with
`collection_status`, `items_reported`, `projection_status` and
`canonical_observations_matched`. A successful collector result must
match the exact capture ID and observation timestamp of the current
pointer, not merely a timestamp shared by old data. The matching canonical
country/day/payload rows are read back after the write. Same-day dedup
can legitimately yield zero new rows. A missing/mismatched projection
cannot produce an overall `ok` (exit 0); a subset is `partial` (exit 3),
and no confirmed market is `error` (exit 1). An unexpected write error
may provide only the generic source failure instead of per-market counts.

For the approved technical BR/US run, the existing bounded command is:

```text
python scripts/vbp.py sources collect --source trends.rss --geo BR --geo US --confirm-network
```

Run only once in a permitted runtime with private persistent State;
do not retry a failed country under this round's authorization. The
sanitized collect result and its stored run metadata contain counts,
country codes and hashes, not the feed terms. Both markets must report
`CANONICAL_PERSISTENCE_MATCH` to pass this local persistence check.
This is metadata readback, not raw-response replay, live transport
attestation, or source homologation. Keep full opportunity briefs private.
An older valid snapshot may still be visible in the offline brief after
a failed run; the collection result, not the historical brief, is the
evidence of this round. Neither success nor repeated listings proves
consistent demand. No automatic ranking or recommendation.

### Descriptive historical relative-interest profile

Every temporal series now includes `relative_interest_profile`. Only
a structurally comparable `trends.csv` relative-search-interest series
may produce a comparison. One exact provider/query/country/locale/unit/
export/capture/granularity at a time; no mixing normalized scales. Take
the latest two consecutive groups of complete periods within that export:
14+14 days, 4+4 weeks, or 6+6 months. These lengths are engineering
defaults for description, not validated thresholds of demand,
seasonality, momentum or commercial viability. A longer series is
retained in the points even though only its last two slices are compared.

Each window reports its boundaries, number of periods, median/min/max
relative index, count of periods at the maximum, peak minus median in
index points, and count of zero/positive index periods. The difference
of the two medians is measured in index points, not percent growth or
absolute search volume. A single high maximum with unchanged median
and a higher median across the latest slice are distinct descriptive
patterns. A zero Google Trends index is not evidence of zero searches.
The end-age in days prevents calling older data current. The program
does not assign a demand, spike, evergreen, seasonality or editorial
class based on these diagnostics.

A structurally invalid series (including a gap, overlap, missing or
censored value) yields NOT_COMPARABLE, shorter valid series
INSUFFICIENT_PERIODS, and non-relative-interest metrics NOT_APPLICABLE.
All omit numeric slice comparisons. Source/readiness/coverage gates
remain separate; consistent demand UNKNOWN, ranking unauthorized.
No raw-data acquisition, State migration or new provider. The same
descriptive contract serves discovery and the owner-proposed theme.
Actual evidence remains operator-controlled; tests use invented CSVs.

### Historical-source evaluation and independent exports (2026-12-21)

The [official Trends API alpha](https://developers.google.com/search/apis/trends)
documents programmatic, geographically scoped historical interest and a
different scaling contract from the website's 0–100 index. Access,
credentials, terms, quota and zero-cost operation are not established for
Biblr; do not assume eligibility or implement a live client against an
unverified contract. No application or provider activation was attempted.

The [supported Trends CSV export](https://support.google.com/trends/answer/4365538)
fits the existing `trend_observations.convert` adapter for a technical
historical-data validation, but manual export is not automated collection.
Keep the original bytes and export context (exact test query, country,
locale, date interval, category/search property, timestamp) privately.
The [public BigQuery dataset](https://support.google.com/trends/answer/12764470)
provides top and rising lists for covered countries/regions; it cannot
guarantee a complete series for an arbitrary chosen term. The
[Sandbox](https://docs.cloud.google.com/bigquery/docs/sandbox) is a potential
no-billing-account evaluation route under its limits, not validated access.
Do not substitute rank/presence or regional data for a national historical
relative-interest series.

Convert each permitted CSV with the existing bridge, retaining per-market
export identity and the original source context. The two offline
opportunity commands now accept repeated `--observations` flags. Example
(paths, topic registry, and date are illustrative, no data retrieval):

```text
python scripts/vbp.py sources market-opportunities --as-of 2026-12-21 --country BR --country US --registry private-registry.json --observations br-bundle.json --observations us-bundle.json
```

At most four bundles, 256 KiB each through the existing loader, at most
500 observations total. Duplicate bundle digests and repeated original
export identity (exact source/query/country/locale/metric/unit/granularity/
payload digest) across bundles fail closed, even if series ID or capture
timestamp is changed. A series cannot be spliced across files. Each
individual bundle is evaluated separately; canonical-topic linkage is
required; independent scales are never pooled. Deterministic bundle order
by digest. The summary's `observation_bundle_sha256s` lists originals;
legacy singular field is unchanged for one bundle, null for multiple.
Each bundled series identifies its own bundle hash. No source approval,
ranking, actual market or demand claim. Keep all real inputs/reports private.

For a locally held daily single-search-term historical export, use the
optional [strict export context check](TREND-OBSERVATION-BRIDGE.md#strict-daily-csv-export-context-optional-m2-01)
before passing its bundle to either opportunity command. Keep the original
CSV, context and audit private and compare the audit's bundle digest to the
series' `observation_bundle_sha256`. The existing cards still describe
local metadata only; a matching declaration is not independently attested.

### Experimental published monthly search estimates (not Trends)

A distinct offline experiment tests the existing observation/card contract
with a fixed-vocabulary published search-volume snapshot. This is *not*
an acquisition client or a new approved production provider.

- [Google Trends Datastore](https://googletrends.github.io/data/) publishes
  curated historical datasets; the [archive](https://github.com/googletrends/data)
  is not arbitrary-query automated collection. Cross-sectional country
  rankings and annual aggregates cannot substitute for complete daily
  national series.
- [Cleanor Labs, Cleanor Search Index](https://github.com/cleanor-app/search-index/blob/main/docs/google-search-volume-dataset.md)
  documents static monthly snapshots covering BR/US, constrained to its
  own tracked items. It declares CC BY 4.0 data and Google Ads Keyword
  Planner provenance; these are publisher claims, not independently
  verified upstream rights or direct Google transport. Google's
  [historical-metrics documentation](https://developers.google.com/google-ads/api/docs/keyword-planning/generate-historical-metrics)
  describes approximate monthly searches and possible close variants.
  [Language criterion 1000](https://developers.google.com/google-ads/api/data/codes-formats#languages)
  is English, including when the market is BR. Do not relabel it pt-BR.
- The candidate is **UNVERIFIED / not_approved**. No production source
  registration, entitlement, paid Google Ads account or recurring collector.
  Fixed vocabulary cannot evaluate arbitrary editorial topics. Upstream
  rights, authenticity, network options, variant grouping, estimation,
  coverage, freshness and eventual fitness remain unresolved.

`python -m vbp.published_search_observations` is a bounded local-only
adapter for the documented `formats` snapshot shape. It checks the caller's
expected exact raw SHA-256; publisher/source/category/English setting,
one exact named item, BR/US country names and geo-target IDs, one complete
12-month window immediately before the declared snapshot month, integer
nonnegative estimates, and publisher generation timestamp with offset.
No missing/duplicate months, guessing or interpolation. Preserve original
bytes, acquisition metadata and publisher reference privately. The
publisher generation timestamp is recorded as the declared observation
timestamp; it is not a verified acquisition time.

Example **synthetic arguments**, replace with the actual file and digest:

```text
python -m vbp.published_search_observations private-snapshot.json --expected-sha256 EXACT_RAW_SHA256 --query "Example format" > private-estimate-bundle.json 2> private-estimate-audit.json
```

A successful local check emits version 1 observations
`cleanor.search_index / published_monthly_search_estimate / estimated_searches`,
coverage unknown, locale en, each market separate. Pass the private file
to the existing `--observations` option with a curated test alias and an
unapproved local source manifest. The same cards now display a separate
six-plus-six-month **published_estimate_profile**: min/median/max,
positive-period counts, median difference in estimated searches, end age.
No calculation treats estimates as measured volume, equates them to the
0–100 index, combines countries or resolves actual audience. Unknown
coverage blocks metadata eligibility even if a manifest declares favorable
source metadata. No ranking, consistent-demand inference, or source
homologation. The strict Google Trends CSV test and automated historical
discovery remain different pending evidence gates.

### Free owner proposal: literal historical query review

A new or ambiguous proposal can inspect existing bounded search-series inputs
without first creating a canonical topic. The optional owner card field
`historical_exact_query_review_series` contains only a literal query match
with the supplied proposal text and locale, in selected markets, from
recognized national relative-interest or published-estimate metrics.
It uses the same independent series and descriptive-window checks as the
canonical evidence; it excludes future captures and does not translate,
fuzzy-match, bind aliases, combine markets, stitch exports or reinterpret
Wikimedia attention. The source/registry manifest is still required for
any observation bundle. These series remain unattached, explicitly labeled
`EXACT_QUERY_ONLY_NOT_TOPIC_IDENTITY`, with zero metadata eligibility.
No change to canonical research evidence, demand, advice, score or ranking.
Discovery alone does not expose unrelated unresolved series.
The same field is supported by both market and country opportunity commands.
Keep real inputs/reports private.

### Source decision — next genuine historical-access gate (2026-12-21)

- The [official Trends API alpha](https://developers.google.com/search/apis/trends)
  describes five years of history, multiple time aggregations, national and
  subnational geography, and consistently scaled data, not the UI's 0–100
  scale. This is the strongest fit for arbitrary owner-selected search
  terms. Admission, quotas, prices, terms, actual schema and entitlement are
  **unverified**. Do not activate transport or assume it is free; inspect
  the official access process, with explicit owner consent for enrollment.
- [Google Trends BigQuery dataset](https://support.google.com/trends/answer/12764470)
  is valuable for censored discovery (top/rising terms); the documented US
  dataset is DMA-based, not a national arbitrary-query series. The
  [existing Sandbox runbook](BIGQUERY-SANDBOX-READONLY-RUNBOOK.md) is
  sufficient for later complementary discovery. [Sandbox](https://docs.cloud.google.com/bigquery/docs/sandbox)
  can query public data without a billing account but requires account/project
  context. No US DMA aggregation into a national index; no duplicate adapter,
  project or paid-tier activation in this slice.
- The fixed-vocabulary English published-estimate experiment is retained as
  an isolated contract test, not adopted as the national editorial-history
  source. No upstream rights/coverage attestation or arbitrary-topic support.
- Keep M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN, demand UNKNOWN and ranking
  false. One next action: verify official Trends alpha access and applicable
  zero-cost terms/quotas for the Biblr use case before any live adapter or
  request; otherwise retain the existing source limitations. No theme
  choice, actual audience definition, provider activation or recurring job.


### Optional review of historical RSS candidates

`sources market-opportunities --as-of YYYY-MM-DD --country BR --country US
--lookback-days 14 --include-historical` is read-only and offline. The existing
default is unchanged. With opt-in, the report includes candidates present
in validated daily snapshots in the selected window but absent from all
latest persisted market snapshots. Use curated identity if available;
otherwise retain the exact locale and country. No fallback to a superseded
or invalid same-day snapshot, future capture or out-of-window history.

The latest persisted candidates come first (not necessarily fresh), followed
by history-only candidates in deterministic identity order. One combined
`--limit` applies; discovery reports both counts before truncation.
`HISTORICAL_TREND_REVIEW_CANDIDATE` has empty `trend_evidence` and discrete
`historical_listing_evidence`: one most recent validated representative per
market, not a complete capture log. `temporal_presence` retains daily
counts, dates, payload distinctions and gaps. Curated owner proposal can
match a historical candidate without becoming currently listed; exact
unresolved term matches never become canonical topic links. RSS presence,
whether once or repeatedly, is not sufficient proof of consistent demand.

### Free runtime qualification (documentary, 2026-12-21)

The API and the compute/storage runtime are separate decisions. Official
Trends alpha remains an optional candidate for arbitrary-query time series;
its access and applicable cost/terms have not been verified. Do not block
local analysis work or provision paid cloud services in anticipation.

- [Cloudflare Workers limits](https://developers.cloudflare.com/workers/platform/limits/)
  and [D1 pricing](https://developers.cloudflare.com/d1/platform/pricing/):
  candidate for a small scheduled capture boundary, with free-plan quotas
  (10 ms CPU, 100k requests/day, 5 GB total D1 storage, 100k D1 rows
  written/day). Python Workers use [Pyodide](https://developers.cloudflare.com/workers/languages/python/stdlib/);
  not a drop-in host for the existing Python/SQLite pipeline. Do not
  duplicate ingestion logic or migrate State to D1.
- [Render cron jobs](https://render.com/docs/cronjobs): paid scheduling and
  no persistent disk for cron; not selected under R$0.
- [Pipedream status](https://status.pipedream.com/history): Workflows
  deprecated; not a durable option for this delivery.

Before any remote experiment: confirm permitted provider/source transport,
  no billing or automatic upgrades, private durable storage and export,
  fit within free scheduling/CPU limits, bounded calls and no retries,
  and operator authorization for the exact deployment and live acquisition.
  Reuse the existing ingestion and projection contracts; evaluate only a
  minimal isolated capture boundary if compatible. No service was created,
  deployed or connected in this cycle; no throughput or cost was measured.
  The runtime and historical-demand gate remain open. No recommendation or
  commercial-market decision before adequate comparable evidence.


### Portable RSS export replay and runtime qualification

Google's [Trending Now help](https://support.google.com/trends/answer/3076011)
documents RSS as an export option. That supports the source choice, not
permission for every third-party runtime, a quota guarantee or a measure
of consistent demand.

The proposed first remote qualification is isolated and synthetic, not a
live source round. Cloudflare's [D1 limits](https://developers.cloudflare.com/d1/platform/limits/)
list 500 MB per free database, 5 GB total free storage, a 2 MB row/BLOB
limit and seven days of Time Travel. [D1 export](https://developers.cloudflare.com/d1/best-practices/import-export-data/)
is documented, and [Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/)
support scheduled handlers. Worker Free has a tight CPU allowance;
runtime resource usage, actual account plan, permissions and zero-charge
conditions are still NOT_VERIFIED. Time Travel alone is not durable
independent export. Keep the existing Charon authority worker (ADR-027)
and its trust domain, credentials and state strictly separate.
No new provider or storage engine has been adopted. PythonAnywhere
[scheduled tasks](https://help.pythonanywhere.com/pages/ScheduledTasks/)
are not available to new free accounts; do not use an allowlist bypass.
GitHub Actions remains CI only, not live collection on a public repo.

**Proposed bound for an eventual separately authorized RSS experiment:**
BR/US technical markets, one capture per market per UTC day for at most
14 days, at most 28 requests, no repeats or redirects, stop on source
or persistence failure pending review. 256 KiB per raw capture (no
truncation), at most 7 MiB raw total plus manifest/ledger/index overhead.
The capacity calculation is an upper bound, not a measured cloud
consumption or proof of demand. Account headroom, hard R$0 limit, private
access, atomic reservation before any network request, recovery without
duplicate attempts, and source/provider permissions remain gates.

Before designing a deployment, verify the account and free plan without
adding payment, changing permissions or provisioning; approve a bounded
synthetic-only deployment separately if needed. Require private export
using authenticated provider tooling, no public endpoint, no source
requests, no scheduled live job, no shared Charon credentials. Verify
byte-level restoration with an independently retained latest manifest
fingerprint, CPU/size/timeout measurements, disabled execution after
the experiment, and no incurred charges. Do not execute untrusted SQL
exports in the canonical State.

**Implemented offline gate:** a provider-neutral capture manifest
and replay checker. In a private directory, supply `manifest.json` and
one exact raw `YYYY-MM-DD-BR.rss` or `YYYY-MM-DD-US.rss` file per declared
capture. Manifest fields (no free-form paths or endpoints):

- `schema_version`: 1; `kind`: `trends.rss.capture-export`.
- `window_start_utc`, `window_end_utc`: inclusive ISO dates, 1–14 days.
- `captures`: list with `country`, `collected_at_utc` (canonical UTC
  timestamp with seconds and +00:00), `request_sha256` (exact existing
  RSS URL including its country query), `payload_sha256` and `bytes`.
  No duplicate market/day, no future/out-of-window rows, max 256 KiB
  per file. Pin the exact manifest SHA-256 separately, not by trusting
  the same export. An empty list is not a verified capture export.

```text
python scripts/vbp.py sources rss-capture-review --as-of YYYY-MM-DD --manifest private/manifest.json --manifest-sha256 EXACT_TRUSTED_SHA256
```

The new checker validates all declared raw bytes and request hashes, then
replays captures chronologically using the existing ingestion projection
and market report (including history-only cards), in temporary SQLite.
No operational State is loaded or updated; no source or network grant
is issued. Report includes declared capture integrity, daily gaps and
expected vs present market-days, but does not attest the transport,
cloud persistence or source rights. Full-window replay may pass while
market demand remains UNKNOWN. Input, output and fingerprints are
private, never GitHub artifacts/logs. No dependencies or schema migration.

Rehearsal: 28 synthetic max-sized captures (7 MiB raw), replayed into
the canonical projection, plus negative tests for tampered manifest/
bytes/request, duplicate/invalid/oversized data and missing days.
This establishes portability of the bounded export format only.


### Data-only result readback and incremental security review

The isolated capture verifier now accepts optional `--hex-rows`: a local,
bounded JSON array of result rows with exactly the manifest capture
fields plus uppercase `payload_hex`. The expected pre-write manifest
digest remains independently supplied. Each row is matched to the
exact market/timestamp and declared metadata; reject malformed,
duplicate, missing, extra and mismatched rows; decode bounded bytes and
reuse the original hash, size, parser, canonical projection and coverage
checks. Never execute a SQL export as part of replay. File-based input
remains compatible; no automatic provider client or operational writes.

```text
python scripts/vbp.py sources rss-capture-review --as-of YYYY-MM-DD --manifest private/manifest.json --manifest-sha256 EXACT_PREWRITE_SHA256 --hex-rows private/readback.json
```

Up to 28 rows and 7 MiB raw, at most ~14 MiB hex plus bounded metadata.
The data-only envelope is portable even when the provider exports
through an SQL console. An expressly authorized manual synthetic
storage/readback/replay exercise matched its pre-write fingerprint.
This is limited to a synthetic round-trip: not automated export or
longitudinal recovery, scheduler verification, transport attestation,
source rights, permission for further acquisition, or production
storage adoption. Keep runtime identifiers and receipts private; no
source data, actual cloud identifiers or credentials in GitHub.

Incremental security reference: [Secure Repo Audit — architecture of
AI-assisted security investigation](https://pt.linkedin.com/pulse/secure-repo-audit-uma-arquitetura-de-investiga%C3%A7%C3%A3o-seguran%C3%A7a-castro-t86cf).
Reuse the methodological distinction between suspected weakness,
demonstrated failure, blocked check and untested surface. For this
boundary, the pre-write manifest is the expected evidence; exact
readback and isolated replay demonstrate integrity for the tested
records only. Negative tests demonstrate rejection of payload and
metadata tampering, missing/duplicate/extra results and SQL input.
Account privileges, durable reservations, scheduler concurrency,
actual CPU limits, loss/restore and live source egress remain untested.
No claim of independent audit, imported third-party skill, certification,
or full application security; full transversal audit is outside the
active WIP. Do not duplicate existing Charon controls or change trust
boundaries.

Next: prepare an isolated synthetic scheduler/atomic reservation
rehearsal without any source calls, then ask specifically before
deploying or enabling a scheduled invocation. Do not use a public
HTTP fetch route or production credentials. Preserve the existing
source gates and no-cost limits.

### One-shot synthetic scheduler rehearsal (offline)

The isolated candidate lives in `rss-rehearsal-worker/`, not in the
Charon authority or production ingestion. It has a scheduled handler
only and **no deploy configuration, routes, cron, secrets, source
transport, or account identifiers**. It is not enabled. A local plan
creates deterministic fictional BR/US payloads and the existing export
manifest; its fingerprint is computed before mutation. The declared
timestamp is the synthetic scheduled slot, not a live acquisition time.

A fixed run identity is reserved by one unique INSERT; only an acknowledged
single-row insertion may proceed. Unknown acknowledgement fails closed.
The two captures and completion receipt are written in one transactional
batch; partial failure rolls back the batch but preserves the reservation.
No application retry, reset or automatic retry of collection; a provider
may deliver duplicate events, which cannot consume a second reservation in
the same intact database. A missing receipt after reservation is unresolved,
not a successful or retryable run. Database administrators and restore/reset
can invalidate this local guarantee; no production exactly-once claim.

Compatibility references (reviewed 2026-12-21): [scheduled handler and UTC
scheduledTime](https://developers.cloudflare.com/workers/runtime-apis/handlers/scheduled/),
[D1 transactional batch](https://developers.cloudflare.com/d1/worker-api/d1-database/),
[D1 result metadata](https://developers.cloudflare.com/d1/worker-api/return-object/),
and [D1 binding types](https://developers.cloudflare.com/d1/worker-api/).
Local Node SQLite approximates the documented binding contract; it is
not provider execution. Preserve the existing Python capture-review and
market-report contracts; no redundant source ledger or Charon changes.
No new dependencies, license imports or production migration. Earlier
AVP/ICS/PIA and Biblr documentary audit remains applicable; no new
cross-project behavior adopted.

Acceptance for this isolated step: 8 Node tests including eight
concurrent invocations, wrong/expired/disabled slot, failure after
reservation, SQL rollback and ambiguous acknowledgements; 2 Python
integration tests including pinned readback/replay. Node SQLite is
optional for local Python-only environments (explicit skips where
unavailable). Runtime deployment, cron delivery, actual D1 behavior,
CPU/quota metering, isolation and account authorization remain NOT_RUN.
Only a separate bounded owner approval can enable an isolated synthetic
deployment with no public route, no external acquisition, no new paid
services, and trigger disabled after the single allowed slot. If the
provider cannot guarantee this configuration before activation, stop.
No production Source, demand assessment or ranking is authorized.

### Private deployment qualification and single-query ledger readback

Baseline PR #196 2ada2aa with CI #2454/#2455 PASS (1,312 tests and 151
subtests). In the signed-in provider dashboard, the Hello World creation
flow displayed a default public workers.dev endpoint and HTTP handler;
the optional Access setup was not active. The form was closed without
deploying or modifying the account. No claim that every possible provider
deployment method is public. No new plugin capable of Workers/D1
deployment was located. Do not deploy a public placeholder and attempt
to remove access afterward; no Git integration/permission expansion,
Charon token reuse or new credential was performed.

Official references checked 2026-12-21: [Wrangler configuration](https://developers.cloudflare.com/workers/wrangler/configuration/),
[workers.dev routing](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/),
[version URLs](https://developers.cloudflare.com/workers/versions-and-deployments/version-urls/),
and [Cron propagation](https://developers.cloudflare.com/workers/configuration/cron-triggers/).
Disable both workers.dev and preview URLs explicitly; leave routes and
cron empty until separately approved. Trigger changes may take up to
15 minutes to propagate; schedule future slot sufficiently ahead and
reconcile readback rather than retry if delivery is missed. Local
disabled config is not deployed and its dummy binding is not operational.
The initial dashboard method cannot guarantee no public exposure.

The offline preflight strictly checks a disabled sample configuration,
sets no real account IDs/credentials, and creates the deterministic
pre-write synthetic manifest. One read-only SQL statement exports
the entire isolated reservation/capture/outcome snapshot as a JSON cell.
The offline reconciliation verifies exact run, slot, two fictional
payloads, cardinality and pinned manifest fingerprint. It distinguishes
empty from unresolved and valid synthetic completion, rejects tamper
or partial/inconsistent batches, and never authorizes retry. It reuses
the existing canonical capture review via data-only hex rows (Python
integration tested); no new source, market score or production state.
Local SQLite remains a test approximation, not actual D1 evidence.

Next: qualify an allowed private deployment mechanism for the isolated
synthetic schedule with no public endpoint, cost increase, additional
permissions or sources. If a one-time operator CLI authentication is
needed, confirm scope before initiating it. No ongoing personal-PC
collection or commitment to any vendor.

### Provider-runtime compatibility smoke (local CI only)

Baseline exact PR #196 6e981fa: push #2456 and PR #2457 SUCCESS,
1,312 tests and 151 subtests. The prior Node SQLite adapter provided
SQL and failure-injection tests but did not exercise the provider's
local runtime binding. Add an independent CI job (only contents: read,
no persisted Git checkout credentials), using the same pinned official
Wrangler 4.175.0 dependency already present in this repository.
No workflow schedule, deployment or cloud secret. Package installation
precedes a loopback-only Linux network namespace; the test process
runs unprivileged with a cleared environment and synthetic dummy
D1 binding. No Google/other data sources, no operational State, no
Charon change. Test resource directory removed after completion.

Official references checked 2026-12-21: [Miniflare overview](https://developers.cloudflare.com/workers/testing/miniflare/),
[scheduled delivery API](https://developers.cloudflare.com/workers/testing/miniflare/core/scheduled/),
[D1 test binding](https://developers.cloudflare.com/workers/testing/miniflare/storage/d1/),
and [SDK API reference](https://github.com/cloudflare/workers-sdk/blob/main/packages/miniflare/README.md).
Test exact Worker source, synthetic schema and reconciler without new
production dependencies. Covers disabled/wrong slot, concurrent
delivery, permanent reservation after restart with persisted local
data, transaction failure rollback and pinned readback. The existing
test suite remains intact; local emulator execution NOT_RUN until CI
can install the pinned dependency. No inference of provider-hosted
cron delivery, D1 quota, transport or billing even if emulator passes.
No portfolio transition or reopening of #197/#198 and AVP #41/#42.


### Bounded periodic raw capture protocol (offline only)

Exact previous PR #196 4f52a34, CI #2462/#2463 PASS; prior one-shot
synthetic workerd/D1 compatibility smoke passed, not hosted cron or cloud
D1. Extend the already isolated rehearsal with a separate window schema
and plan pin, reusing the exact RSS URL fingerprint and canonical Python
capture review. No new source or duplicated editorial assessment.

A candidate plan starts on an explicit UTC date and has fourteen daily
noon slots, with fifteen-minute arrival grace, BR/US only. At most one
durable reservation per country/day (28 total); a changed plan cannot
open another window on the same intact database. Known failed transport
outcomes are recorded as bounded enumerated reasons; unconfirmed
database writes abort without retry. Payloads must be 200 XML-type
responses, no redirect, max 256 KiB, streaming cutoff, no credentials.
20-second abort signal requires a cooperating future transport. Raw
bytes and receipt timestamp are retained, not predeclared observations.
7 MiB is a theoretical raw storage cap, not a measured provider use.

Separate SQL result arrays avoid packing all hex bytes into one row.
Official [D1 limits](https://developers.cloudflare.com/d1/platform/limits/)
and [Fetch API](https://developers.cloudflare.com/workers/runtime-apis/fetch/)
were reviewed. Private practical readback sizes, actual runtime quota,
billing, delivery and source permission still require qualification.
Readback validates original plan and hashes, reports missing, failed,
unresolved and raw states, and builds the existing export manifest.
The payload manifest hash is generated **after** readback; integrity
of supplied bytes does not attest transport. The canonical parser
still determines valid persisted snapshot dates. A full 28-fixture
replay is only synthetic coverage, not evidence of lasting demand.

No Worker default handler, live fetch transport, production binding,
automatic retry or deploy configuration is supplied for the window.
Tests inject local fixtures; the enhanced CI workerd smoke remains
pending at the new head. The next action remains an authorized
private synthetic runtime qualification, not activation of this plan.
