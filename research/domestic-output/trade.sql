-- US side of HS92 trade, chapters 28-96. A missing row stays missing. Exports can be re-exports.
CREATE TEMP VIEW trade AS
SELECT product_hs92_code AS code, year, import_value AS m, export_value AS x,
    import_value / nullif(import_value + export_value, 0) AS share
FROM base.hs92_country_product_year_6
WHERE country_iso3_code = 'USA' AND regexp_full_match(product_hs92_code, '[0-9]{6}')
    AND left(product_hs92_code, 2) BETWEEN '28' AND '96'
    AND (year BETWEEN 1995 AND 1997 OR year BETWEEN 2022 AND 2024);

CREATE TEMP VIEW products AS
SELECT code,
    count(share) FILTER (year <= 1997) = 3 AND count(share) FILTER (year >= 2022) = 3 AS complete,
    sum(m) FILTER (year <= 1997) / 3e6 AS early_m, sum(m) FILTER (year >= 2022) / 3e6 AS late_m,
    sum(m) FILTER (year <= 1997) / nullif(sum(m + x) FILTER (year <= 1997), 0) AS early,
    sum(m) FILTER (year >= 2022) / nullif(sum(m + x) FILTER (year >= 2022), 0) AS late,
    min(share) FILTER (year <= 1997) AS early_min, max(share) FILTER (year <= 1997) AS early_max,
    min(share) FILTER (year >= 2022) AS late_min
FROM trade GROUP BY code;
