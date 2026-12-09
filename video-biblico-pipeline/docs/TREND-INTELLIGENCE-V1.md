# Trend Intelligence V1

Trend Intelligence is a lightweight editorial discovery module for Biblr. It
reuses the existing workspace SQLite database and requires no new dependency,
LLM call, paid API, or second database.

## Data sources and boundaries

### Current trends

The collector reads Google's public Trending Now RSS feed:

`https://trends.google.com/trending/rss?geo=BR`

Default markets: BR, US, GB, CA, AU, IN and JP. These international markets
are discovery signals, not proof of Brazilian demand. A topic is marked as an
international signal when it appears outside Brazil; cross-market repetition
raises its preliminary score.

RSS provides a limited current-trends list, approximate traffic buckets,
publication timestamps and related news links. It does not provide percentage
growth, a long-term time series, or a complete list of searches. Repeated
collection builds Biblr's own observation history over time.

### Historical seasonality

The official Google Trends API is an access-limited alpha and documents a
rolling five-year window. To support a 15-year editorial study without
undocumented endpoints, V1 imports CSV files exported by the user from the
Google Trends interface.

Recommended procedure:
1. Open https://trends.google.com/trends/explore.
2. Search one topic, select Brazil (or the intended country).
3. Set a custom range covering the available 15 years.
4. Select monthly granularity when available.
5. Export CSV.
6. Import it using `trends import-history --file ... --geo BR`.

CSV must contain a date/period column followed by one or more term columns.
Accepted period formats include YYYY-MM, YYYY-MM-DD, MM/DD/YYYY and DD/MM/YYYY.
Interest values must be 0–100; blank and <1 values are stored as zero. The
original index is preserved. Importing the same term/period updates that row.

Google Trends values are normalized relative-interest indices, not absolute
search counts. A value of 100 is the peak within the selected comparison and
period; values should not be interpreted as raw demand or compared across
independently scaled exports without care.

## Commands

Collect current trends (default seven markets):

```bat
python scripts\vbp.py trends collect
```

Collect selected markets:

```bat
python scripts\vbp.py trends collect --geo BR --geo US --geo GB
```

Import a historical export:

```bat
python scripts\vbp.py trends import-history --file "D:\Trends\ancient-rome.csv" --geo BR
```

Generate the editorial signal ranking for January 2027:

```bat
python scripts\vbp.py trends report --target-month 2027-01 --limit 10
```

Inspect data coverage:

```bat
python scripts\vbp.py trends status
```

Reports are saved under `workspace/reports/`.

## Preliminary score

V1 uses transparent signal components: approximate traffic bucket, presence
across markets, historical interest in the target month, recurrence across
years, related news links and news presence. It is a sorting aid, not a
prediction of views or a validated editorial-quality model. Every candidate
is flagged for human editorial review.

The seasonal component is unavailable until a matching historical CSV has
been imported. No seasonal score is inferred from live RSS.

## Operational rules

- Collection errors are reported per country; successful markets are retained.
- No trend is automatically converted into an episode or sent to production.
- The user approves the topic before research, script or rendering begins.
- The collector does not scrape undocumented Google Trends Explore endpoints.
- Network access occurs only when the user explicitly runs `trends collect`.
- No API key or LLM budget is required for collection, import or ranking.
