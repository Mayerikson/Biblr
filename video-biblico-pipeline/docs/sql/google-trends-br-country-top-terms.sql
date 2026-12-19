-- Biblr M2-01B — Brazil country-level top terms, if the dataset exposes national rows.
-- Run this statement alone in BigQuery Sandbox. No table writes.
SELECT
  refresh_date,
  week,
  country_code,
  country_name,
  region_code,
  region_name,
  term,
  score,
  rank
FROM `bigquery-public-data.google_trends.international_top_terms`
WHERE refresh_date = DATE_SUB(CURRENT_DATE('UTC'), INTERVAL 1 DAY)
  AND country_code = 'BR'
  AND region_code IS NULL
  AND region_name IS NULL
ORDER BY week DESC, rank ASC, term
LIMIT 25;
