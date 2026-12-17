-- Counts overlap across checks. Each pair is one mention in one abstract.
WITH cohorts AS (
    SELECT pmid, 'all screened' AS cohort FROM studies
    UNION ALL
    SELECT pmid, '100+ citing PMIDs' FROM studies WHERE citing_pmids >= 100
)
SELECT cohort, count(DISTINCT c.pmid) AS screened,
       count(DISTINCT i.pmid) AS with_pair, count(i.pmid) AS pairs,
       count(p_value) AS paired_p, count(signal) AS flags,
       count(DISTINCT c.pmid) FILTER (WHERE signal IS NOT NULL) AS flagged_papers,
       countif(signal = 'outside interval') AS outside_ci,
       countif(signal = 'limits reversed') AS reversed_ci,
       countif(signal = 'check p-value') AS check_p
FROM cohorts c LEFT JOIN reported_intervals i USING (pmid)
GROUP BY cohort ORDER BY screened DESC
