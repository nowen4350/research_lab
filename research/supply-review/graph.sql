-- An item may have more than one potential customs code. Count the receipt once.
CREATE VIEW named_recipients AS
SELECT p.uei,count(DISTINCT p.item) AS forms,count(DISTINCT c.material) AS materials,
       count(DISTINCT p.award) AS awards,count(DISTINCT p.action_id) AS actions
FROM purchase_forms p JOIN crosswalk c USING(item)
WHERE regexp_full_match(p.uei,'[A-Z0-9]{12}') AND p.uei<>'000000000000'
GROUP BY p.uei;

-- Read the versioned local tables as directed claims. Edges are observations
-- and hypotheses with locators, never a transitive "supplies" relationship.
CREATE VIEW edges AS
SELECT 'award:'||award AS src,'reported recipient' AS relation,'firm:'||uei AS dst,
       'prime:'||award AS evidence FROM contracts
UNION ALL
SELECT 'firm:'||uei,'reported parent','firm:'||owner,'prime:'||award
FROM contracts WHERE owner IS NOT NULL AND owner<>uei
UNION ALL
SELECT 'award:'||award,'classified in','pair:'||psc||'-'||industry,'prime:'||award
FROM contracts
UNION ALL
SELECT 'award:'||award,'references agreement','agreement:'||arrangement,'prime:'||award
FROM contracts WHERE arrangement IS NOT NULL
UNION ALL
SELECT 'award:'||award,'mentions','material:'||material,'action:'||action_id FROM mentions
UNION ALL
SELECT 'award:'||award,'reports subcontract','sub:'||award||':'||sub_no,
       'sub:'||award||':'||sub_no FROM sub_paths WHERE status='eligible'
UNION ALL
SELECT 'sub:'||award||':'||sub_no,'reported subrecipient','firm:'||supplier,
       'sub:'||award||':'||sub_no FROM sub_paths WHERE status='eligible'
UNION ALL
SELECT 'sub:'||award||':'||sub_no,'mentions','material:'||material,
       'sub:'||award||':'||sub_no FROM sub_mentions
UNION ALL
SELECT DISTINCT 'pair:'||psc||'-'||industry,'industry code','naics:'||industry,
       'prime:classification' FROM contracts
UNION ALL
SELECT 'naics:'||industry,'historical use only','material:'||material,
       'enduses:'||sheet||':'||row_no FROM uses
UNION ALL
SELECT 'award:'||award,'named purchase form','form:'||item,'action:'||action_id
FROM purchase_forms WHERE item IS NOT NULL
UNION ALL
SELECT DISTINCT 'form:'||item,'mentions','material:'||material,'rule:'||item
FROM crosswalk
UNION ALL
SELECT 'form:'||item,scope,'hts:'||code,'rule:'||item FROM crosswalk WHERE code IS NOT NULL
UNION ALL
SELECT DISTINCT 'material:'||material,'national series only','hts:'||code,
       'forms:'||material FROM by_form
UNION ALL
SELECT 'hts:'||code,'US general imports by origin','origin:'||country,
       'census:'||period||':'||code||':'||country FROM flows
SEMI JOIN by_form USING(period,code,description,unit,material) WHERE general>0
UNION ALL
SELECT 'material:'||material,'national reliance series','series:'||series,
       'USGS:2025:'||series FROM minerals_map WHERE series IS NOT NULL
UNION ALL
SELECT DISTINCT 'waiver:'||waiver,CASE
       WHEN NOT same_pair THEN via||' only'
       WHEN same_day THEN via||', codes and signed day'
       ELSE via||' and codes' END,'award:'||award,'waiver:'||waiver
FROM waiver_links
UNION ALL
SELECT 'award:'||instrument,'agreement identifier','agreement:'||arrangement,
       'action:'||source_action FROM agreements WHERE records=1
UNION ALL
SELECT 'agreement:'||arrangement,'base recipient','firm:'||recipient,
       'action:'||source_action FROM agreements WHERE records=1
       AND regexp_full_match(recipient,'[A-Z0-9]{12}') AND recipient <> '000000000000'
UNION ALL
SELECT 'agreement:'||arrangement,'base solicitation',
       'request:'||office||':'||solicitation,'action:'||source_action FROM agreements
       WHERE records=1 AND office IS NOT NULL AND solicitation IS NOT NULL
UNION ALL
SELECT 'award:'||award,'reported prime on subcontract','firm:'||prime_uei,
       'sub:'||award||':'||sub_no FROM sub_paths WHERE status='eligible'
UNION ALL
SELECT 'sub:'||p.award||':'||p.sub_no,'prime classification',
       'pair:'||p.psc||'-'||p.industry,'sub:'||p.award||':'||p.sub_no
FROM sub_paths p WHERE status='eligible'
UNION ALL
SELECT 'request:'||office||':'||solicitation,'public solicitation','document:nb.pdf',
       'nb.pdf:1' FROM agreements
WHERE records=1 AND office='SP8000' AND solicitation='SP800026R0001'
UNION ALL
SELECT 'document:nb.pdf','specification in solicitation','form:ferroniobium','nb.pdf:71'
UNION ALL
SELECT 'agreement:9700:SP800025D0007','filed agreement','document:acdeal.html',
       'acdeal.html:A.1' FROM agreements WHERE arrangement='9700:SP800025D0007' AND records=1
UNION ALL
SELECT 'document:acdeal.html','specification in agreement','form:antimony ingot',
       'acdeal.html:4-5'
UNION ALL
SELECT 'award:'||award,'reported request','request:'||office||':'||solicitation,
       'action:'||action_id FROM offices
UNION ALL
SELECT 'request:SP8000:SP800023R0007','amended solicitation','document:emm-sow2.pdf',
       'emm-sf1.pdf:2'
UNION ALL
SELECT 'document:emm-sow2.pdf','specification in solicitation','form:electrolytic manganese',
       'emm-sow2.pdf:2-3';
