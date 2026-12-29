-- The GLEIF screen misses many parents. Repeat without requiring a registry
-- identifier. Exclude the seller's own label and keep US / Canada separate.
CREATE TABLE marked_parents AS
WITH possible AS (SELECT DISTINCT k AS pk FROM roles WHERE co='CN'),
 matching AS (
 SELECT 'prime' AS src,action_id AS id,award,seller,country,day,amount,firm(label) AS k,
        firm(parent) AS pk,firm(raw_parent) AS raw_pk
 FROM prime SEMI JOIN possible ON firm(parent)=possible.pk
 UNION ALL
 SELECT 'sub',report,award,seller,country,day,amount,firm(label),firm(parent),NULL
 FROM sub SEMI JOIN possible ON firm(parent)=possible.pk
 )
SELECT m.*,EXISTS (
   SELECT 1 FROM roles r JOIN cases USING(sn)
   WHERE r.co='CN' AND r.k=m.pk AND (r.registrant OR r.later)
   AND in_period(m.day,registered,canceled)
 ) AS dated
FROM matching m WHERE valid_id(seller) AND k<>pk;

-- At most one row per action and vintage. Keep the original field, normalized
-- field and underlying identifier independent of one another.
CREATE TEMP TABLE snapshot AS
WITH roster AS (
 SELECT DISTINCT seller FROM prime
 WHERE firm(label) IN ('DILLAIRCONTROLSPRODUCTSLLC','DEMATICCORP','PRESTOLITEELECTRICINC')
)
SELECT firm(p.label) AS k,p.amount,p.seller,p.parent_id,p.day,
       o.action_id IS NOT NULL AS found,
       p.amount=o.amount AND p.origin IS NOT DISTINCT FROM o.origin AS same_value,
       p.parent_id IS NOT DISTINCT FROM o.parent_id AS same_id,
       p.parent IS NOT DISTINCT FROM o.parent AS same_name,
       p.raw_parent IS NOT DISTINCT FROM o.raw_parent AS same_raw
FROM prime p SEMI JOIN roster USING(seller)
LEFT JOIN old o USING(action_id,seller,award)
WHERE p.fy=2025;

-- The fiscal-year comparison adds no dollars. The parent wording below was
-- selected after reviewing the candidates. Keep all dates, including conflicts.
CREATE TABLE industrial_reports AS
SELECT s.*,CASE
    WHEN firm(s.label)='PRESTOLITEELECTRICINC'
     AND firm(s.parent)='ZHONGSHANBROADOCEANMOTORCOLTD' THEN 'starters'
    WHEN firm(s.label)='PLANARSYSTEMSINC' AND s.day>=DATE '2024-01-01' THEN 'displays'
    WHEN firm(s.label)='NORSATINTERNATIONALINC' AND s.piid='N0003914C0041' THEN 'dual_band'
    WHEN firm(s.label)='AVMAXAIRCRAFTLEASINGINC' THEN 'aircraft'
    WHEN firm(s.label)='AVMAXAVIATIONSERVICESINC' AND s.piid='FA862024FB024' THEN 'aviation_services'
    WHEN firm(s.label)='FLIPCHIPINTERNATIONALLLC'
     AND firm(s.parent)='TIANSHUIHUATIANTECHNOLOGYCOLTD' THEN 'pre_acquisition'
    END AS series
FROM sub s
WHERE series IS NOT NULL;
