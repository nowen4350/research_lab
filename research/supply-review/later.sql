-- A new solicitation in these two files, not a claim of first appearance anywhere.
CREATE OR REPLACE TEMP TABLE recent AS
WITH old_keys AS (
 SELECT DISTINCT b.office,b.solicitation FROM base b SEMI JOIN previous_actions p USING(award)
), old_solicitations AS (
 SELECT DISTINCT office,solicitation FROM previous_actions WHERE solicitation IS NOT NULL
)
SELECT s.*,k.office IS NOT NULL AS seen_key, a.office IS NOT NULL AS seen_request
FROM standalone s
LEFT JOIN old_keys k USING(office,solicitation)
LEFT JOIN old_solicitations a USING(office,solicitation)
WHERE month(first_day) BETWEEN 4 AND 9;
CREATE OR REPLACE TEMP VIEW outcomes AS
SELECT psc,industry,count(offers) AS n,countif(offers=1) AS singles,
       countif(offers IS NULL) AS missing
FROM recent WHERE NOT seen_key AND NOT seen_request
GROUP BY psc,industry;
