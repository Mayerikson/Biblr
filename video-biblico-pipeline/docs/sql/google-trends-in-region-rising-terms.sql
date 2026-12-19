-- Biblr M2-01B — India regional rising terms.
-- Replace the region-code placeholder only with a code returned by the inventory query.
-- Run alone in BigQuery Sandbox. No table writes.
SELECT
  refresh_date,
  week,
  country_code,
  country_name,
  region_code,
  region_name,
  term,
  score,
  rank,
  percent_gain
FROM `bigquery-public-data.google_trends.international_top_rising_terms`
WHERE refresh_date = DATE_SUB(CURRENT_DATE('UTC'), INTERVAL 1 DAY)
  AND country_code = 'IN'
  AND region_code = 'REPLACE_WITH_REGION_CODE'
ORDER BY week DESC, rank ASC, term
LIMIT 25;
