WITH checkable AS (
    SELECT pmid, count(*) AS pairs, count(p_value) AS paired_p,
           count(signal) AS flags,
           bool_or(signal IN ('outside interval', 'limits reversed')) AS interval_flag,
           bool_or(signal = 'check p-value') AS p_flag
    FROM reported_intervals GROUP BY pmid
), bins AS (
    SELECT CASE WHEN citing_pmids = 0 THEN '0'
                WHEN citing_pmids < 10 THEN '1-9'
                WHEN citing_pmids < 50 THEN '10-49'
                WHEN citing_pmids < 100 THEN '50-99'
                ELSE '100+' END AS citations, citing_pmids, year, c.*
    FROM studies LEFT JOIN checkable c USING (pmid)
)
SELECT citations, count(*) AS screened, count(pairs) AS checkable,
       countif(paired_p > 0) AS testable_p, countif(flags > 0) AS flagged,
       round(100.0 * countif(flags > 0) / nullif(count(pairs), 0), 2) AS pct,
       countif(interval_flag) AS interval_flags, countif(p_flag) AS p_flags
FROM bins GROUP BY citations ORDER BY min(citing_pmids);
