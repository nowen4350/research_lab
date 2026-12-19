-- Keep the two adjacent fiscal years separate from the cohort's signed obligations.
CREATE TABLE output.adjacent AS
SELECT fy, fain, agency, subagency, award_id, obligation, recipient_uei
FROM adjacent SEMI JOIN awards.projects ON fain = project
WHERE agency = '075' AND subagency = '7529' AND abs(fy - getvariable('fy')) = 1
ORDER BY fain, fy, award_id;
