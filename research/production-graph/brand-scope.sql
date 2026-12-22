CREATE TEMP TABLE positive AS
SELECT nullif(trim(award),'') AS award, nullif(trim(action_id),'') AS action_id, buyer, psc,
    trim(concat_ws(' ', recipient_name,recipient_name_raw)) <> '' AS named,
    upper(concat_ws(' ',recipient_name,recipient_name_raw,
                    recipient_parent_name,recipient_parent_name_raw)) AS labels,
    trim(upper(regexp_replace(coalesce(transaction_description,''),'\s+',' ','g'))) AS description
FROM annual
WHERE action_day >= ? AND action_day < ? AND amount > 0
    AND left(psc,2) IN ('70','7A','7B','7C','7D','7E','59')
