-- One candidate for each process input and compatible reference producer.
WITH products AS (
    SELECT e.*, u.group_id FROM base.exchanges e
    JOIN base.units u USING (unit_id)
    JOIN base.flows f USING (flow_id)
    JOIN base.processes p USING (process_id)
    WHERE f.kind='PRODUCT_FLOW' AND p.kind='UNIT_PROCESS'
      AND e.amount>0 AND NOT e.avoided
), links AS (
    SELECT DISTINCT i.process_id AS consumer,i.ordinal,i.flow_id,i.provider_id,
           o.process_id AS producer
    FROM products i JOIN products o
      ON i.flow_id=o.flow_id AND i.property_id=o.property_id AND i.group_id=o.group_id
     AND o.is_reference AND NOT o.is_input AND i.process_id<>o.process_id
    WHERE i.is_input AND NOT i.is_reference
)
SELECT mode,count(*) AS links,count(DISTINCT (producer,consumer)) AS directed_pairs,
 count(DISTINCT flow_id) AS products,count(DISTINCT producer) AS producers,
 count(DISTINCT consumer) AS consumers
FROM links CROSS JOIN (VALUES ('compatible'),('declared')) m(mode)
WHERE mode='compatible' OR provider_id=producer
GROUP BY mode ORDER BY mode
