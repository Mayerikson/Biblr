# M2-01 — Offline GDELT media coverage bridge (2026-12-19)

## 1. O que estamos fazendo

IN-SCOPE BIBLR-MVP2-MOTION-001 ACTIVE, WIP=1.
PR #175 merged `27dc2c423c32cee55708dc9bf6e746af28b79ffd`, [post-merge CI #2337](https://github.com/Mayerikson/Biblr/actions/runs/50442818147) PASS.
Extend independent non-Google signals. GDELT measures coverage in monitored
media, which differs from search volume or Wikipedia pageviews. Its dataset
terms require attribution and link; third-party articles/images are not
thereby licensed. No article text or media imported.

## 2. Como vamos chegar lá

- Offline only `python -m vbp.gdelt_observations` parses candidate DOC 2.0
  TimelineVolRaw JSON shape (single Article Count series with date/value/norm).
  Official format documentation plus independent client shape inform the
  contract; actual service response still not tested. Unknown shapes fail
  closed, no guessed values. Public endpoint attempted via web retrieval,
  raw file inaccessible, no claim of outage or actual data.
- Original request URL must match official HTTPS endpoint, explicit query,
  format=json, mode=timelinevolraw, fixed whole UTC day start/end, no
  nonzero smoothing, no unknown/duplicate parameters. 8–90 completed days
  allowed: daily rather than hourly/subdaily resolution; future capture/window
  inconsistencies rejected. URL is not fetched. It is operator-supplied
  context, not cryptographic proof that payload was returned for this request.
- For every observed day, matching_articles and monitored_articles are
  emitted separately, same payload digest and request-scoped series; no
  sum with other providers, no ratio, no estimate. Reject negative, decimal,
  bool, inconsistent counts, duplicates, missing required fields and
  out-of-window timestamps. Missing dates are not zeros; zero monitored
  days counted explicitly, never divided by zero. Safe bounded UTF-8 JSON.
- Uses existing gdelt.events source ID for DOC coverage candidate; ZZ
  non-market sentinel never qualifies for market scoring. Query language
  asserted by operator, not language or country of article readership.
  Unknown coverage, no ranking authorization, fact verification or source
  homologation. Raw files and request context remain local. Audit output
  attributes GDELT, with mandatory citation/link for downstream use.
- Source registry endpoint and terms/license references updated, remains
  UNVERIFIED and not_approved. No request, account or dependency added to
  runtime or CI.

Example CMD (substitute actual raw file, request URL, date range and original
capture timestamp; sample values illustrative only):

```cmd
python -m vbp.gdelt_observations "C:\private\gdelt.json" --request-url "https://api.gdeltproject.org/api/v2/doc/doc?query=archaeology&mode=timelinevolraw&format=json&startdatetime=20261201000000&enddatetime=20261208235959" --locale en --collected-at 2026-12-19T01:00:00-03:00 > "%TEMP%\biblr-gdelt-observations.json" 2> "%TEMP%\biblr-gdelt-audit.json"
```

Preserve original request context and raw response privately. Governed
topics report accepts bundle but cannot authorize ranking. Missing all
days remains NO_DATA. API data copyright/terms do not confer rights to
articles, images or other underlying content.

### Validation and rollback
7 new focused synthetic tests + 35 prior focused tests = 42 PASS (unittest
discovery), compileall PASS. Full suite pending GitHub CI; incomplete local
checkout; independent review false. No schema migration or operational state
changes; revert focused PR.

### Auditoria transversal (fresh read-only)
| Evidence | Disposition |
|---|---|
| Biblr #175 Wikimedia bridge and candidate registry 0f087970707e37b2c92613d9c889903d4c5ff68a | Reuse observation format, non-market scope and bounded JSON; do not equate page attention, media coverage and demand. |
| ICS marketplace_trends.py 4076a1044e555706259d3317003d157f273d2497 | Reuse concepts: per-provider signal and explicit payload identity; no code/data imported. |
| PIA Opportunity Learning e9f028b8727c9507710005e8b5f7f76b784d4d5c | Distinguish missingness and unknown; no fabricated inference. |
| AVP active-delivery.yml ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f, board 2f2e3beb52ce08b923cf473768d2f4bba9dd3cd0 | WIP=1 Biblr; ICS paused, PIA frozen. |
| [GDELT DOC 2.0 docs](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/), [terms](https://gdeltproject.org/about.html), [independent client reference](https://github.com/alex9smith/gdelt-doc-api/blob/main/gdeltdoc/api_client.py) | TimelineVolRaw returns match count and monitored denominator; smoothing may distort comparison, so reject. Citation required. Inspect client for response keys only; no code copied, no dependency/license adoption. |

Standard library chosen: bounded integration and zero additional dependency
cost. Existing GDELT terms are documented, actual access/quotas, completeness,
payload shape and rights to underlying articles unverified. No other repository
written. Rejected scraping news, using capped article list as volume, or
including GDELT in country-demand score.

## 3. Próximos passos

Next action: obtain a real raw GDELT/Wikimedia response or Trends export
plus request/capture metadata, run offline conversion and preflight, review
terms and coverage. M2-01B BLOCKED, M2-01C NOT_RUN. No ranking from synthetic
fixtures. After real evidence, extend adapter and BigQuery only within WIP
and R$0; no provider activation or deployment.
