-- The split is made from outputs alone. One row per documented output flow.
CREATE TEMP VIEW products AS
WITH refs AS (
    SELECT p.process_id, e.flow_id AS product,
           regexp_extract(p.category, '/([0-9]{4}):', 1) AS industry
    FROM base.processes p JOIN base.exchanges e USING (process_id)
    JOIN base.flows f USING (flow_id)
    WHERE p.kind='UNIT_PROCESS' AND p.category LIKE '31-33: Manufacturing/%'
      AND e.is_reference AND NOT e.is_input AND NOT e.avoided
      AND e.amount>0 AND f.kind='PRODUCT_FLOW'
    QUALIFY count(*) OVER (PARTITION BY p.process_id)=1
)
SELECT * FROM refs
WHERE left(industry,3) IN ('321','322','326','327','331','332','333','334','335','336','337','339')
QUALIFY row_number() OVER (PARTITION BY product ORDER BY process_id)=1;

-- Presence in the inventory only. No default supplier or mass imputation.
CREATE TEMP VIEW links AS
SELECT DISTINCT p.product, e.flow_id, e.property_id, u.group_id
FROM products p JOIN base.exchanges e USING (process_id)
JOIN base.flows f USING (flow_id) JOIN base.units u USING (unit_id)
WHERE e.is_input AND NOT e.is_reference AND NOT e.avoided AND e.amount>0
  AND f.kind='PRODUCT_FLOW' AND e.property_id IS NOT NULL AND u.group_id IS NOT NULL;
