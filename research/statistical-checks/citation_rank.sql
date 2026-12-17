-- Compare each paper with screened papers from its own publication year.
-- The denominator includes uncited records. Ties count in full.
WITH ranked AS (
    SELECT pmid, year, citing_pmids,
           count(*) OVER (PARTITION BY year) AS papers_in_year,
           count(*) OVER (PARTITION BY year ORDER BY citing_pmids DESC
                          RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS at_least_as_cited
    FROM studies
)
SELECT pmid, year, citing_pmids, at_least_as_cited, papers_in_year,
       round(100.0 * at_least_as_cited / papers_in_year, 2) AS pct_at_least_as_cited
FROM ranked
-- Filter after the window calculation so the denominator stays intact.
WHERE pmid IN (SELECT pmid FROM reported_intervals WHERE signal IS NOT NULL)
ORDER BY pct_at_least_as_cited, pmid
