WITH source AS (
    SELECT country_id, year, product_hs92_code AS code, export_rca AS rca, distance, export_value
    FROM base.hs92_country_product_year_4
    WHERE year IN (1997,1999,2002,2004,2007,2009,2012,2014,2017,2019,2024)
)
SELECT a.country_id AS country, a.code AS code, a.rca AS rca, a.year AS cohort, left(a.code,2) AS sector,
       a.code IN ('3002','3004','3005','3006','9018','9019','9021','9022','9402') AS medical,
       CASE WHEN a.rca=0 THEN -1 ELSE floor(10*a.rca)::INTEGER END AS position_band,
       CASE WHEN c.export_value<1e10 THEN 1 WHEN c.export_value<1e11 THEN 2 ELSE 3 END AS size_band,
       coalesce(sign(a.rca-lagged.rca),2) AS trend,
       100*(position_band+1)+10*size_band+trend AS basis,
       CASE WHEN a.distance<0.70 THEN 1 WHEN a.distance<0.85 THEN 2 WHEN a.distance<0.92 THEN 3
            WHEN a.distance<0.96 THEN 4 ELSE 5 END AS proximity,
       b.rca>=1 AS crossed, b.rca>=1 AND b.export_value>=1e6 AS substantial
FROM source a JOIN base.hs92_country_year c USING (country_id,year)
LEFT JOIN source b ON b.country_id=a.country_id AND b.code=a.code AND b.year=a.year+5
LEFT JOIN source lagged ON lagged.country_id=a.country_id AND lagged.code=a.code AND lagged.year=a.year-2
WHERE a.year IN (1999,2004,2009,2014,2019) AND a.rca>=0 AND a.rca<1
    AND a.distance IS NOT NULL AND c.export_value IS NOT NULL
