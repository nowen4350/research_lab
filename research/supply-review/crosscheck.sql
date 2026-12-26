-- Keep one row per offering pair with at least ten awards. Material names never add awards.
CREATE OR REPLACE TEMP TABLE pair_review AS
WITH tier AS (
 SELECT psc,industry,count(DISTINCT supplier) AS subs,
        count(DISTINCT prime_uei) AS reporting_primes,
        count(DISTINCT award) AS with_sub
 FROM sub_paths WHERE status='eligible' GROUP BY psc,industry
), common AS (
 SELECT psc,industry,count(*) AS shared_subs,
        countif(all_parents AND reported_parents>=2) AS shared_parent_check
 FROM shared GROUP BY psc,industry
), evidence AS (
 SELECT a.psc,a.industry,count(DISTINCT a.award) AS named_awards,
        count(DISTINCT a.material) AS names
 FROM mentions a GROUP BY a.psc,a.industry
), disclosed AS (
 SELECT p.psc,p.industry,count(DISTINCT (p.award,p.sub_no)) AS names_below
 FROM sub_paths p JOIN sub_mentions m USING(award,sub_no,supplier)
 WHERE p.status='eligible' GROUP BY p.psc,p.industry
), stable AS (
 SELECT psc,industry,count(*) AS stable_shared FROM verified_overlap GROUP BY psc,industry
), same_material AS (
 SELECT psc,industry,count(DISTINCT supplier) AS sub_common_word
 FROM same_word GROUP BY psc,industry
), same_scope AS (
 SELECT psc,industry,count(DISTINCT supplier) AS sub_common_description
 FROM same_description GROUP BY psc,industry
), sub_group AS (
 SELECT psc,industry, count(*) AS recipients_with_multiple_parents
 FROM (SELECT psc,industry,uei FROM awards
       GROUP BY psc,industry,uei HAVING count(DISTINCT owner)>1)
 GROUP BY psc,industry
)
SELECT f.*,coalesce(subs,0) AS subs,coalesce(with_sub,0) AS with_sub,
       coalesce(reporting_primes,0) AS reporting_primes,
       coalesce(shared_subs,0) AS shared_subs,
       coalesce(shared_parent_check,0) AS shared_parent_check,
       coalesce(stable_shared,0) AS stable_shared,
       coalesce(sub_common_word,0) AS sub_common_word,
       coalesce(sub_common_description,0) AS sub_common_description,
       coalesce(names,0) AS names,coalesce(named_awards,0) AS named_awards,
       coalesce(names_below,0) AS names_below,
       coalesce(recipients_with_multiple_parents,0) AS changing_parent,
       known>=5 AND one_bid*2>known AS few_offers,
       recipients<=3 AS few_recipients,small*2>awards AS small_majority,
       arrangements<5 AS few_arrangements
FROM features f LEFT JOIN tier USING(psc,industry) LEFT JOIN common USING(psc,industry)
LEFT JOIN evidence USING(psc,industry) LEFT JOIN disclosed USING(psc,industry)
LEFT JOIN sub_group USING(psc,industry)
LEFT JOIN stable USING(psc,industry) LEFT JOIN same_material USING(psc,industry)
LEFT JOIN same_scope USING(psc,industry);

-- Multiple reasons can coexist. Keep separate next observations. No composite risk score.
CREATE OR REPLACE TEMP VIEW prompts AS
SELECT psc,industry,'Check competition on the next solicitation' AS next_check
FROM pair_review WHERE few_offers
UNION ALL
SELECT psc,industry,'Check prime independence and the shared subcontract scope'
FROM pair_review WHERE stable_shared>0
UNION ALL
SELECT psc,industry,'Separate repeat agreements from fresh competition'
FROM pair_review WHERE few_recipients AND few_arrangements AND known<5
UNION ALL
SELECT psc,industry,'Confirm current ownership from dated filings'
FROM pair_review WHERE (families<=3 AND recipients>3) OR changing_parent>0
UNION ALL
SELECT psc,industry,'Check the specification and source named on the order'
FROM pair_review WHERE named_awards>0 OR names_below>0;
