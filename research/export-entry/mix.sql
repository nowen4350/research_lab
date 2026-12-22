-- Follow-up selected after looking at concentration.sql. Restrict to common codes.
WITH flows AS (
    SELECT year, product_hs92_code AS item, partner_country_id, sum(import_value) AS usd
    FROM base.trade_2020_2024
    WHERE country_iso3_code='USA' AND year IN (2020,2024)
      AND product_hs92_code LIKE '9021%' AND import_value>0
    GROUP BY ALL
), items AS (
    SELECT year, item, sum(usd) AS value_usd, sum(usd::DOUBLE^2)/sum(usd)^2 AS hhi
    FROM flows GROUP BY ALL
), common AS (
    SELECT item, a.hhi AS old, b.hhi AS recent,
           a.value_usd/sum(a.value_usd) OVER () AS w0,
           b.value_usd/sum(b.value_usd) OVER () AS w1
    FROM items a JOIN items b USING (item)
    WHERE a.year=2020 AND b.year=2024
)
SELECT coalesce(item,'total') AS code,
       round(sum(w0*old),5) AS base_hhi,
       round(sum(w0*recent),5) AS fixed_mix_hhi,
       round(sum(w1*recent),5) AS final_hhi,
       round(sum(w0*(recent-old)),5) AS within_change,
       round(sum((w1-w0)*recent),5) AS mix_change,
       round(sum(w1*(recent-old)),5) AS within_at_final_mix
FROM common GROUP BY ROLLUP(item) ORDER BY code
