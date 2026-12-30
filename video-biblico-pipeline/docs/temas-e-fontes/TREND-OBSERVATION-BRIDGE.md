# M2-01 — Offline Trends observation bridge (2026-12-19)

## 1. O que estamos fazendo

IN-SCOPE implementation, BIBLR-MVP2-MOTION-001 ACTIVE; WIP=1. Baseline
`427f1dfad4c3c80b522a6a29e5617ca5e54abbd5`, PR #172 merged, post-merge
[CI #2325 PASS](https://github.com/Mayerikson/Biblr/actions/runs/50441334183).
The registry preflight can read observations but the existing RSS/CSV
adapters were not bound to that format. This slice binds local input bytes
without a live collection, database write, scoring, approval, dependency,
or change to provider.

## 2. Como vamos chegar lá

- Shared pure CSV parser extracted from the existing legacy import. Existing
  import contract, transaction and legacy midpoint behavior remain unchanged.
- New `python -m vbp.trend_observations` uses the existing RSS and CSV parsers,
  converts raw input bytes to version 1 manifest observations; SHA-256 binds
  source payload and separates distinct export/snapshot series; capture time
  and locale operator-supplied. No claims about their independent verification.
- CSV: explicit day/week/month header and inclusive windows; ambiguous Date
  and mixed formats rejected. Relative index only; <1 becomes null (not 0.5
  or zero in the governed path); missing cells omitted and counted. CSV
  category, query type, property, time zone and search settings not established
  by this conversion; raw file and original export context still required for
  review. Coverage deliberately unknown, so no metadata promotion.
- RSS: presence=1 at UTC capture day, not measured demand or estimated traffic.
  Duplicate normalized titles rejected; URLs and news bodies not exported.
  No claim of title language verification or complete source coverage.
- Same schema V1 byte/row limits enforced; failures return 2 without emitting
  partial bundle. Audit JSON emitted separately to stderr (save locally with
  the raw payload); neither raw data nor generated observations are safe to
  commit automatically to this public repository.

Example CMD, app root (use actual prior capture time, not a fabricated time):

```cmd
python -m vbp.trend_observations csv "C:\private\trends.csv" --geo BR --locale pt-BR --collected-at 2026-12-19T01:00:00-03:00 > "%TEMP%\biblr-observations.json" 2> "%TEMP%\biblr-observations-audit.json"
python scripts\vbp.py topics report --registry-manifest config\intelligence-registry.example.json --registry-observations "%TEMP%\biblr-observations.json"
```

Substitute the real file and timestamp; RSS uses `rss` instead of `csv`.
A successful conversion is neither ingestion permission nor source
homologation. Report exits 4 with ranking_authorized=false.

### Validation and rollback
7 new focused synthetic tests + 14 registry tests PASS via Python unittest;
compileall and synthetic CLI smoke PASS. Full suite and legacy import
regressions require GitHub CI (NOT_RUN locally, incomplete checkout).
Independent: false. Rollback by revert; no schema change. Real data,
external collection, source permissions, licensing, rankings NOT_RUN.

### Auditoria transversal
| Evidence refreshed this cycle | Decision |
|---|---|
| Biblr trend_intelligence.py blob e88caa0cd0bca7f74df1435435a90c19e2ecc587 | Reuse existing validation and RSS parser; separate the governed path from legacy estimates/SQLite. |
| ICS marketplace_trends.py blob 4076a1044e555706259d3317003d157f273d2497 | Reuse concept of explicit payload hash and bounded adapter; no copying commercial implementation or data. |
| PIA Opportunity Learning spec e9f028b8727c9507710005e8b5f7f76b784d4d5c | Preserve unknown as unknown, sanitized evidence only. No activation. |
| AVP active-delivery.yml ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f and board 2f2e3beb52ce08b923cf473768d2f4bba9dd3cd0 | Focus unchanged; no parallel delivery or change in owner gates. |
| [Google Trends data FAQ](https://support.google.com/trends/answer/4365533), [export guide](https://support.google.com/trends/answer/4365538) | Normalized index is relative to geographic and temporal context; do not treat equal indices as equal search counts. Use supported manual exports. Docs do not replace a license/terms review. |

Standard library and existing code selected: zero extra dependency/cost,
small integration surface; no new external license, no scraper or API key.
Alert feeds deferred to a separately bounded adapter with URL privacy and
source context; no account access. No other repository written. No new
open-source package justified for the format conversion.

## 3. Próximos passos

Next action: obtain a real owner-held Trends export or explicitly permitted
RSS capture plus capture metadata and source context; execute conversion
and governed readiness in the owner's local workspace. No payload received
in this cycle; M2-01B BLOCKED and M2-01C NOT_RUN. If real data unavailable,
preserve checkpoint rather than simulate demand; other projects remain
paused/frozen and no external activation occurs.

## Strict daily CSV export context (optional, M2-01)

For the historical technical pilot, the existing converter can now check a
local `--export-context` JSON against the original CSV before producing a
bundle. This is deliberately limited to one search term, Web Search, all
categories and a completed daily window. It is not a new collector.
The old CSV/RSS commands and observation schema remain compatible.

Illustrative context **only** (replace all example values with the actual
capture settings and exact SHA-256 of the original file, not a reconstructed
CSV). This is not an operational capture or a preselected editorial topic:

```json
{
  "schema_version": 1,
  "payload_sha256": "REPLACE_WITH_EXACT_CSV_SHA256",
  "country": "BR",
  "locale": "pt-BR",
  "collected_at": "2026-12-19T04:00:00+00:00",
  "query": "Exemplo",
  "query_type": "search_term",
  "search_property": "web_search",
  "category": "all_categories",
  "window_start": "2026-11-20",
  "window_end": "2026-12-18"
}
```

Use the recorded capture time with its original offset, not the report time.
The existing locale code for English is `en`. The strict path requires the
matching explicit country suffix and term in the CSV column header; it does
not guess a missing country. The dates must cover exactly the declared
inclusive window, with one row per day (1–500 rows), ending before the
capture day both in the original offset and UTC. Blank cells, duplicate
period rows, gaps, extra dates, invalid indices and ambiguous granularity
fail closed. A reported `<1` remains censored/null, not a measured zero;
the subsequent existing comparative profile may therefore be inconclusive.
If the recognized category preamble is present it must match all categories
(English/Portuguese); otherwise it is explicitly NOT_PRESENT. Unsupported
settings/granularity may be reviewed in the legacy non-strict converter,
but are not a strict pilot pass.

Example local invocation (illustrative values above, no network):

```text
python -m vbp.trend_observations csv private.csv --geo BR --locale pt-BR --collected-at 2026-12-19T04:00:00+00:00 --export-context private-context.json > private-bundle.json 2> private-audit.json
```

The bounded (8 KiB) context is checked for exact version/fields, JSON
duplicates, supported setting values, byte digest and declared scope.
Success emits canonical ASCII JSON bundle bytes (including on Windows)
and an audit with `LOCAL_CONTEXT_MATCH`, context/CSV/bundle digests,
category preamble status and explicit false attestation flags. Incompatible
input exits 2 with no partial stdout. Legacy CSV conversion states
`NOT_PROVIDED`; RSS states `NOT_APPLICABLE`. The original context file,
raw CSV and converter audit must remain together privately; the version 1
bundle does NOT embed the context or prove that it was checked. Verify the
audit's bundle digest when associating it with an opportunity report.
The audit is not signed. The settings, locale, query type, time zone of
provider day boundaries, acquisition time and origin cannot be independently
established from CSV bytes; retain the actual export interface context.
No source homologation, collection permission, automated demand inference,
ranking, or absolute search volumes follow from matching local metadata.
