-- Separate, observable reasons to request qualification evidence.
-- Each pair occupies one review slot, even if more than one test fires.
CREATE VIEW referrals AS
WITH again AS (
  SELECT psc,industry,bool_or(different) AS other_keys
  FROM recurrence GROUP BY psc,industry
)
SELECT p.psc,p.industry,
       p.few_recipients AND p.few_offers AS check_bidders,
       p.few_recipients AND p.known<5 AND p.awards=v.explained AND v.multi_base=0
         AS check_base,
       coalesce(a.other_keys,false) AS check_sub,
       p.small_majority
FROM pair_review p JOIN vehicle_review v USING(psc,industry)
LEFT JOIN again a USING(psc,industry)
WHERE check_bidders OR check_base OR check_sub;
