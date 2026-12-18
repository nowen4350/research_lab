-- Keep repeated link deliveries and multiple source locators out of the money join.
CREATE TEMP TABLE targets AS
WITH indexed AS (
    SELECT DISTINCT project AS fain FROM links WHERE pmid = getvariable('pmid')
)
SELECT fain, r.expected, i.fain IS NOT NULL AS in_link_files, r.evidence
FROM indexed i FULL JOIN reviewed r USING (fain);

-- A curated record must match its complete award ID. Otherwise look only within
-- NIH. Leave an unmatched core visible and flag ambiguous candidates for review.
CREATE TEMP TABLE hits AS
SELECT a.* FROM actions a SEMI JOIN targets t ON t.fain = a.fain AND (
    (t.expected IS NOT NULL AND t.expected = a.award_id) OR
    (t.expected IS NULL AND a.agency = '075' AND a.subagency = '7529')
);

CREATE TEMP TABLE trace AS
WITH per_award AS (
    SELECT fain, award_id, min(fy) AS first_fy, max(fy) AS last_fy,
           count(*) AS actions, count(*) FILTER (obligation < 0) AS decreases,
           sum(obligation) AS net
    FROM hits GROUP BY fain, award_id
)
SELECT t.*, a.* EXCLUDE (fain), count(a.award_id) OVER (PARTITION BY t.fain) AS matches
FROM targets t LEFT JOIN per_award a USING (fain);
