-- One report key per award, subaward number AND reporting year, not one delivery.
-- A firm observed at two primes gives a reason to check independence, not dependence.
CREATE OR REPLACE TEMP TABLE sub_keys AS
SELECT award,sub_no,agreed(prime_uei) AS prime_uei,agreed(uei) AS supplier,
       agreed(CASE WHEN valid_uei(owner) THEN owner END) AS supplier_parent,
       min(signed_day) AS reported_day,count(*) AS positive_rows
FROM sub_actions WHERE obligation>0 AND nullif(sub_no,'') IS NOT NULL
  AND nullif(award,'') IS NOT NULL
GROUP BY award,sub_no;

CREATE OR REPLACE TEMP TABLE anchors AS
SELECT p.award, agreed(p.uei) AS buyer,agreed(p.psc) AS psc, agreed(p.industry) AS industry,
       agreed(CASE WHEN valid_uei(p.owner) THEN p.owner END) AS buyer_parent,
       min(p.signed_day) AS start_day
FROM observed_primes p SEMI JOIN sub_keys USING(award)
WHERE p.obligation>0
GROUP BY p.award;

CREATE OR REPLACE TEMP TABLE sub_paths AS
SELECT s.*,a.psc,a.industry,a.buyer_parent,a.start_day,
       CASE WHEN NOT coalesce(valid_uei(s.prime_uei) AND valid_uei(s.supplier),false)
                 THEN 'missing or disputed entity'
            WHEN a.award IS NULL THEN 'no positive prime action'
            WHEN a.buyer IS DISTINCT FROM s.prime_uei THEN 'prime discrepancy'
            WHEN a.start_day>s.reported_day THEN 'prime observed later'
            WHEN a.buyer=s.supplier THEN 'same entity'
            WHEN NOT coalesce(in_scope(a.psc,a.industry),false) THEN 'outside or mixed pair'
            ELSE 'eligible' END AS status
FROM sub_keys s LEFT JOIN anchors a USING(award);

CREATE OR REPLACE TEMP TABLE sub_mentions AS
WITH found AS (
 SELECT award,sub_no,prime_uei,uei AS supplier,unnest(names_in(detail)) AS token
 FROM sub_actions WHERE obligation>0
)
SELECT DISTINCT f.award,f.sub_no,f.supplier,m.material
FROM found f JOIN minerals_map m ON upper(m.material)=f.token
SEMI JOIN (SELECT * FROM sub_paths WHERE status='eligible') p
 USING(award,sub_no,prime_uei,supplier);

-- A distinct parent here needs a reported identifier on every included sub path.
CREATE OR REPLACE TEMP VIEW shared AS
SELECT psc,industry,supplier,count(DISTINCT prime_uei) AS buyers,
       count(DISTINCT buyer_parent) AS reported_parents,
       count(DISTINCT award) AS contracts,count(*) AS report_keys,
       count(buyer_parent)=count(*) AS all_parents
FROM sub_paths WHERE status='eligible'
GROUP BY psc,industry,supplier
HAVING count(DISTINCT prime_uei)>=2;
