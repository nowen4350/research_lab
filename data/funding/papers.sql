-- Keep the full denominator for shared credit, including other projects and repeated links.
CREATE TABLE output.links AS
WITH relevant AS (
    SELECT pmid FROM links SEMI JOIN awards.projects USING (project)
)
SELECT pmid, project FROM links SEMI JOIN relevant USING (pmid)
ORDER BY pmid, project;

CREATE TABLE output.paper_years AS
SELECT pmid, pub_year FROM paper_years ORDER BY pmid;
