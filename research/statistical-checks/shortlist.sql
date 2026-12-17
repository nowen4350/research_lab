-- Example subject search. Change the expressions or the threshold to explore a new question.
SELECT pmid, year, citing_pmids, title
FROM studies
WHERE citing_pmids >= 100
  AND (
    (regexp_matches(title, 'influenza', 'i') AND regexp_matches(title, 'vaccin', 'i'))
    OR (regexp_matches(title, 'antidepressant', 'i') AND regexp_matches(title, 'autism', 'i'))
    OR (regexp_matches(title, 'gabapentin', 'i') AND regexp_matches(title, 'opioid', 'i'))
    OR (regexp_matches(title, 'dementia|alzheimer', 'i')
        AND regexp_matches(title, 'proton pump|benzodiazepine|anticholinergic', 'i'))
    OR (regexp_matches(title, 'coffee', 'i') AND regexp_matches(title, 'mortality', 'i'))
  )
ORDER BY citing_pmids DESC, pmid LIMIT 40
