-- Data-only selection, candidate isolated window DB. Export each result array
-- privately. No aggregation of payload hex into a potentially oversized row.
SELECT id, plan_sha256, start_utc, end_utc FROM rss_window_plan;
SELECT day_utc, country, slot_utc, request_sha256, plan_sha256
FROM rss_window_reservations ORDER BY day_utc, country;
SELECT day_utc, country, status, reason, collected_at_utc, payload_sha256,
       bytes, CASE WHEN payload IS NULL THEN NULL ELSE hex(payload) END AS payload_hex
FROM rss_window_outcomes ORDER BY day_utc, country;
