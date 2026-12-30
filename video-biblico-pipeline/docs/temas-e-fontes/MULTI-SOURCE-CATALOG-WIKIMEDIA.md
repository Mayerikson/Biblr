# M2-01 — Multi-source catalog and Wikimedia bridge (2026-12-19)

## 1. O que estamos fazendo
IN-SCOPE BIBLR-MVP2-MOTION-001 ACTIVE, WIP=1. PR #174 merged
`ffd4c937be7cde407eff09c670043e5d47127616` and [CI #2333](https://github.com/Mayerikson/Biblr/actions/runs/50442304298) PASS.
Owner clarified the system must not rely on Google alone. Reconcile the
[global audit](../historico/GLOBAL-INTELLIGENCE-AUDIT-2026-12-19.md) with the machine-readable
example registry; implement the first standalone non-Google attention adapter.

## 2. Como vamos chegar lá
Ten source rows in config/intelligence-registry.example.json, all UNVERIFIED.
Markets in the example are proposed subsets, not proven service coverage.
Google Alerts/curated institution feeds share the generic Alerts bridge
for now; provider-specific registry mapping and source rights still need review.

| Source / ID | Signal | Current state |
|---|---|---|
| trends.rss | Google current trends | offline bridge; real access blocked |
| trends.csv | Google historical interest | offline bridge; real export pending |
| trends.bigquery | Google international discovery | candidate, public dataset/sandbox investigation pending |
| trends.api | Google custom series | candidate, access gate |
| alerts.rss | Google Alerts and curated RSS/Atom | offline bridge; private feed optional |
| gdelt.events | global news/event coverage | candidate, adapter pending |
| wikimedia.pageviews | page-level human attention | offline bridge; real response pending |
| baidu.index | China search interest | candidate; official permitted access only |
| yandex.wordstat | Russia search interest | candidate; access/terms/quotas pending |
| youtube.data | audiovisual platform metrics | ISOLATED; no composite |
| Naver DataLab | Korean search interest | parked, no Korean locale in current five-language scope |
| Research Store | factual evidence | existing separate subsystem, not a search provider |

Wikimedia chosen ahead of GDELT because its documented daily aggregate page
metric can be parsed in isolation, with no third-party dependency. The API's
published access policy states data license CC0 1.0, identification required,
rate limits vary with client; this documents a candidate, not source
homologation or permission to run automated requests.

- Local importer `python -m vbp.wikimedia_observations` reads exact raw
  per-article daily JSON (all-access, user agent category), validates all
  fields and requested edition, article, closed UTC date range, capture time,
  duplicate dates, nonnegative integer views, input/output limits. SHA-256
  preserves payload identity. Missing days counted and omitted, observed zero
  remains zero. Strict response field contract; new upstream fields fail
  closed until reviewed.
- Per-article metric has no audience country dimension. ZZ is Biblr's
  non-market sentinel (not a country); registry always rejects ZZ for market
  scoring eligibility. Edition locale (Portuguese mapped to current pt-BR
  alias bucket) is a language-matching convention only, not proof of Brazilian
  viewers or a production locale. Coverage unknown, no score, no factual
  verification. The raw article name is not an editorial recommendation.
- No live collection, account, cost or source approval. Web retrieval of
  public API example for a specific article/date range did not return raw
  response; no source evidence fabricated. Operator should preserve actual
  URL/request context and raw JSON privately.

CMD example, from app root, substitute real capture metadata and file:

```cmd
python -m vbp.wikimedia_observations "C:\private\pageviews.json" --project pt.wikipedia --article "Rute" --start 2026-12-01 --end 2026-12-07 --collected-at 2026-12-19T01:00:00-03:00 > "%TEMP%\biblr-wiki-observations.json" 2> "%TEMP%\biblr-wiki-audit.json"
```

This converter uses a local raw response, not a fabricated or embedded sample.
The usual topics registry report consumes the generated bundle and never
authorizes market ranking. No license or source review gate is removed.

### Validation and audit
PASS 7 new tests and 28 previous focused tests (35 total), compileall and
example manifest load. Full suite via CI; local checkout incomplete.
Independent review false. Rollback via revert, no state migration.

| Refreshed project/source | Decision |
|---|---|
| Biblr Global Topic blob afa6038c5623b4910e0eeb149104b44e06d25aee; global audit 5ff9a9f9b74e80e2013036b6194ee6834d8d02a5 | Distinct search, events, attention, factual dimensions. Register candidates, avoid raw-metric fusion. |
| ICS marketplace_trends.py 4076a1044e555706259d3317003d157f273d2497 | Reuse bounded payload/explicit status pattern only; no transfer of data or code. |
| PIA Opportunity Learning e9f028b8727c9507710005e8b5f7f76b784d4d5c | Preserve unknown and sanitized evidence; no activation. |
| AVP active-delivery.yml ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f, board 2f2e3beb52ce08b923cf473768d2f4bba9dd3cd0 | WIP=1 unchanged. |
| [Wikimedia page metric examples](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/examples/page-metrics.html), [reference](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/reference/page-views.html), [access policy](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html), [pageview concept](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/page-views.html) | Per-article pageviews are distinct from search interest, not country-level. CC0 data license candidate documented; client identity/rate limits and operational review remain required. |

Stdlib selected, no extra licenses/dependencies or duplicated database;
integration effort small, actual reliability and quota unknown. Other repo
writes: none. No new infrastructure or scraping. GDELT and other sources
are candidates, not claims of access or operational results.

## 3. Próximos passos
Next action: obtain actual official Wikimedia raw Pageviews response or
Trends export with request/capture metadata; run local converter and
governed readiness. M2-01B BLOCKED and M2-01C NOT_RUN. Continue source-specific
validation and GDELT adapter subject to scope after real evidence, before
a composed ranking. R$0; ICS paused, PIA frozen; no concurrent delivery.
