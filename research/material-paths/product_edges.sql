-- Each pair shares a unit process. This cannot establish mass transfer into the output.
WITH products AS (
    SELECT e.process_id,e.flow_id,e.is_input,e.is_reference
    FROM base.exchanges e JOIN base.flows f USING(flow_id)
    JOIN base.processes p USING(process_id)
    WHERE f.kind='PRODUCT_FLOW' AND p.kind='UNIT_PROCESS'
      AND e.amount>0 AND NOT e.avoided
), links AS (
    SELECT DISTINCT i.process_id, i.flow_id AS src, o.flow_id AS dst
    FROM products i JOIN products o USING(process_id)
    WHERE i.is_input AND NOT i.is_reference AND NOT o.is_input AND o.is_reference
)
SELECT count(*) AS process_triples,count(DISTINCT process_id) AS processes,
       count(DISTINCT (src,dst)) AS product_pairs,count(DISTINCT src) AS inputs,
       count(DISTINCT dst) AS outputs,countif(src=dst) AS self_triples
FROM links
