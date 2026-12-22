-- Count candidate processes once per demanded exchange. Compare exact units with within-group conversions.
WITH products AS (
    SELECT e.*, u.group_id FROM base.exchanges e
    JOIN base.units u USING (unit_id)
    JOIN base.flows f USING (flow_id)
    JOIN base.processes p USING (process_id)
    WHERE f.kind='PRODUCT_FLOW' AND p.kind='UNIT_PROCESS'
      AND e.amount>0 AND NOT e.avoided
), candidates AS (
    SELECT mode, i.process_id, i.ordinal, i.provider_id,
           count(DISTINCT o.process_id) AS n,
           bool_or(o.process_id=i.provider_id) AS default_matched
    FROM products i CROSS JOIN (VALUES ('exact'), ('compatible')) modes(mode)
    LEFT JOIN products o
      ON i.flow_id=o.flow_id AND i.property_id=o.property_id AND i.group_id=o.group_id
     AND (mode='compatible' OR i.unit_id=o.unit_id)
     AND o.is_reference AND NOT o.is_input AND i.process_id<>o.process_id
    WHERE i.is_input AND NOT i.is_reference
    GROUP BY mode, i.process_id, i.ordinal, i.provider_id
)
SELECT mode, count(*) AS inputs, countif(n=0) AS missing, countif(n=1) AS one_candidate,
       countif(n>1) AS several, count(provider_id) AS with_default,
       countif(default_matched) AS compatible_default
FROM candidates GROUP BY mode ORDER BY mode
