-- Biblr M2-01B — read-only discovery of available Brazil regions.
-- Run this statement alone in BigQuery Sandbox. No table writes.
SELECT DISTINCT
  country_code,
  country_name,
  region_code,
  region_name
FROM `bigquery-public-data.google_trends.international_top_terms`
WHERE refresh_date = DATE_SUB(CURRENT_DATE('UTC'), INTERVAL 1 DAY)
  AND country_code = 'BR'
ORDER BY region_name, region_code
LIMIT 100;
