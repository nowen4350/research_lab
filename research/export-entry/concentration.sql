-- Compare partner concentration before and after pooling subheadings.
WITH flows AS (
    SELECT year, left(product_hs92_code,4) AS heading, product_hs92_code AS item,
           partner_country_id, sum(import_value) AS dollars
    FROM base.trade_2020_2024
    WHERE country_iso3_code='USA' AND year IN (2020,2024) AND import_value>0
      AND left(product_hs92_code,4) IN ('3002','3004','3005','3006','9018','9019','9021','9022','9402')
    GROUP BY ALL
), items AS (
    SELECT year, heading, item, sum(dollars) AS sales,
           sum(dollars::DOUBLE^2)/sum(dollars)^2 AS hhi
    FROM flows GROUP BY ALL
), detail AS (
    SELECT year, heading, count(*) AS codes, sum(sales) AS total,
           sum(sales*hhi)/sum(sales) AS detailed
    FROM items GROUP BY ALL
), partners AS (
    SELECT year, heading, partner_country_id, sum(dollars) AS amount
    FROM flows GROUP BY ALL
), pooled AS (
    SELECT year, heading, sum(amount::DOUBLE^2)/sum(amount)^2 AS broad
    FROM partners GROUP BY ALL
), reference AS (
    SELECT year, left(product_hs92_code,4) AS heading, sum(import_value) AS reported
    FROM core.hs92_country_product_year_6
    WHERE country_iso3_code='USA' AND year IN (2020,2024)
    GROUP BY ALL
)
SELECT heading, year, codes, round(total/1e9,3) AS usd_bn, total-reported AS delta_usd,
       round(broad,4) AS pooled_hhi, round(detailed,4) AS detailed_hhi,
       round(detailed-broad,4) AS gap
FROM detail JOIN pooled USING(year,heading) LEFT JOIN reference USING(year,heading)
ORDER BY heading,year
