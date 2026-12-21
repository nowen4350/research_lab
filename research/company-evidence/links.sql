-- Compare candidate names only. Keep the source's reported geography separate.
WITH applicants AS (
    SELECT DISTINCT upper(trim(own_name)) AS label
    FROM base.owner
    WHERE own_type_cd='10' AND own_entity_cd IN ('03','09','10','11','16')
      AND own_addr_country_cd='CN' AND own_nalty_country_cd='CN'
      AND length(trim(own_name)) >= 6
), aliases AS (
    SELECT DISTINCT lei, upper(trim(alias)) AS label
    FROM (
        SELECT lei, unnest([legal_name,other_name,transliteration]) AS alias
        FROM registry.lei2
        WHERE jurisdiction='CN' AND entity_status='ACTIVE'
    )
), evidence AS (
    SELECT a.label, count(DISTINCT lei) AS candidates
    FROM applicants a LEFT JOIN aliases USING (label)
    GROUP BY a.label
), recipients AS (
    SELECT DISTINCT upper(trim(recipient_name)) AS label FROM primes.contracts
), subs AS (
    SELECT DISTINCT upper(trim(subrecipient)) AS label FROM reported.subawards
)
SELECT count(*) AS applicant_names,
       countif(candidates=1) AS single_lei,
       countif(candidates>1) AS multiple_lei,
       count(b.label) AS prime_names,
       count(s.label) AS sub_names,
       countif(candidates=1 AND (b.label IS NOT NULL OR s.label IS NOT NULL)) AS three_sources
FROM evidence e LEFT JOIN recipients b USING (label) LEFT JOIN subs s USING (label)
