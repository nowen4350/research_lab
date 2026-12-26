-- Some orders have no offer count because the competition was on the parent.
-- Only compare the opportunity that established the agreement, once per base key.
CREATE OR REPLACE TEMP TABLE agreements AS
WITH candidates AS (
 SELECT split_part(award,'_',4)||':'||split_part(award,'_',3) AS arrangement,
        action_id,award,solicitation,office,signed_day,uei,psc,industry,positive_count(offers) AS n
 FROM agreement_bases
 WHERE starts_with(award,'CONT_IDV_') AND modification='0'
)
SELECT arrangement,count(*) AS records,agreed(award) AS instrument,agreed(action_id) AS source_action,
       agreed(office) AS office, agreed(solicitation) AS solicitation,
       agreed(uei) AS recipient, agreed(psc) AS psc, agreed(industry) AS industry,
       agreed(signed_day) AS signed_day,agreed(n) AS bids
FROM candidates SEMI JOIN awards USING(arrangement)
GROUP BY arrangement;

CREATE OR REPLACE TEMP TABLE traced AS
SELECT a.award,a.psc,a.industry,a.arrangement,
       CASE WHEN v.records IS NULL THEN 'no base in window'
            WHEN v.records<>1 THEN 'multiple bases'
            WHEN v.recipient IS DISTINCT FROM a.uei THEN 'recipient discrepancy'
            WHEN v.signed_day IS NULL OR v.signed_day>a.first_day THEN 'timing discrepancy'
            WHEN v.psc IS DISTINCT FROM a.psc OR v.industry IS DISTINCT FROM a.industry
                 THEN 'classification differs'
            WHEN v.bids IS NULL THEN 'no count'
            WHEN v.bids=1 THEN 'one'
            ELSE 'multiple' END AS result
FROM awards a LEFT JOIN agreements v USING(arrangement) WHERE a.arrangement IS NOT NULL;

CREATE OR REPLACE TEMP TABLE vehicle_review AS
WITH by_key AS (
 SELECT psc,industry,arrangement,count(*) AS attached_orders,
        bool_and(result='one') AS one, bool_and(result='multiple') AS multi
 FROM traced GROUP BY psc,industry,arrangement
)
SELECT p.psc,p.industry,count(b.arrangement) AS referenced,
       countif(b.one) AS one_base, countif(b.multi) AS multi_base,
       coalesce(sum(b.attached_orders) FILTER(WHERE b.one OR b.multi),0)::BIGINT AS explained
FROM pair_review p LEFT JOIN by_key b USING(psc,industry) GROUP BY p.psc,p.industry;
