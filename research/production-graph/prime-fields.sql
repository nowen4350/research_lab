contract_award_unique_key AS award, contract_transaction_unique_key AS transaction_key,
recipient_uei AS buyer, recipient_country_code AS country,
country_of_product_or_service_origin_code AS origin,
product_or_service_code AS psc, modification_number AS modification,
federal_action_obligation::DECIMAL(24,2) AS amount, funding_agency_code AS fund,
recipient_name AS label, recipient_parent_name AS parent_name,
recipient_parent_uei AS parent_key, recipient_parent_name_raw AS parent_raw,
domestic_or_foreign_entity AS ownership,
CASE
  WHEN domestic_or_foreign_entity IN ('A','B','C','D','O') THEN domestic_or_foreign_entity
  WHEN domestic_or_foreign_entity_code IN ('A','B','C','D','O') THEN domestic_or_foreign_entity_code
  WHEN domestic_or_foreign_entity IS NULL AND domestic_or_foreign_entity_code IS NULL THEN NULL
  ELSE error('Unrecognized domestic or foreign code')
END AS ownership_code
