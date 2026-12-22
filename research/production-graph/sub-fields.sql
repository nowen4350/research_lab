prime_award_unique_key AS award, prime_awardee_uei AS buyer,
prime_awardee_parent_uei AS buyer_parent,
prime_award_funding_agency_code AS fund,
prime_award_funding_agency_name AS fund_name,
subawardee_uei AS seller, subawardee_duns AS duns,
subawardee_country_code AS country, subawardee_state_code AS state,
subaward_primary_place_of_performance_country_code AS performance,
subawardee_parent_name AS seller_parent,
regexp_matches(subaward_description, 'hardware|computer|monitor|network', 'i') AS it_terms,
subawardee_name AS label, subaward_action_date_fiscal_year::INT AS fy,
subaward_action_date::DATE AS reported,
subaward_amount::DECIMAL(24,2) AS amount,
subaward_sam_report_id AS report, subaward_number AS subnumber,
CASE
  WHEN upper(trim(subaward_description))='WAFERS, SUBSTRATES, CRYSTALS' THEN 'wafers'
  WHEN upper(trim(subaward_description))='LITHIUM FOIL' THEN 'foil'
  WHEN subaward_description ILIKE '%RETROREFLECTOR%' THEN 'optics'
  WHEN subaward_description ILIKE '%ENGINEERING SERVICES%' THEN 'engineering'
  WHEN subaward_description ILIKE '%KUKA KR %' THEN 'robot'
  WHEN regexp_matches(subaward_description,
       '(semiconductor|microcircuit|printed circuit|computer chip|integrated circuit|PCB |discrete transistor)',
       'i') THEN 'chip terms'
END AS scope,
subawardee_address_line_1 AS street, subawardee_zip_code AS zip
