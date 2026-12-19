-- Preserve every parent application for the year's new R01s, including supplements.
CREATE TABLE output.projects AS
WITH candidates AS (
    SELECT project FROM projects
    WHERE fy = getvariable('fy') AND activity = 'R01'
      AND application_type = '1' AND subproject IS NULL
)
SELECT project, fy, application_id, activity, application_type, subproject, total_cost
FROM projects SEMI JOIN candidates USING (project)
WHERE fy = getvariable('fy') AND activity = 'R01' AND subproject IS NULL
ORDER BY project, application_id;

-- A different HHS subagency or an unmatched project is part of the coverage check.
CREATE TABLE output.actions AS
SELECT transaction_id, award_id, fain, agency, subagency, fy, obligation,
       action_type, recipient_uei, assistance_type
FROM actions SEMI JOIN output.projects ON fain = project
WHERE agency = '075' AND actions.fy = getvariable('fy')
ORDER BY fain, transaction_id;
