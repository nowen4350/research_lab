-- Use one row per selected country, heading and follow-up year.
-- Aggregate available HS6 exports before checking the reporting gaps.
WITH requested AS (
    SELECT s.*,cohort+k AS year FROM shortlists s CROSS JOIN (VALUES (3),(4),(5)) y(k)
), small AS (
    SELECT country_id, year, left(product_hs92_code,4) AS product_hs92_code, export_value
    FROM base.hs92_country_product_year_6
    WHERE year BETWEEN 2007 AND 2024
), totals AS (
    SELECT country_id, year, product_hs92_code, sum(export_value) AS usd
    FROM small SEMI JOIN requested USING (country_id,year,product_hs92_code)
    GROUP BY ALL
)
SELECT CASE WHEN p.year IS NULL THEN 'missing_heading'
            WHEN p.export_value IS NULL THEN 'no_value' ELSE 'reported' END AS coverage,
       count(*) AS requested_rows, count(usd) AS with_detail,
       count(*) FILTER (WHERE usd>=1000000) AS detail_over_floor,
       count(*) FILTER (WHERE usd=p.export_value) AS equal_dollars,
       count(*) FILTER (WHERE (usd>=1000000)<>(p.export_value>=1000000)) AS different_side
FROM requested r LEFT JOIN base.hs92_country_product_year_4 p USING(country_id,year,product_hs92_code)
LEFT JOIN totals USING(country_id,year,product_hs92_code)
GROUP BY ALL ORDER BY coverage
