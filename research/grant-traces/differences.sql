-- The difference is Treasury signed actions minus all same-year parent costs.
-- Aggregate the two ledgers separately. Do not join actions to applications.
CREATE TEMP TABLE parent_types AS
SELECT project, string_agg(application_type, ',' ORDER BY application_type) AS types,
       count(*) AS n, count(DISTINCT application_id) AS ids, count(total_cost) AS costs,
       count(application_type) AS known_types, bool_or(application_type = '7') AS transfer
FROM projects SEMI JOIN amounts USING (project)
WHERE fy = getvariable('fy') AND activity = 'R01' AND subproject IS NULL
GROUP BY project;

CREATE TEMP TABLE action_types AS
SELECT fain AS project, string_agg(DISTINCT coalesce(action_type, '?'), ','
           ORDER BY coalesce(action_type, '?')) AS codes,
       count(DISTINCT recipient_uei) AS recipients,
       count(*) FILTER (recipient_uei IS NULL) AS missing_recipient
FROM matched_actions SEMI JOIN amounts ON fain = project
GROUP BY fain;

CREATE TEMP TABLE compared AS
SELECT a.*, p.* EXCLUDE (project), t.* EXCLUDE (project), net - annual_cost AS delta
FROM amounts a JOIN parent_types p USING (project) JOIN action_types t USING (project);

-- These indicators only flag numerical coincidences. Adding a nearby obligation
-- would change the fiscal window and the action may fund a different year.
CREATE TEMP TABLE neighboring AS
SELECT c.project, n.fy, count(*) AS nearby, sum(n.obligation) AS adjacent_total,
       bool_or(n.obligation = -c.delta AND n.award_id = c.award_id) AS one_offset,
       bool_or(n.obligation = -c.delta AND n.award_id = c.award_id AND EXISTS (
           SELECT 1 FROM matched_actions o WHERE o.award_id = c.award_id
             AND o.recipient_uei = n.recipient_uei
       )) AS same_recipient_offset,
       bool_or(n.award_id IS DISTINCT FROM c.award_id) AS other_id
FROM compared c JOIN adjacent n ON c.project = n.fain
WHERE c.delta <> 0 AND n.agency = '075' AND n.subagency = '7529'
  AND abs(n.fy - getvariable('fy')) = 1
GROUP BY c.project, n.fy;

CREATE TEMP TABLE differences AS
WITH neighbors AS (
    SELECT c.project,
           count(*) FILTER (n.fy < getvariable('fy')) > 0 AS previous,
           count(*) FILTER (n.fy > getvariable('fy')) > 0 AS following,
           bool_or(n.one_offset) AS one_offset,
           bool_or(n.same_recipient_offset) AS same_recipient_offset,
           bool_or(n.adjacent_total = -c.delta AND NOT n.other_id) AS year_offset,
           bool_or(n.other_id) AS other_id
    FROM compared c JOIN neighboring n USING (project) GROUP BY c.project
)
SELECT c.*, coalesce(n.previous, false) AS previous, coalesce(n.following, false) AS following,
       coalesce(n.one_offset, false) AS one_offset, coalesce(n.year_offset, false) AS year_offset,
       coalesce(n.same_recipient_offset, false) AS same_recipient_offset,
       coalesce(n.other_id, false) AS other_id
FROM compared c LEFT JOIN neighbors n USING (project)
WHERE delta <> 0;
