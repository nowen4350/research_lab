-- Equal weight per published series. Keep pooled country labels separate.
WITH series AS (
    SELECT chapter, commodity, detail, period,
           max(try_cast(raw AS DOUBLE)) FILTER (WHERE country='China') AS china_pct,
           bool_or(country='China') AS named,
           bool_or(country LIKE '%China%' AND country<>'China') AS pooled
    FROM base.minerals
    WHERE section='Import Sources' AND period='2021–24' AND unit='percent'
    GROUP BY chapter,commodity,detail,period
)
SELECT count(*) AS series, countif(named) AS china_listed,
       countif(pooled) AS pooled_label, countif(named AND china_pct IS NULL) AS nonnumeric,
       countif(china_pct>50) AS majority, countif(china_pct>=90) AS at_least_90,
       countif(china_pct=100) AS entire_reported_share
FROM series
