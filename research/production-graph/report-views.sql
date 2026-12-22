-- No guessed identities. A normalized name admits a candidate for a manual check.
CREATE MACRO firm_key(x) AS nullif(trim(regexp_replace(
    nfc_normalize(upper(trim(x))), '[^\p{L}\p{N}]+',' ','g')), '');
CREATE MACRO valid_uei(x) AS IF(regexp_full_match(x,'[A-Z0-9]{12}'),x,NULL);
CREATE MACRO region(x) AS CASE
    WHEN x IN ('CHN','CN') THEN 'CN' WHEN x IN ('HK','HKG') THEN 'HK'
    WHEN x IN ('MO','MAC') THEN 'MO' WHEN x IN ('JP','JPN') THEN 'JP'
    WHEN x IN ('KR','KOR') THEN 'KR' WHEN x IN ('TW','TWN') THEN 'TW'
    WHEN x IN ('US','USA') THEN 'US' END;
CREATE TEMP VIEW subs AS SELECT * EXCLUDE (buyer,seller,buyer_parent),
  valid_uei(buyer) buyer, valid_uei(seller) seller, valid_uei(buyer_parent) buyer_parent,
  region(country) area, firm_key(label) candidate
FROM filings;

-- Supporting a relationship needs an actual ID. Repeat rows are not new vendors.
CREATE TEMP VIEW reach AS
SELECT area, seller, count(*) reports, count(DISTINCT report) report_ids,
       count(DISTINCT fy) AS years, count(DISTINCT buyer) primes,
       count(DISTINCT buyer_parent) parents, count(DISTINCT award) awards,
       count(DISTINCT (buyer,award,subnumber)) FILTER (
          buyer IS NOT NULL AND award IS NOT NULL AND subnumber IS NOT NULL
       ) numbered, min(reported) AS first_seen,max(reported) last_seen
FROM subs WHERE seller IS NOT NULL AND area IS NOT NULL
GROUP BY area,seller;

-- Use semi joins, so modifications never multiply subaward reports.
CREATE TEMP VIEW matched AS
WITH cohort AS (FROM subs WHERE fy=2025)
SELECT c.*, a.award IS NOT NULL AS same_award,
       b.award IS NOT NULL AS same_pair
FROM cohort c
LEFT JOIN (SELECT DISTINCT award FROM actions) a USING(award)
LEFT JOIN (SELECT DISTINCT award, buyer FROM actions
           WHERE valid_uei(buyer) IS NOT NULL) b USING(award,buyer);
