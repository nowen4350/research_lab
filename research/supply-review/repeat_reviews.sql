-- Count repeat decisions separately from repeat rows on the same agreement.
WITH previous AS (
 SELECT psc,industry,arrangement FROM prior.referrals
 JOIN prior.traced USING(psc,industry) WHERE check_base GROUP BY ALL
), current_ones AS (
 SELECT psc,industry,arrangement FROM referrals
 JOIN traced USING(psc,industry) WHERE check_base GROUP BY ALL
), review_match AS (
 SELECT r.psc,r.industry,r.check_base AND p.check_base AS both_bases
 FROM referrals r JOIN prior.referrals p USING(psc,industry)
), continuity AS (
 SELECT c.psc,c.industry,bool_or(p.arrangement IS NOT NULL) AS repeated,
        bool_or(p.arrangement IS NULL) AS added
 FROM current_ones c JOIN review_match m USING(psc,industry)
 LEFT JOIN previous p USING(psc,industry,arrangement)
 WHERE m.both_bases GROUP BY 1,2
)
SELECT (SELECT count(*) FROM review_match) AS repeated_reviews,
       count(*) AS repeated_base_reviews,countif(repeated) AS same_base,
       countif(added) AS additional_base,
       (SELECT count(*) FROM recurrence WHERE different) AS supplier_links,
       (SELECT count(DISTINCT supplier) FROM recurrence WHERE different) AS suppliers,
       (SELECT count(*) FROM recurrence SEMI JOIN same_word USING(psc,industry,supplier)
         WHERE different) AS shared_material_word,
       (SELECT count(*) FROM recurrence SEMI JOIN same_description USING(psc,industry,supplier)
         WHERE different) AS shared_description
FROM continuity;
