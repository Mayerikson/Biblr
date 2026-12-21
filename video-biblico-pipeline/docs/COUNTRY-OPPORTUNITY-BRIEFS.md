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
