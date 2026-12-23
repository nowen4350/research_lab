-- Six-digit HS92 machinery and electrical goods. Reported export values
-- are current USD, not numbers of suppliers or units of production.
WITH detail AS (
    SELECT country_iso3_code AS country, year, product_hs92_code AS code, export_value AS usd
    FROM base.hs92_country_product_year_6
    WHERE country_iso3_code IN ('CHN', 'USA')
      AND regexp_full_match(product_hs92_code, '(84|85)[0-9]{4}')
), headings AS (
    SELECT country_iso3_code AS country, year, product_hs92_code AS code, export_value AS usd
    FROM base.hs92_country_product_year_4
    WHERE country_iso3_code IN ('CHN', 'USA')
      AND regexp_full_match(product_hs92_code, '(84|85)[0-9]{2}')
)
SELECT * FROM detail UNION ALL SELECT * FROM headings
