-- Look for correction notices that contain the original title. This cannot find
-- every notice. Check the journal and the live PubMed entry before interpreting.
WITH flagged AS (
    SELECT DISTINCT s.pmid, lower(rtrim(s.title, '. ')) AS title
    FROM reported_intervals r JOIN studies s USING (pmid)
    WHERE s.citing_pmids >= 100 AND r.signal IS NOT NULL
), notices AS MATERIALIZED (
    SELECT pmid, title, doi FROM articles
    WHERE list_has_any(publication_types, ['Published Erratum', 'Retraction of Publication'])
)
SELECT f.pmid, n.pmid AS notice_pmid, n.doi, n.title
FROM flagged f JOIN notices n ON contains(lower(n.title), f.title)
WHERE f.pmid <> n.pmid AND length(f.title) >= 25
ORDER BY f.pmid, notice_pmid
