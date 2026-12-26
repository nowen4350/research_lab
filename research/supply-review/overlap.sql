-- An exploratory stability check with all earlier cases still in the denominator.
-- No claim that shared administrative work or a second contract means a shared physical input.
CREATE OR REPLACE TEMP TABLE recurrence AS
WITH prior AS (
 SELECT psc,industry,supplier FROM old.common_roles
 SEMI JOIN old.pair_review USING(psc,industry)
), continuing AS (
 SELECT p.psc,p.industry,p.supplier,
        count(DISTINCT p.stable_parent) AS buyers,
        count(DISTINCT p.stable_parent) FILTER (WHERE o.award IS NULL) AS other_buyers
 FROM checked_paths p LEFT JOIN (SELECT DISTINCT award FROM old.contracts) o USING(award)
 SEMI JOIN pair_review USING(psc,industry)
 GROUP BY p.psc,p.industry,p.supplier
)
 SELECT a.*,c.buyers>=2 AS same,c.other_buyers>=2 AS different,
     b.industry IS NOT NULL AS again,b.reporting_primes>=2 AS observed
 FROM prior a LEFT JOIN continuing c USING(psc,industry,supplier)
 LEFT JOIN pair_review b USING(psc,industry);
SELECT count(*) AS paths, countif(same) AS paths_repeated,
       countif(different) AS paths_on_other_keys,
       count(DISTINCT (psc,industry)) AS pairs,
       count(DISTINCT (psc,industry)) FILTER (WHERE again) AS pairs_again,
       count(DISTINCT (psc,industry)) FILTER (WHERE observed) AS two_reporting,
       count(DISTINCT (psc,industry)) FILTER (WHERE same) AS same_supplier,
       count(DISTINCT (psc,industry)) FILTER (WHERE different) AS other_award_keys
FROM recurrence;
