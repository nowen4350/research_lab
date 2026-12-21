SELECT count(*) AS owner_rows, count(DISTINCT serial_no) AS cases,
       countif(own_type_cd='10') AS original_rows,
       countif(own_type_cd='10' AND own_entity_cd='01') AS individuals,
       countif(own_type_cd='10' AND own_entity_cd='99') AS other_type,
       countif(own_type_cd='10' AND own_entity_cd IN ('03','09','10','11','16')
               AND own_nalty_country_cd='CN') AS selected_company_rows
FROM base.owner WHERE own_addr_country_cd='CN'
