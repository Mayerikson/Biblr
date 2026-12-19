-- Biblr M2-01B — one Brazil region's top terms.
-- First run google-trends-br-region-inventory.sql, then replace the placeholder
-- with an exact region_code returned by that query. Run this statement alone.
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
  AND region_code = 'REPLACE_WITH_REGION_CODE_FROM_INVENTORY'
ORDER BY week DESC, rank ASC, term
LIMIT 25;
