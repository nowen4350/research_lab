-- Cross-role lookup in one reporting system. Preserve suites and leading zeroes.
CREATE MACRO zip5(x) AS nullif(regexp_extract(trim(x),'^([0-9]{5})(-?[0-9]{4})?$',1),'00000');
CREATE TEMP TABLE profiles AS
WITH records AS (
 SELECT 'prime' AS role, uei(prime_awardee_uei) AS id,name_key(prime_awardee_name) AS k,
        name_key(prime_awardee_address_line_1) AS street,zip5(prime_awardee_zip_code) AS z
 FROM raw WHERE clean(prime_awardee_country_code) IN ('US','USA')
 UNION
 SELECT 'sub',uei(subawardee_uei),name_key(subawardee_name),
        name_key(subawardee_address_line_1),zip5(subawardee_zip_code)
 FROM raw WHERE clean(subawardee_country_code) IN ('US','USA')
)
SELECT DISTINCT role,id,k,street,nullif(z,'') AS z FROM records WHERE id IS NOT NULL;

CREATE TEMP TABLE directory AS
SELECT *,count(DISTINCT id) OVER (PARTITION BY street,z) AS occupants
FROM profiles WHERE role='prime';
CREATE TEMP TABLE queries AS
SELECT row_number() OVER (ORDER BY id,k,street,z) AS q,* FROM profiles WHERE role='sub';
CREATE TEMP TABLE ranks AS
WITH options AS (
 SELECT q.q,d.id AS candidate,
        max(CASE WHEN q.z=d.z AND q.street=d.street AND d.occupants=1 THEN 3
                 WHEN q.z=d.z THEN 1 ELSE 0 END) AS bonus
 FROM queries q JOIN directory d USING(k) WHERE length(k)>=6 GROUP BY q.q,d.id
), ranked AS (
 SELECT *,count(*) OVER (PARTITION BY q) AS hits,
        row_number() OVER (PARTITION BY q ORDER BY bonus DESC,candidate) AS pos,
        lead(bonus) OVER (PARTITION BY q ORDER BY bonus DESC,candidate) AS runner
 FROM options
)
SELECT q,IF(hits=1,candidate,NULL) AS by_name,
       IF(bonus=3 AND coalesce(runner,0)<3,candidate,NULL) AS strict_address,
       IF(bonus>=1 AND bonus-coalesce(runner,-1)>=1,candidate,NULL) AS by_address,
       IF(hits=1 OR bonus>coalesce(runner,0),candidate,NULL) AS tiebreak,
       hits
FROM ranked WHERE pos=1;

-- Only evaluation sees the query UEI.
CREATE TEMP VIEW accuracy AS
WITH truth AS (
 SELECT q.q,CASE WHEN count(d.id)=0 THEN 'absent'
            WHEN bool_or(q.street=d.street AND q.z=d.z) THEN 'same_address'
            ELSE 'different_or_missing' END AS stratum
 FROM queries q LEFT JOIN directory d USING(id) GROUP BY q.q
)
SELECT stratum,method,count(*) AS profiles,count(*) FILTER (WHERE hits>1) AS ambiguous,
       count(*) FILTER (WHERE pred=id) AS correct,count(*) FILTER (WHERE pred<>id) AS wrong,countif(pred IS NULL) AS abstain
FROM queries JOIN truth USING(q) LEFT JOIN ranks USING(q),
LATERAL (VALUES ('name',by_name),('address_required',by_address),('tiebreak',tiebreak),
                ('strict',strict_address)) m(method,pred)
GROUP BY ALL ORDER BY stratum,method;
