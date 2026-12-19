# Source Ingestion Engine V1 — provider-neutral collection

**Delivery:** BIBLR-MVP2-MOTION-001 · **WIP:** 1 · **Budget:** R$ 0 incremental  
**Baseline:** main `250d846719ce7e2a4428448b7326a64a920273cc` (PR #180 merged; post-merge CI #2362 SUCCESS).  
**State:** implementation candidate in PR; no scheduled job, external deployment, billing, credential or provider promotion activated.

## 1. O que estamos fazendo

The previous M2-01 work supplied source contracts and offline payload validators. Individual collectors already existed for Google Trends RSS and registered Alerts feeds, while GDELT and Wikimedia had offline importers. They were not coordinated by a single provider-neutral collection entrypoint.

This slice adds one bounded orchestrator, `vbp.source_ingestion`, and the CLI command `vbp sources`. Its purpose is to reduce repeated manual handling: a single invocation can collect from multiple read-only APIs/feeds, isolate failures, persist normalized observations and append a run ledger.

It does **not** make sources homologated, does not create a demand ranking and does not change the editorial approval gate.

## 2. Como vamos chegar lá

### Architecture

- Reuse existing `trend_intelligence.collect` for Google's public Trending Now RSS.
- Reuse `alert_intelligence.collect_feed` for feeds already registered in the local workspace. Feed URLs remain in the existing private local database and are not copied into the new run ledger.
- Call the official GDELT DOC 2.0 JSON endpoint in `TimelineVolRaw` mode with explicit closed UTC windows.
- Call the official Wikimedia Analytics Pageviews REST endpoint for an explicitly selected article and edition.
- Call GitHub REST Search for public repositories. This is a developer-ecosystem signal, not audience demand or proof of commercial interest.
- Reuse `SafeWebFetcher` for JSON endpoints, retaining DNS/IP validation, HTTPS checks, redirect controls, timeout and byte bounds. Its accepted response types now include JSON and GitHub's vendor JSON type.
- Store source-specific observations in append-only `source_ingestion_observations`; store each provider execution in append-only `source_ingestion_runs`. Existing Trends and Alerts tables remain the canonical stores for their detailed provider payloads.

### First-wave adapters

| Source ID | Access | Persisted signal | Important limitation |
|---|---|---|---|
| `trends.rss` | Public RSS, fixed official endpoint | Trend item presence by returned market | Traffic labels such as `10K+` are not exact counts; they are not converted to numeric demand |
| `alerts.rss` | Existing curated RSS/Atom feeds | Existing alert entries plus run summary | Feed registration remains explicit; no public Google Alerts account API is claimed |
| `gdelt.events` | Public JSON API | Matching and monitored article counts | Media coverage is not search demand, public opinion or factual verification |
| `wikimedia.pageviews` | Public REST API | Per-article pageviews | No audience-country field; `ZZ` sentinel excludes it from market scoring |
| `github.repositories` | Public REST API | Repository star snapshots and metadata | Search rank/stars are developer-ecosystem signals; no code cloning or README scraping |

All five remain `UNVERIFIED` / `not_approved` in the Source Registry. GDELT, Wikimedia and GitHub records with `ZZ` are not eligible for country-level scoring. Provider-native metrics remain separate; no raw-score summation or cross-provider normalization is introduced.

### Bounded operation

- Network access requires `--confirm-network` on every collection invocation.
- Maximum 5 GDELT queries, 5 GitHub queries and 10 Wikimedia pages per run.
- GDELT and Wikimedia windows are 8–90 completed UTC days; default is 14.
- GitHub Search is serial, with up to 30 results per query; unauthenticated search is capped by GitHub at 10 requests/minute. The runner deliberately avoids parallel polling.
- Invalid JSON, duplicate keys, non-finite numbers, unexpected media types, unexpected repository URLs and malformed provider fields fail closed.
- One provider/query failure does not cancel the other selected sources. Results are `ok`, `partial`, `error` or `skipped`.
- No external code is cloned. No private feed URL, token, raw response body or user credential is added to the public repository.

### CLI

From `video-biblico-pipeline`:

```cmd
python scripts/vbp.py sources collect --source trends.rss --source alerts.rss --source gdelt.events --gdelt-query "Dead Sea Scrolls" --source wikimedia.pageviews --wiki-page pt.wikipedia:Rute --source github.repositories --github-query "Dead Sea Scrolls" --confirm-network
python scripts/vbp.py sources status
```

Optional sources without configured queries/pages, or Alerts with no registered feeds, return `skipped`; they do not fail the entire run. The command writes to the existing local `estado.sqlite3` workspace.

## 3. What is intentionally not automated yet

1. **Google Trends API alpha:** official access is limited to accepted alpha testers. Do not build production dependency until access is granted.
2. **BigQuery Trends:** the public international dataset remains a candidate. Sandbox supports read-only query evaluation without a billing account/card, but it does not support scheduled queries or continuous queries. A programmatic `jobs.query` client also needs account-controlled OAuth. No user session or credentials are available to this runtime.
3. **Google Alerts account setup:** the current adapter consumes registered RSS/Atom feeds. It does not create alert rules in the user's Google account. Gmail API integration would require a separate least-privilege OAuth decision.
4. **China:** Baidu Index does not publish an open API. No undocumented endpoint or prohibited scraping is used.
5. **Russia:** Yandex Wordstat has an official API but requires OAuth and granted access. The adapter stays gated until the account authorization and quotas are known.
6. **Scheduling and durable remote storage:** this PR implements the collector and local run ledger, not a recurring cloud job. GitHub Actions runners are ephemeral; a schedule without a deliberate durable, private-safe persistence design would lose the working database or expose private feed data. No cron, deployment, external service or recurring collection is activated here.

The next engineering slice is to design scheduled execution plus durable storage with the user's zero-cost and privacy boundaries. It must not publish private feed URLs or credentials. Only after that design is tested should a recurring schedule be enabled.

## 4. Validation and acceptance

- Unit tests use synthetic fixtures and injected fetchers; CI does not call external APIs.
- Test source isolation, request construction, provenance, append-only storage, JSON strictness, URL allowlists, duplicate suppression, missing-source behavior and explicit network confirmation.
- CI validates the exact PR head and post-merge SHA. A green CI run is not external source homologation.
- Live API collection, source terms review, coverage validation and source scoring remain separate acceptance gates.

## 5. Transversal audit — this cycle

| Project | Evidence reviewed | Decision |
|---|---|---|
| Biblr | Current main, Source Registry, Trends/Alerts collectors, GDELT/Wikimedia converters, SafeWebFetcher, CLI, existing tests and M2-01 checkpoint | Reuse existing modules; add only the missing orchestration boundary and run ledger |
| ICS | `marketplace_trends.py` SHA `4076a1044e555706259d3317003d157f273d2497`; `market_feed_ingest.py` SHA `16c67a80b5440ed29ba011397fda9ef344aef3a1`; `providers.py` SHA `5733e27b998cc9f616ba1f33beec283d8d43cee1` | Reuse the design principle of explicit authorization, bounded provider ports and fail-closed parsing only. ICS remains paused; no code/data transferred |
| PIA | `MANDATE.md` SHA `e5f528cb7f3fe4c8e1a9669b2f9ba940895a48ef`; `CROSS-PORTFOLIO-INTELLIGENCE.md` SHA `40e296281daf5db8860527013d4c054c2e2bf3a1` | PIA is frozen and remains auditor/recommender; sanitized knowledge reuse only. No PIA change |
| AVP | PIA mandate and portfolio execution-control contract SHA `c3173cc538cef0f1da1b25ff7a6d97c61432c92`; owner-scoped repository search | Preserve WIP=1 and AVP decision boundary. No separate AVP repository surfaced in the owner-scoped repository search; no AVP write |
| External references | Google Trends API alpha, BigQuery Sandbox and jobs.query docs, GDELT DOC API, Wikimedia Analytics API/access policy, GitHub REST Search and rate-limit docs | Official documented interfaces only. No third-party dependency added |

No new Python package or license dependency. Existing Python standard library, SQLite and hardened Biblr fetcher are reused. No other repository was modified.

## 6. Next steps

1. Merge and reconcile this collector foundation after exact-head CI.
2. Add a canonical query planner that derives per-language GDELT/GitHub searches and Wikimedia article targets only from curated topic aliases.
3. Design private-safe scheduled execution and durable storage; evaluate existing free infrastructure without activating it.
4. Add BigQuery REST query support only after OAuth/Sandbox constraints are proven.
5. Request Yandex API access only if it remains useful; keep Baidu behind a documented manual/alternative-source boundary.
6. Homologate each source independently with real payload, terms, coverage, freshness and reliability evidence.
7. Only then enable Global Topic Intelligence ranking; preserve human editorial review and the separate Learning Loop.
