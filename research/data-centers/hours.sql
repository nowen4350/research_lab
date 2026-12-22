-- Pacific standard time year. One balancing authority contributes at most once per UTC hour.
WITH hours AS (
    SELECT "Balancing Authority" AS ba, Region,
        strptime("UTC Time at End of Hour", '%m/%d/%Y %I:%M:%S %p') AS ending,
        coalesce("Net Generation (MW) from Solar without Integrated Battery Storage (Adjusted)",
                 "Net Generation (MW) from Solar (Adjusted)")::DOUBLE AS sun,
        coalesce("Net Generation (MW) from Wind without Integrated Battery Storage (Adjusted)",
                 "Net Generation (MW) from Wind (Adjusted)")::DOUBLE AS wind
    FROM read_csv(?, header=true, all_varchar=true, union_by_name=true)
)
SELECT IF(grouping(Region)=1,'pooled',Region) AS scope, ending, count(*) AS entries,
    count(DISTINCT ba) AS ids, count(sun) AS n_sun, count(wind) AS n_wind,
    sum(sun) AS solar_mw, sum(wind) AS wind_mw
FROM hours
WHERE ending > TIMESTAMP '2023-01-01 08:00:00'
  AND ending <= TIMESTAMP '2026-01-01 08:00:00'
GROUP BY GROUPING SETS ((ending), (Region,ending))
ORDER BY scope, ending
