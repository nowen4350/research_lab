-- Retain the street and postal code only in this private connection.
CREATE TEMP VIEW cn_applicants AS
SELECT DISTINCT serial_no, upper(trim(own_name)) AS applicant,
       own_entity_cd IN ('03','09','10','11','16') AS strict_company
FROM base.owner
WHERE own_type_cd='10' AND own_nalty_country_cd='CN' AND own_addr_country_cd='CN'
  AND own_entity_cd IN ('03','09','10','11','16','99')
  AND nullif(trim(own_name),'') IS NOT NULL;

CREATE TEMP VIEW located AS
SELECT serial_no,
       regexp_replace(upper(trim(cor_addr_2)), '\s+', ' ', 'g') AS street,
       regexp_extract(trim(cor_addr_3), '([0-9]{5})(-[0-9]{4})?$', 1) AS postal
FROM raw_correspondent
WHERE upper(trim(cor_addr_4))='UNITED STATES'
  AND nullif(trim(cor_addr_5),'') IS NULL
  AND regexp_matches(trim(cor_addr_2), '^[0-9]+\s+')
  AND regexp_matches(trim(cor_addr_3), ' [0-9]{5}(-[0-9]{4})?$')
QUALIFY count(*) OVER (PARTITION BY serial_no)=1;

CREATE TEMP VIEW offices AS
WITH chips AS (
    SELECT DISTINCT serial_no FROM base.statement
    WHERE starts_with(statement_type_cd,'GS')
      AND regexp_matches(lower(statement_text),
          '\b(integrated circuits?|semiconductors?|microprocessors?|microcontrollers?)\b')
), cohort AS (
    SELECT a.*, nullif(trim(c.attorney_name),'') IS NOT NULL AS named_attorney,
           s.serial_no IS NOT NULL AS chip_terms, l.street, l.postal
    FROM cn_applicants a JOIN raw_case_file c USING(serial_no)
    LEFT JOIN located l USING(serial_no) LEFT JOIN chips s USING(serial_no)
    WHERE c.filing_dt BETWEEN DATE '2020-01-01' AND DATE '2025-12-31'
), screens AS (
    SELECT *, 'broad' AS screen FROM cohort
    UNION ALL SELECT *, 'strict' AS screen FROM cohort WHERE strict_company
)
SELECT screen, IF(named_attorney,street,NULL) AS address_line,
       IF(named_attorney,postal,NULL) AS zip5,
       count(DISTINCT serial_no) AS cases,
       count(DISTINCT serial_no) FILTER(named_attorney) AS with_attorney,
       count(DISTINCT applicant) AS applicant_names,
       count(DISTINCT serial_no) FILTER(chip_terms) AS chip_cases,
       bool_or(serial_no='98183607') AS target
FROM screens GROUP BY ALL;

WITH ranked AS (
    SELECT *, dense_rank() OVER(PARTITION BY screen ORDER BY
        IF(zip5 IS NOT NULL,applicant_names,NULL) DESC NULLS LAST) AS tier
    FROM offices
)
SELECT screen, sum(cases) AS filings, sum(with_attorney) AS attorney_named,
       sum(cases) FILTER(zip5 IS NOT NULL) AS matched,
       count(zip5) AS keys, count(zip5) FILTER(applicant_names>=10) AS shared_keys,
       sum(cases) FILTER(zip5 IS NOT NULL AND applicant_names>=10) AS shared_filings,
       sum(chip_cases) AS chip_language,
       sum(chip_cases) FILTER(zip5 IS NOT NULL) AS chip_matched,
       sum(chip_cases) FILTER(zip5 IS NOT NULL AND applicant_names>=10) AS chip_shared,
       max(tier) FILTER(target AND zip5 IS NOT NULL) AS target_tier,
       max(cases) FILTER(target AND zip5 IS NOT NULL) AS target_filings,
       max(applicant_names) FILTER(target AND zip5 IS NOT NULL) AS target_names,
       max(chip_cases) FILTER(target AND zip5 IS NOT NULL) AS target_chip_language
FROM ranked GROUP BY screen ORDER BY screen;
