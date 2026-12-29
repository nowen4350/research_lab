-- Separate archive pass. Group before joining. Keep US exports elsewhere even on exit
-- from BOTH evaluation markets. Do not use these contemporaneous aggregates to predict.
WITH flow AS (
    SELECT k, j = 156 AS here, i = 842 AS us,
           j NOT IN (156, 392, 842) AND i NOT IN (156, 392) AS away,
           (v * 1000)::BIGINT AS value_usd, (q * 1000)::BIGINT AS kg
    FROM read_csv($filename, header = true, nullstr = ['', 'NA'], columns = {
        't': 'INTEGER', 'i': 'INTEGER', 'j': 'INTEGER', 'k': 'VARCHAR',
        'v': 'DECIMAL(18,3)', 'q': 'DECIMAL(18,3)'})
    WHERE IF(t = $year, true, error('Mixed years'))
)
SELECT k, countif(here) AS reporting,
       sum(CASE WHEN here AND us THEN value_usd ELSE 0 END) AS us_value,
       CASE WHEN countif(here AND us AND kg IS NULL) = 0
            THEN sum(CASE WHEN here AND us THEN kg ELSE 0 END) END AS us_kg,
       CASE WHEN countif(here AND NOT us AND kg IS NULL) = 0
            THEN sum(CASE WHEN here AND NOT us THEN kg ELSE 0 END) END AS outside_kg,
       coalesce(sum(kg) FILTER (away AND us), 0) AS us_away,
       coalesce(sum(kg) FILTER (away AND NOT us), 0) AS others_away,
       coalesce(sum(value_usd) FILTER (away AND us), 0) AS us_total,
       coalesce(sum(value_usd) FILTER (away AND NOT us), 0) AS others_total,
       coalesce(sum(value_usd) FILTER (away AND us AND kg IS NULL), 0) AS us_missing,
       coalesce(sum(value_usd) FILTER (away AND NOT us AND kg IS NULL), 0) AS others_missing
FROM flow
GROUP BY k
