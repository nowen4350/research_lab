-- Triage only. Check each abstract against tables, test definitions and corrections.
SELECT pmid, year, citing_pmids, signal, fragment,
       round(approx_wald_p, 5) AS approx_p, title
FROM reported_intervals JOIN studies USING (pmid)
WHERE signal IS NOT NULL AND citing_pmids >= 100
ORDER BY citing_pmids DESC, pmid, fragment
