-- One row per new, parent-level R01 project in a single fiscal year.
CREATE TEMP TABLE candidates AS
SELECT project, application_id, total_cost
FROM projects
WHERE fy = getvariable('fy') AND activity = 'R01'
  AND application_type = '1' AND subproject IS NULL;

-- The awarding subagency distinguishes NIH from other users of R01 codes.
-- Sign and fiscal year come from the action, never the cumulative award field.
CREATE TEMP TABLE matched_actions AS
SELECT a.*
FROM actions a SEMI JOIN candidates c ON a.fain = c.project
WHERE a.fy = getvariable('fy') AND a.agency = '075';

CREATE TEMP TABLE matched AS
WITH obligations AS (
    SELECT fain, award_id, subagency, count(*) AS actions,
           count(*) FILTER (obligation < 0) AS reversals, sum(obligation) AS net
    FROM matched_actions
    GROUP BY fain, award_id, subagency
)
SELECT c.*, a.* EXCLUDE (fain)
FROM candidates c LEFT JOIN obligations a ON c.project = a.fain;

CREATE TEMP TABLE cohort AS
SELECT * FROM matched WHERE subagency = '7529';

-- The same association may occur in more than one annual delivery.
CREATE TEMP TABLE pairs AS
SELECT DISTINCT project, pmid FROM links SEMI JOIN cohort USING (project);

-- Count every project in the link files for these papers, including projects
-- outside the cohort. Use that count only for an attribution sensitivity check.
CREATE TEMP TABLE credit AS
SELECT pmid, count(DISTINCT project) AS projects
FROM links SEMI JOIN pairs USING (pmid)
GROUP BY pmid;
