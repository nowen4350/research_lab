-- Compare two releases as published. Matching headings can have different scope.
WITH world AS (
    SELECT cmdCode, classificationCode, primaryValue FROM com.import3002 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import3004 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import3005 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import3006 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import9018 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import9019 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import9021 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import9022 WHERE partnerCode=0
    UNION ALL
    SELECT cmdCode, classificationCode, primaryValue FROM com.import9402 WHERE partnerCode=0
), atlas AS (
    SELECT product_hs92_code AS cmdCode, import_value
    FROM base.hs92_country_product_year_4
    WHERE country_iso3_code='USA' AND year=2024
)
SELECT cmdCode, classificationCode, round(primaryValue/1e9,3) AS comtrade_bn,
       round(import_value/1e9,3) AS atlas_bn,
       round(100*(import_value/primaryValue-1),2) AS difference_pct
FROM world LEFT JOIN atlas USING(cmdCode) ORDER BY cmdCode
