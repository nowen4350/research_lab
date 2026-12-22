SELECT own_addr_country_cd AS address_code, count(*) AS applicant_rows,
       count(DISTINCT serial_no) AS cases, count(DISTINCT upper(trim(own_name))) AS labels,
       countif(own_entity_cd='01') AS individual_rows, countif(own_entity_cd='99') AS other_rows
FROM base.owner
WHERE own_type_cd='10' AND own_addr_country_cd IS NOT NULL AND own_addr_country_cd<>'US'
GROUP BY 1 ORDER BY 2 DESC LIMIT 12
