-- Approved product baskets are deliberately disjoint. The Atlas series uses HS92.
WITH flows AS (
    SELECT year, partner_iso3_code AS partner,
           IF(starts_with(product_hs92_code,'8542'),'8542',product_hs92_code) AS code,
           sum(import_value) AS usd
    FROM bilateral.trade_2020_2024
    WHERE country_iso3_code='USA' AND year BETWEEN 2020 AND 2024
      AND (starts_with(product_hs92_code,'8542')
           OR product_hs92_code IN ('740311','740811','850110','850511','853400'))
    GROUP BY ALL
), partners AS (
    SELECT year,code,sum(usd) AS total,
           coalesce(sum(usd) FILTER (partner='CHN'),0) AS cn,
           coalesce(sum(usd) FILTER (partner='HKG'),0) AS hk,
           min(partner) FILTER (partner<>'CHN' AND usd=best) AS biggest_other,
           max(best) AS biggest_other_usd
    FROM (
        SELECT *,max(usd) FILTER (partner<>'CHN') OVER (PARTITION BY year,code) AS best
        FROM flows
    ) t GROUP BY year,code
), national AS (
    SELECT year,product_hs92_code AS code,import_value AS official
    FROM core.hs92_country_product_year_4
    WHERE country_iso3_code='USA' AND product_hs92_code='8542' AND year BETWEEN 2020 AND 2024
    UNION ALL
    SELECT year,product_hs92_code,import_value AS official
    FROM core.hs92_country_product_year_6
    WHERE country_iso3_code='USA' AND year BETWEEN 2020 AND 2024
      AND product_hs92_code IN ('740311','740811','850110','850511','853400')
)
SELECT year,code,total,cn,hk,biggest_other,biggest_other_usd,
    total-official AS difference,round(cn*100/total,3) AS cn_pct,
    round(cn*100/(total-cn),3) AS other_growth_pct,
    round(100*greatest(0, total-1.25*(total-cn))/total,3) AS uncovered_pct
FROM partners FULL JOIN national USING (year,code)
ORDER BY year,code;
