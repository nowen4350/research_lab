-- Recompute the 1 GW screen directly from the five agency files in integer kWh.
-- A deficit crossing year-end omits one interior interval. Its maximum equals
-- the annual deficit minus the smallest interior sum, with empty runs allowed.
WITH demand AS (
    SELECT
        strptime("UTC Time at End of Hour", '%m/%d/%Y %I:%M:%S %p') - INTERVAL 7 HOUR AS stamp,
        replace("Demand (MW) (Adjusted)", ',', '')::INTEGER AS draw
    FROM read_csv($area, all_varchar = true, union_by_name = true)
    WHERE "Balancing Authority" = 'TVA' AND year(stamp) = 2025
), units AS (
    SELECT
        "Unit ID" AS uid,
        "Date"::TIMESTAMP + "Hour"::INTEGER * INTERVAL 1 HOUR AS stamp,
        CASE WHEN "Operating Time"::DECIMAL(6, 3) = 0 THEN 0
             ELSE ("Gross Load (MW)"::DECIMAL(10, 3) *
                   "Operating Time"::DECIMAL(6, 3) * 1000)::BIGINT END AS kwh
    FROM read_csv($supply, all_varchar = true, union_by_name = true)
    WHERE ("Facility ID" = '47' AND "Unit ID" IN ('CCT9', 'CCT10', 'CCT11'))
       OR ("Facility ID" = '1378' AND "Unit ID" IN ('PCC5', 'PCC6', 'PCC7'))
), ranked AS (
    SELECT stamp, row_number() OVER (ORDER BY draw DESC, stamp DESC) AS rn
    FROM demand WHERE draw IS NOT NULL
), hourly AS (
    SELECT stamp, sum(kwh) AS production
    FROM units GROUP BY stamp
    HAVING count(DISTINCT uid) = 6 AND count(kwh) = 6 AND count(*) = 6
), ceiling AS (
    SELECT sum(hi) AS cap FROM (SELECT max(kwh) AS hi FROM units GROUP BY uid)
), series AS (
    SELECT stamp, rn, cap, production, 1000000 - cap + production AS gap,
           sum(1000000 - cap + production) OVER (ORDER BY stamp) AS accum
    FROM ranked JOIN hourly USING (stamp) CROSS JOIN ceiling
), extrema AS (
    SELECT *,
           accum - least(0, min(accum) OVER (ORDER BY stamp)) AS run,
           greatest(0, max(accum) OVER (ORDER BY stamp)) - accum AS recovered
    FROM series
)
SELECT count(DISTINCT stamp), max(cap), sum(production), countif(gap > 0),
       countif(gap > 0 AND rn <= 100),
       CASE WHEN sum(gap) <= 0 THEN greatest(max(run), sum(gap) + max(recovered)) END,
       min(cap - production), sum(greatest(0, gap))
FROM extrema;
