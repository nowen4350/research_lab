-- Trade partners, not beneficial owners, end users or fabrication locations.
WITH flows AS (
    SELECT year, partner_iso3_code AS partner, sum(import_value) AS usd
    FROM base.trade_2020_2024
    WHERE country_iso3_code='USA' AND starts_with(product_hs92_code,'8542')
    GROUP BY ALL
), yearly AS (
    SELECT year, sum(usd) AS total_usd, sum(usd) FILTER (partner='CHN') AS china_usd,
           sum(usd) FILTER (partner='HKG') AS hong_kong_usd FROM flows GROUP BY year
), national AS (
    SELECT year, import_value AS official_sum FROM core.hs92_country_product_year_4
    WHERE country_iso3_code='USA' AND product_hs92_code='8542'
)
SELECT year, total_usd, china_usd, hong_kong_usd,
       round(china_usd * 100.0 / total_usd, 3) AS china_pct,
       total_usd - official_sum AS difference_usd
FROM yearly FULL JOIN national USING(year) WHERE year BETWEEN 2020 AND 2024 ORDER BY year
