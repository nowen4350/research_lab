-- Find papers discussing bias from requiring survival long enough to be treated.
-- A mention may be the authors' own correction. Read how each risk set was formed.
SELECT pmid, year, citing_pmids, title
FROM studies
WHERE citing_pmids >= 100
  AND regexp_matches(abstract,
      'immortal[- ]time|surviv(or|al) (treatment selection )?bias|time[- ]related bias', 'i')
ORDER BY citing_pmids DESC, pmid
