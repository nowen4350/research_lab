-- 'articles' is the native PubMed table. 'preprints' is the complete catalog.
-- Keep only single DOI-shaped values. Do not guess how to split a compound field.
CREATE TEMP TABLE arxiv_dois AS
SELECT arxiv_id, lower(trim(doi)) AS doi FROM preprints
WHERE regexp_full_match(lower(trim(doi)), '10[.][0-9]{4,9}/[^[:space:]]+');

CREATE TEMP TABLE pubmed_dois AS
SELECT pmid, lower(trim(a.doi)) AS doi FROM articles a
SEMI JOIN arxiv_dois p ON lower(trim(a.doi)) = p.doi;

CREATE TEMP TABLE shared AS
WITH a AS (SELECT doi, count(*) AS arxiv_n FROM arxiv_dois GROUP BY doi),
     p AS (SELECT doi, count(*) AS pubmed_n FROM pubmed_dois GROUP BY doi)
SELECT * FROM a JOIN p USING (doi);

CREATE TEMP VIEW candidates AS
SELECT doi, arxiv_id, pmid, arxiv_n, pubmed_n
FROM shared JOIN arxiv_dois USING (doi) JOIN pubmed_dois USING (doi);
