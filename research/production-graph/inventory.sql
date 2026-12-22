-- Preserve input, property and unit group together, including flows with no known producer.
CREATE TEMP VIEW products AS
SELECT DISTINCT e.process_id, e.flow_id, e.property_id, u.group_id, f.name AS flow_name,
    p.name AS process_name, e.is_input, e.is_reference
FROM base.exchanges e
JOIN base.processes p USING (process_id)
JOIN base.flows f USING (flow_id)
JOIN base.units u USING (unit_id)
WHERE p.kind='UNIT_PROCESS' AND f.kind='PRODUCT_FLOW' AND e.amount>0 AND NOT e.avoided
    AND e.property_id IS NOT NULL AND u.group_id IS NOT NULL
    AND ((e.is_reference AND NOT e.is_input) OR (NOT e.is_reference AND e.is_input));

-- The output points to a possible process. A process points to its input products.
SELECT concat('flow:',flow_name,' [',flow_id,'/',property_id,'/',group_id,']') AS flow,
       concat('process:',process_name,' [',process_id,']') AS process, flow_name, is_input
FROM products ORDER BY 1,2,4;
