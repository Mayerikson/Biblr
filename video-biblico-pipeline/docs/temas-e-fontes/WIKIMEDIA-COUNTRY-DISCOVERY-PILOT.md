# M2-01B — Geographic discovery from public Wikimedia country-top lists

Checkpoint: 2026-12-20. BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE.
Baseline: PR #187, commit `3ecbdd063a81acd57a1cb46eb371d19eb7a7f062`;
[CI #2393](https://github.com/Mayerikson/Biblr/actions/runs/50670512976):
testes, authority-worker and charon-windows SUCCESS.

## Provider evidence and decision

The official Page Analytics Swagger, blob
`086fc482f5e80d5d504e9920af32d4cb04989aaf` (inspected 2026-12-20),
defines the public daily country-top endpoint and response envelope:

- [Provider API schema](https://gerrit.wikimedia.org/r/plugins/gitiles/generated-data-platform/aqs/page-analytics/+/refs/heads/main/docs/swagger.json)
- [Page view analytics documentation](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/reference/page-views.html)
- [Analytics API access policy](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html)
- [General API rate limits](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits)
- [Country data considerations](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/country-data.html)

The endpoint's path is keyed by country, access and day, not article or project.
It returns up to 1,000 pages from Wikimedia projects, with project identifiers,
provider ranks, and approximate counts (`views_ceil`). It excludes automated
traffic and applies privacy filtering; the inspected specification describes
omitting pages/countries with at most 1,000 views. This differs from the
project-level top-by-country aggregate endpoint, and from the edition-specific
per-article Pageviews endpoint already in Biblr. Do not mix the three metrics.
The data license is CC0; the provider requires meaningful client identification,
serial calls and compliance with the current rate policy. Operational access
and response shape have not been verified by a real request in this increment.

Decision: build an offline country-top adapter and candidate pilot, not a
rankable source. A missing article or empty response cannot establish zero
views, low interest, or absence of a potential audience. Provider ranks are
not editorial rankings; approximate counts are not exact, search volume,
watch intent, or YouTube audience demand. Do not combine cross-country
counts or multiple language editions to infer a topic score.

## Technical increment

```sh
python scripts/vbp.py sources country-discovery --as-of 2026-12-20
python scripts/vbp.py sources country-discovery --as-of 2026-12-20 --country IN --country JP
python scripts/vbp.py sources country-discovery --as-of 2026-12-20 \
  --replay-dir FIXTURES --captured-at 2026-12-20T12:00:00Z \
  --registry config/intelligence-registry.example.json
```

- Default BR/US comparison only (chosen for this technical pilot, not a
  prioritized production market decision). Accept one or two countries from
  the existing curated country set, with a common completed UTC day.
  Conservative two-day lag is a local assumption, not a provider guarantee.
  Generated URLs, fixture names and SHA-256 plan/request identities are
  deterministic. Prior source pilot max two attempts per provider is preserved
  as a candidate envelope, not a grant. No replacement of original review.
- Strict local parser binds country/date/access, validates at most 1,000 rows
  and 512 KiB, rejects duplicate keys, malformed titles/UTF-8, duplicate
  pages/ranks, non-integer counts and rows at/below the documented threshold.
  Count threshold and distinct rank assumption are intentionally conservative;
  if the real API differs, reject and review rather than silently adapt.
  Accept gaps in provider rank, preserve approximate metric and project.
  Offline byte ceiling is not an approved outbound budget.
- Preserve every validated record, including unsupported project editions.
  Optional exact curated topic identity matching uses the actual project
  edition, not an inferred country language. The existing pt-BR alias locale
  is the registry's Portuguese mapping, not a location inference. Unknown
  languages, unmatched and ambiguous curated identities remain separate.
  No invented translations or aggregation across projects. Page membership
  returns explicit unknown values for articles not listed.
- Replay errors and absent lists remain partial/unknown; no fabricated zeros
  or automatic retries. Capture time is operator-claimed, not attested.
  The existing deterministic registry is reused for matching. Country-top
  output is intentionally not an Observation bundle or registered ingestion
  source; no source promotion, score, grant, scheduling or live transport.
  User-proposed topic evaluation and final editorial choice remain separate.

## Verification / handoff

- Focused: 81 tests and 9 subtests passed (country-top, original Wikimedia
  importer and source preflight). Full suite: 1,166 passed, 26 subtests passed; one existing pytest/anyio deprecation warning.
- CLI smoke: plan BR/US, UTC 2026-12-18, two proposed URLs, zero requests,
  live authorization false. Compile and whitespace checks passed.
- Independent: false. Exact-head CI pending at preparation. Do not merge
  before predecessor acceptance, CI and outstanding review gates.
- No paid calls, new packages, source invocation, credentials, publication,
  deployment, policy change, topic selection or other repository modifications.
  Existing Biblr/SIRO bounded ingestion and alias registry reuse; ICS paused,
  PIA frozen, AVP read-only; WIP=1. Prior AVP next-action text remains stale
  relative to API-first choice; central scope unchanged.
- Historical broad handoff files remain untouched per previous privacy review;
  this focused technical checkpoint records the increment.

**Next action:** validate the public-source access/review packet in an
authorized runtime, then review country-top as a separate exact-plan,
zero-cost bounded collection candidate with a shared Wikimedia quota. Real
country-top payload/schema compatibility, live collection, homologation and
M2-01C shortlist remain NOT_RUN. M2-01B partial.
