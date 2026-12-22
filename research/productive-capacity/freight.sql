-- Pair origins with destinations independently within commodity and mode.
-- Use a full join so one-sided states contribute to totals, zero to overlap.
WITH flows AS (
    SELECT sctg2, dms_mode, dms_origst AS src, dms_destst AS dst,
           tons_2022 AS tons, value_2022 AS dollars
    FROM base.freight
    WHERE trade_type='1' AND sctg2 IN ('32','33','34','35')
), weights AS (
    UNPIVOT flows ON tons, dollars INTO NAME measure VALUE weight
), origins AS (
    SELECT sctg2, dms_mode, measure, src AS state, sum(weight) AS outbound,
           sum(IF(src=dst,weight,0)) AS local_weight FROM weights GROUP BY ALL
), destinations AS (
    SELECT sctg2, dms_mode, measure, dst AS state, sum(weight) AS inbound
    FROM weights GROUP BY ALL
), strata AS (
    SELECT sctg2, dms_mode, measure, sum(outbound) AS total, sum(local_weight) AS observed,
           sum(coalesce(inbound*outbound,0))/nullif(sum(outbound),0) AS expected
    FROM origins FULL JOIN destinations USING(sctg2,dms_mode,measure,state)
    GROUP BY ALL
)
SELECT sctg2, measure, round(100*sum(observed)/sum(total),2) AS within_pct,
       round(100*sum(expected)/sum(total),2) AS independent_pct
FROM strata GROUP BY ALL ORDER BY sctg2, measure
