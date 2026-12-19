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
