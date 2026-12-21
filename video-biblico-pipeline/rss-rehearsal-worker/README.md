# One-shot synthetic schedule rehearsal

Offline candidate only. This directory contains no deploy configuration,
trigger, route, access key, live acquisition, or production migration.
Do not bind to Charon or operational storage. The schema is for an isolated
synthetic database, separate from the previous manual readback table.

Run from `video-biblico-pipeline` with Node 22+ (built-in SQLite available):

```sh
node --test rss-rehearsal-worker/tests/schedule.test.mjs
python -m unittest discover -s tests -p test_rss_scheduler_rehearsal.py -v
```

The scheduled handler permits only one exact UTC minute, with a 15-minute
arrival grace window, explicit enable flag, and a fixed permanent reservation
key. Incomplete/ambiguous results must be reconciled by readback, not retry.
A completed run has one reservation, two fictional capture rows, one outcome.
Provider-managed delivery and transactional behavior must be separately
validated; local SQLite tests are not cloud evidence. A reset/restore or
different database invalidates the one-shot invariant.

The fixture's digest and manifest are compatible with the existing
`rss-capture-review --hex-rows` contract. Export only these columns in a
private authorized readback, keeping the pre-write manifest pin separately:

```sql
SELECT country, collected_at_utc, request_sha256, payload_sha256, bytes,
       hex(payload) AS payload_hex
FROM synthetic_schedule_captures ORDER BY country;
```

No capture from this rehearsal is valid market evidence. Do not import into
operational State or treat a scheduler success status as proof of completion.
The receipt, row count and exact hash review are the acceptance evidence.
