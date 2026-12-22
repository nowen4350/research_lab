contract_award_unique_key AS award, contract_transaction_unique_key AS action_id,
action_date::DATE AS action_day, federal_action_obligation::DECIMAL(24,2) AS amount,
recipient_uei AS buyer, product_or_service_code AS psc,
recipient_name, recipient_name_raw, recipient_parent_name, recipient_parent_name_raw,
transaction_description
