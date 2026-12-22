-- Reproduce the two-record pipe example with the full archived inventory.
WITH scale AS (
    SELECT o.process_id, i.amount * iu.factor / (o.amount * ou.factor) AS multiplier
    FROM base.exchanges i JOIN base.exchanges o USING (flow_id, property_id)
    JOIN base.units iu ON iu.unit_id=i.unit_id
    JOIN base.units ou ON ou.unit_id=o.unit_id AND ou.group_id=iu.group_id
    WHERE i.process_id='c3aa19a5-68de-30df-8e6a-150e62f4e25f' AND i.is_input
      AND o.process_id='1b3e0fa2-3e38-3474-a5d6-6dd3e3452395'
      AND o.is_reference AND NOT o.is_input AND o.amount>0
)
SELECT f.name AS input, e.amount*s.multiplier AS per_foot, e.unit
FROM scale s JOIN base.exchanges e USING (process_id)
JOIN base.flows f USING (flow_id)
WHERE e.is_input ORDER BY input
