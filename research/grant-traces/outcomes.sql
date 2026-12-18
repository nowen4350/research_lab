-- Fold applications and transactions independently before counting publications.
CREATE TEMP TABLE amounts AS
WITH annual AS (
    SELECT project, count(*) AS applications, sum(total_cost) AS annual_cost,
           count(*) FILTER (application_type = '3') AS supplements
    FROM projects
    WHERE fy = getvariable('fy') AND activity = 'R01' AND subproject IS NULL
    GROUP BY project
)
SELECT * FROM cohort JOIN annual USING (project);

CREATE TEMP TABLE observed AS
SELECT p.project, p.pmid, y.pub_year - getvariable('fy') AS lag_years, c.projects
FROM pairs p
JOIN credit c USING (pmid)
LEFT JOIN paper_years y USING (pmid);

CREATE TEMP TABLE first_seen AS
SELECT project, min(lag_years) FILTER (lag_years > 0) AS first_lag,
       count(*) FILTER (lag_years IS NULL AND pmid IS NOT NULL) AS undated,
       count(*) FILTER (lag_years = 0) AS same_year,
       count(*) FILTER (lag_years < 0) AS earlier
FROM cohort LEFT JOIN observed USING (project)
GROUP BY project;

-- Calendar windows start the year after the award fiscal year.
CREATE TEMP TABLE windows AS
SELECT h FROM (VALUES (2), (5), (9)) AS horizons(h)
WHERE getvariable('fy') + h <= getvariable('through_year');

CREATE TEMP TABLE totals AS
WITH by_project AS (
    SELECT h, count(*) AS projects,
           count(*) FILTER (first_lag <= h) AS linked,
           count(*) FILTER (first_lag IS NULL OR first_lag > h) AS no_link,
           count(*) FILTER ((first_lag IS NULL OR first_lag > h) AND undated > 0) AS unresolved,
           count(*) FILTER ((first_lag IS NULL OR first_lag > h) AND same_year > 0) AS same_year_only,
           count(*) FILTER (first_lag BETWEEN 3 AND h) AS first_after_two,
           sum(net) AS net_all,
           sum(net) FILTER (first_lag <= h) AS net_linked
    FROM first_seen JOIN cohort USING (project) CROSS JOIN windows
    GROUP BY h
), by_paper AS (
    SELECT h, count(pmid) AS pairs, count(DISTINCT pmid) AS papers,
           count(DISTINCT pmid) FILTER (projects > 1) AS shared,
           coalesce(round(sum(1.0 / projects ORDER BY pmid, project), 2), 0) AS fractional_credit,
           coalesce(sum(net), 0) AS repeated_net_if_joined
    FROM windows LEFT JOIN (SELECT o.*, c.net FROM observed o JOIN cohort c USING (project)) t
      ON lag_years BETWEEN 1 AND h
    GROUP BY h
)
SELECT * FROM by_project LEFT JOIN by_paper USING (h);
