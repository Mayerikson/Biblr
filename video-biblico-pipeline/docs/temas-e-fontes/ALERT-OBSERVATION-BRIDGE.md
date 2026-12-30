# M2-01 — Offline Alerts observation bridge (2026-12-19)

## 1. O que estamos fazendo
IN-SCOPE implementation, BIBLR-MVP2-MOTION-001 ACTIVE, WIP=1.
PR #173 MERGED (`f50bd22cf17c8b40c657447e715f0b0194b2c957`), [CI #2329](https://github.com/Mayerikson/Biblr/actions/runs/50441821105) PASS.
Existing Alerts intake registers curated RSS/Atom feeds and stores unverified
entries. Its reports are not provenance-bound opportunity metrics. Bind local
feed payload to the same observation schema as Trends; keep network collection
and human source/content reviews separate.

## 2. Como vamos chegar lá
- Extract existing RSS/Atom parser into pure stdlib module; existing imports
  and store API remain compatible. XML parser target rejects any DTD, including
  after long comments and in UTF-16; malformed links normalize to the existing
  error type. Reject >500 entries rather than silently truncate. Max 1 MB.
- Local converter `python -m vbp.alert_observations`: no network, SQLite or
  link dereferencing. Requires non-secret local alias, ISO capture time with
  offset, market, locale and content type; these are operator assertions,
  not proof of source, market or language. RSS and Atom map to existing
  alerts.rss registry ID. Raw bytes SHA-256 and feed alias/hash scope series.
- Relative links checked syntactically against reserved .invalid base, not
  the private feed URL; never fetched. Existing parser extracts title,
  optional ID/GUID or link; duplicate parsed identities with conflicting
  title/link rejected. Normalized identical titles collapse to a single
  presence signal; parser retains legacy filtering/normalization and does
  not prove independent articles or exhaustive feed coverage. Article dates
  do not determine the snapshot window: UTC capture day is recorded.
- Coverage unknown; value 1 means presence of a title, never volume,
  relevance, independent corroboration, demand, or editorial approval.
  Empty feed produces empty observations, not zero demand.
- No feed URL, article URL, parsed IDs, alias or summaries emitted as fields.
  Titles themselves can contain personal or sensitive text; outputs and
  raw input remain local, not automatically sanitized for public commits.
  Audit stderr has counts, payload hash and explicit non-authorization.
- Shared ASCII-safe observation encoder moved to registry_reporting;
  same 500 record/256 KiB output limits, consistent with existing loader.

CMD from application root, substitute real private file and actual capture timestamp:

```cmd
python -m vbp.alert_observations "C:\private\alerts.xml" --content-type application/rss+xml --feed-alias biblical-local --geo BR --locale pt-BR --collected-at 2026-12-19T01:00:00-03:00 > "%TEMP%\biblr-alert-observations.json" 2> "%TEMP%\biblr-alert-audit.json"
python scripts\vbp.py topics report --registry-manifest config\intelligence-registry.example.json --registry-observations "%TEMP%\biblr-alert-observations.json"
```

Atom uses application/atom+xml. Valid conversion exits 0, invalid input 2;
governed readiness still exits 4. Source contexts and rights must be reviewed.
No real RSS/Atom or CSV supplied during this cycle.

### Validation
7 new synthetic tests + 7 Trends adapter tests + 14 registry tests = 28 PASS
via unittest discovery; compileall PASS. Legacy Alert tests/full suite NOT_RUN
locally (partial checkout); required GitHub CI. No independent reviewer.
Rollback by revert; no schema or runtime state migration.

### Auditoria transversal (read-only)
| Source refreshed | Disposition |
|---|---|
| Biblr alert_intelligence.py blob 9a8288abcff713d27caa0a00b567e04cda884ac5 | Reuse parser/store boundaries; reject DTD and oversized entry lists, separate snapshot presence from research import and ranking. |
| ICS marketplace_trends.py 4076a1044e555706259d3317003d157f273d2497 | Explicit bounded adapter + redacted provenance; pattern only. No ICS data or code copied. |
| PIA Opportunity Learning spec e9f028b8727c9507710005e8b5f7f76b784d4d5c | Unknown remains unknown and sanitized knowledge only. No activation. |
| AVP active-delivery.yml ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f, execution board 2f2e3beb52ce08b923cf473768d2f4bba9dd3cd0 | WIP unchanged. No parallel initiative. ICS paused, PIA frozen. |
| [Python XML security](https://docs.python.org/3/library/xml.html#xml-security), [RSS 2.0 specification](https://www.rssboard.org/rss-2-0-10), [Atom RFC 4287](https://datatracker.ietf.org/doc/html/rfc4287) | XML is untrusted; preserve bounded parsing, do not interpret GUID as URL or equate capture with publication. Source-provided identity is not independent verification. |

No new library, license dependency, provider, recurring cost, DB write,
external account access or publication. Standard library chosen over new
dependency for bounded offline use; keep parser/Python/Expat patched.
External research: public Trends RSS URL attempted through web retrieval,
not accessible as raw file; no real payload captured or hashed. This is not
proof that the source itself is down. No data from the source was invented.
Do not claim reuse of previously reviewed assets or restart MVP1.

## 3. Próximos passos
Next action: obtain real owner-exported Trends CSV or raw public RSS capture
and actual capture context to run the converters and governed readiness
locally. Optional curated Alerts feed file likewise local and private.
M2-01B remains BLOCKED (real source homologation), M2-01C NOT_RUN. Do not
build a production ranking on synthetic observations; no external account
activation or cost. No other repository written.
