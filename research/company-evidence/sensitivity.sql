-- Collapse spaces and punctuation only. Keep script and company suffixes.
WITH applicants AS (
    SELECT DISTINCT upper(trim(own_name)) AS label
    FROM base.owner
    WHERE own_type_cd='10' AND own_entity_cd IN ('03','09','10','11','16')
      AND own_addr_country_cd='CN' AND own_nalty_country_cd='CN'
      AND length(trim(own_name)) >= 6
), names AS (
    SELECT 'mark' AS kind, label, NULL AS lei FROM applicants
    UNION ALL
    SELECT 'registry', unnest([legal_name,other_name,transliteration]), lei
    FROM registry.lei2 WHERE jurisdiction='CN' AND entity_status='ACTIVE'
    UNION ALL
    SELECT DISTINCT 'prime', recipient_name, NULL FROM primes.contracts
    UNION ALL
    SELECT DISTINCT 'sub', subrecipient, NULL FROM reported.subawards
), grouped AS (
    SELECT regexp_replace(upper(label), '[[:space:][:punct:]]+', '', 'g') AS token,
           countif(kind='mark') AS labels,
           count(DISTINCT lei) AS candidates,
           bool_or(kind='prime') AS has_prime,
           bool_or(kind='sub') AS has_sub
    FROM names
    GROUP BY token
    HAVING length(token)>=6 AND countif(kind='mark')>0
)
SELECT count(*) AS keys, sum(labels) AS input_names, countif(labels>1) AS collisions,
       countif(candidates=1) AS single_lei, countif(candidates>1) AS multiple_lei,
       countif(has_prime) AS prime_keys, countif(has_sub) AS sub_keys,
       countif(candidates=1 AND (has_prime OR has_sub)) AS three_sources
FROM grouped
