-- One fiscal file at a time. No fuzzy name joins. Keep solicited and signed cases separate.
CREATE OR REPLACE TEMP TABLE buyer_keys AS
SELECT award,uei,signed_day,modification,psc,industry,
   upper(replace(replace(split_part(award,'_',3),'-',''),' ','')) AS piid,
   upper(replace(replace(solicitation,'-',''),' ','')) AS solicitation
FROM current_actions WHERE split_part(award,'_',1)='CONT'
  AND split_part(award,'_',2) IN ('IDV','AWD');

CREATE OR REPLACE TEMP TABLE waiver_links AS
WITH candidates AS (
 SELECT w.waiver,b.award,b.uei,b.signed_day,b.modification,b.psc,b.industry,'instrument' AS via
 FROM buyer_keys b JOIN (SELECT DISTINCT waiver,piid FROM waivers) w USING(piid)
 UNION ALL
 SELECT w.waiver,b.award,b.uei,b.signed_day,b.modification,b.psc,b.industry,'solicitation' AS via
 FROM buyer_keys b JOIN (SELECT DISTINCT waiver,solicitation FROM waivers) w USING(solicitation)
)
SELECT DISTINCT c.waiver,c.via,c.award,c.uei,c.signed_day,
       coalesce(c.psc=w.psc AND c.industry=w.industry AND
          regexp_full_match(w.psc,'[A-Z0-9]{4}') AND regexp_full_match(w.industry,'[0-9]{6}'),
          false) AS same_pair,
       coalesce(w.signed=c.signed_day AND c.modification='0',false) AS same_day
FROM candidates c JOIN waivers w USING(waiver);
DROP TABLE buyer_keys;
