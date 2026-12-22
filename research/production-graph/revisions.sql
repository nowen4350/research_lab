-- A changed field identifies a change in the record. It does not date a real event.
WITH paired AS (
    SELECT a.*, b.origin AS prev_origin, b.amount AS prev_amount, b.parent_key AS prev_id,
       b.parent_name AS prev_parent, b.parent_raw AS prev_raw, b.ownership AS prev_ownership,
       b.ownership_code AS prev_code
    FROM actions a INNER JOIN older b USING (transaction_key,award,buyer)
)
SELECT count(*) AS pairs, count(DISTINCT transaction_key) AS unique_transactions,
    count(DISTINCT buyer) AS buyers,
    countif(origin IS DISTINCT FROM prev_origin) AS changed_origin,
    countif(amount IS DISTINCT FROM prev_amount) AS changed_amount,
    countif(parent_raw IS DISTINCT FROM prev_raw) AS changed_raw,
    countif(parent_name IS DISTINCT FROM prev_parent) AS changed_parent,
    countif(parent_key IS DISTINCT FROM prev_id) AS changed_parent_id,
    countif(parent_name IS DISTINCT FROM prev_parent AND parent_key IS NOT DISTINCT FROM prev_id)
        AS name_only,
    count(DISTINCT buyer) FILTER (parent_name IS DISTINCT FROM prev_parent)
        AS buyers_with_parent_change,
    countif(firm_key(parent_name) IS DISTINCT FROM firm_key(prev_parent)) AS changed_normalized,
    countif(parent_name IS NOT NULL AND prev_parent IS NULL) AS filled_parent_name,
    countif(parent_name IS NULL AND prev_parent IS NOT NULL) AS removed_parent_name,
    countif(ownership_code IS DISTINCT FROM prev_code) AS changed_ownership_code,
    countif(ownership IS DISTINCT FROM prev_ownership) AS changed_ownership,
    countif(label='DILL AIR CONTROLS PRODUCTS LLC' AND prev_parent=label) AS valves_previous_self,
    countif(label='DILL AIR CONTROLS PRODUCTS LLC' AND parent_key IS DISTINCT FROM prev_id)
        AS valves_changed_parent_id
FROM paired;
