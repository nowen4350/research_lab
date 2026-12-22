-- The digest input is an independently reviewed filing cover, including suite and ZIP5.
CREATE MACRO line_key(x) AS
  regexp_replace(regexp_replace(regexp_replace(regexp_replace(firm_key(x),
     '\bDRIVE\b', 'DR', 'g'), '\bSUITE\b', 'STE', 'g'),
     '\bWEST\b', 'W', 'g'), '\bROAD\b', 'RD', 'g');

CREATE TEMP TABLE owner_candidates AS
SELECT d.*,s.*,
       coalesce(sha256(candidate||'|'||line_key(street)||'|'||state||'|'||left(zip,5))
                 =fingerprint,false) AS anchor,
       CASE WHEN reported < opening THEN 'before'
            WHEN reported > closing THEN 'after'
            WHEN reported > opening AND reported < closing THEN 'between'
            ELSE 'boundary' END AS era
FROM subs s JOIN deals d ON s.candidate=firm_key(d.firm)
WHERE area='US';

-- First resolve identities without using the parent label. Require a single pair
-- at the filing profile and a one-to-one UEI/DUNS relationship among candidates.
CREATE TEMP VIEW reviewed AS
WITH pairs AS (
  SELECT DISTINCT firm,seller,duns FROM owner_candidates
  WHERE seller IS NOT NULL AND regexp_full_match(duns,'[0-9]{9}')
), selected AS (
  SELECT DISTINCT firm,seller,duns FROM owner_candidates
  WHERE anchor AND seller IS NOT NULL AND regexp_full_match(duns,'[0-9]{9}')
), accepted AS (
  SELECT * FROM selected a
  WHERE NOT EXISTS (SELECT 1 FROM selected b WHERE b.firm=a.firm AND
                   (b.seller<>a.seller OR b.duns<>a.duns))
    AND NOT EXISTS (SELECT 1 FROM pairs p WHERE p.firm=a.firm AND
        ((p.seller=a.seller AND p.duns<>a.duns) OR (p.duns=a.duns AND p.seller<>a.seller)))
)
SELECT c.*,a.seller IS NOT NULL AS admitted
FROM owner_candidates c LEFT JOIN accepted a USING(firm,seller,duns);

CREATE TEMP VIEW inside_period AS SELECT * FROM reviewed WHERE admitted AND era='between';
