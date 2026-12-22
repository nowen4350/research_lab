-- UEI and CAGE are opaque keys. Never repair punctuation or infer a missing ID.
CREATE MACRO clean(x) AS nullif(upper(trim(x)), '');
CREATE MACRO uei(x) AS IF(regexp_full_match(clean(x), '[A-Z0-9]{12}'),clean(x),NULL);
CREATE MACRO lei_id(x) AS IF(regexp_full_match(clean(x), '[A-Z0-9]{20}'),clean(x),NULL);
CREATE MACRO name_key(x) AS
    nullif(trim(regexp_replace(nfc_normalize(clean(x)), '[^\p{L}\p{N}]+', ' ', 'g')), '');

CREATE TEMP VIEW subs AS
SELECT uei(prime_awardee_uei) AS buyer, uei(subawardee_uei) AS supplier,
       clean(prime_award_unique_key) AS award, clean(subawardee_country_code) AS country,
       uei(subawardee_parent_uei) AS parent, subawardee_name AS label
FROM raw;
CREATE TEMP VIEW prime AS
SELECT uei(recipient_uei) AS buyer, uei(recipient_parent_uei) AS parent,
       clean(cage_code) AS cage, recipient_name AS label
FROM procurement.contracts;

-- Compact repeated actions before joining. Keep the two kinds of parent claims distinct.
CREATE TEMP TABLE pairs AS
SELECT buyer,supplier,count(*) AS reports,count(DISTINCT award) AS awards
FROM subs WHERE buyer IS NOT NULL AND supplier IS NOT NULL GROUP BY ALL;
CREATE TEMP TABLE country_flags AS
SELECT supplier, bool_or(country IN ('CN','CHN')) AS any_cn,
       bool_and(coalesce(country IN ('CN','CHN'),false)) AS all_cn
FROM subs WHERE supplier IS NOT NULL GROUP BY supplier;
CREATE TEMP TABLE names AS
SELECT DISTINCT buyer AS id,label FROM prime WHERE buyer IS NOT NULL
UNION SELECT supplier,label FROM subs WHERE supplier IS NOT NULL
UNION SELECT uei(prime_awardee_uei),prime_awardee_name FROM raw
WHERE uei(prime_awardee_uei) IS NOT NULL;

CREATE TEMP VIEW sec_ids AS
SELECT DISTINCT clean(cik) AS cik, lei_id(lei) AS id FROM sec.filers
WHERE clean(cik) IS NOT NULL AND lei_id(lei) IS NOT NULL;
CREATE TEMP VIEW edges AS
SELECT 'uei:'||buyer AS src, 'subaward' AS kind, 'uei:'||supplier AS dst FROM pairs
UNION ALL SELECT DISTINCT 'uei:'||buyer,'prime_parent','uei:'||parent
 FROM prime WHERE buyer<>parent
UNION ALL SELECT DISTINCT 'uei:'||supplier,'sub_parent','uei:'||parent
 FROM subs WHERE supplier<>parent
UNION ALL SELECT DISTINCT 'uei:'||buyer,'reported_cage','cage:'||cage
 FROM prime WHERE buyer IS NOT NULL AND regexp_full_match(cage,'[A-Z0-9]{5}')
UNION ALL SELECT 'cik:'||s.cik,'reports_lei','lei:'||s.id
 FROM sec_ids s SEMI JOIN registry.lei2 r ON s.id=r.lei
UNION ALL SELECT DISTINCT 'lei:'||start_id,relationship_type,'lei:'||end_id
 FROM registry.rr WHERE relationship_status='ACTIVE' AND registration_status='PUBLISHED'
 AND start_type='LEI' AND end_type='LEI' AND start_id<>end_id
 AND relationship_type IN ('IS_DIRECTLY_CONSOLIDATED_BY','IS_ULTIMATELY_CONSOLIDATED_BY');

-- Legal names only. Match without seeing the LEI supplied by the filer.
CREATE TEMP TABLE probes AS
SELECT DISTINCT 'sec' AS source, clean(cik) AS id, clean(name) AS label
FROM sec.filers WHERE lei_id(lei) IS NOT NULL AND clean(cik) IS NOT NULL
UNION SELECT 'uei', id,clean(label) FROM names;
CREATE TEMP TABLE candidates AS
WITH keys AS (
 SELECT source,id,m.method,m.k FROM probes,
 LATERAL (VALUES ('exact',label),('normalized',name_key(label))) m(method,k)
 WHERE length(m.k)>=6
), targets AS (
 SELECT lei,clean(legal_name) AS label FROM registry.lei2
)
SELECT DISTINCT source,id,method,lei FROM keys
JOIN targets ON k=label WHERE method='exact'
UNION
SELECT DISTINCT source,id,method,lei FROM keys
JOIN targets ON k=name_key(label) WHERE method='normalized';

-- Remove UEIs from both roles, counting each incident pair once.
CREATE TEMP MACRO impact(ids) AS TABLE
WITH removed AS (SELECT DISTINCT unnest(ids) AS id), changes AS (
 SELECT buyer,count(*) AS n,countif(a.id IS NOT NULL OR b.id IS NOT NULL) AS lost,
        bool_or(b.id IS NOT NULL) AS removed_buyer,
        countif(buyer<>supplier) AS external_n,
        countif(buyer<>supplier AND a.id IS NULL) AS external_left
 FROM pairs LEFT JOIN removed a ON supplier=a.id LEFT JOIN removed b ON buyer=b.id
 GROUP BY buyer
)
SELECT sum(n) AS before_edges,sum(lost) AS lost_edges,sum(n-lost) AS remaining,
       countif(removed_buyer) AS removed_primes,
       countif(NOT removed_buyer AND lost>0) AS affected_primes,
       countif(NOT removed_buyer AND external_n>0 AND external_left=0) AS isolated_primes
FROM changes;

CREATE TEMP VIEW sole_links AS
SELECT buyer,min(supplier) AS supplier FROM pairs
WHERE buyer<>supplier GROUP BY buyer HAVING count(*)=1;
