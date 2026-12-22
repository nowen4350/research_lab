-- Run from the directory containing the two USLCI process records.
WITH exchanges AS (
    SELECT "@id" AS process_id, unnest(exchanges) AS e
    FROM read_json_auto(['pipe.json','upstream.json'], union_by_name=true)
), factors AS (
    SELECT b.process_id, a.e.amount / b.e.amount AS scale
    FROM exchanges a JOIN exchanges b
      ON a.e.flow."@id" = b.e.flow."@id" AND a.e.unit."@id" = b.e.unit."@id"
    WHERE a.process_id = 'c3aa19a5-68de-30df-8e6a-150e62f4e25f' AND a.e.isInput
      AND b.process_id = '1b3e0fa2-3e38-3474-a5d6-6dd3e3452395'
      AND b.e.isQuantitativeReference AND NOT b.e.isInput AND b.e.amount > 0
)
SELECT e.flow.name AS input, e.amount * scale AS per_foot, e.unit.name AS unit
FROM exchanges JOIN factors USING (process_id)
WHERE e.isInput ORDER BY input
