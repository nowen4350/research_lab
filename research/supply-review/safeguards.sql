-- Stricter version. A changing parent may split a single recipient. Demand unique
-- labels across all that recipient's observed annual prime records, and a different
-- reported group from the subcontractor, when the latter has a parent field.
CREATE OR REPLACE TEMP TABLE stable_buyers AS
SELECT a.uei, agreed(a.owner) AS stable_parent
FROM awards a SEMI JOIN (SELECT DISTINCT prime_uei FROM sub_paths) s
ON a.uei=s.prime_uei GROUP BY a.uei;
CREATE OR REPLACE TEMP TABLE checked_paths AS
SELECT p.*,b.stable_parent FROM sub_paths p JOIN stable_buyers b ON p.prime_uei=b.uei
WHERE p.status='eligible' AND b.stable_parent IS NOT NULL
  AND p.buyer_parent=b.stable_parent
  AND coalesce(p.supplier_parent,p.supplier)<>b.stable_parent
  AND p.supplier<>b.stable_parent AND coalesce(p.supplier_parent,p.supplier)<>p.prime_uei;
CREATE OR REPLACE TEMP TABLE verified_overlap AS
SELECT psc,industry,supplier,count(DISTINCT stable_parent) AS parents
FROM checked_paths GROUP BY psc,industry,supplier
HAVING count(DISTINCT stable_parent)>=2;
CREATE OR REPLACE TEMP TABLE same_word AS
SELECT p.psc,p.industry,p.supplier,m.material,count(DISTINCT stable_parent) AS parents
FROM checked_paths p JOIN sub_mentions m USING(award,sub_no,supplier)
GROUP BY p.psc,p.industry,p.supplier,m.material HAVING count(DISTINCT stable_parent)>=2;
CREATE OR REPLACE TEMP TABLE same_description AS
WITH terms AS (
 SELECT DISTINCT p.psc,p.industry,p.supplier,p.stable_parent,
          trim(regexp_replace(upper(s.detail),'[^A-Z0-9]+',' ','g')) AS clean
 FROM checked_paths p JOIN sub_actions s
   ON s.award=p.award AND s.uei=p.supplier AND s.sub_no=p.sub_no AND s.prime_uei=p.prime_uei
 WHERE s.obligation>0 AND s.detail IS NOT NULL
)
SELECT psc,industry,supplier,clean,count(DISTINCT stable_parent) AS parents
FROM terms WHERE length(clean)>=24 AND len(string_split(clean,' '))>=4
GROUP BY psc,industry,supplier,clean HAVING count(DISTINCT stable_parent)>=2;
