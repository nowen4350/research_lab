-- A general industrial route. Each stage has separate inputs and outputs.
-- Pair a physical claim with a broader BEA observation only at its own grain.
WITH steps(step, input_name, process_name, output_name, source_id, commodity, buyer) AS (
    VALUES
    (1,'helium-bearing natural gas','recovery','crude helium','USGS helium 2023','211000','325120'),
    (2,'crude helium','purification','high-purity helium','USGS helium 2023',NULL,NULL),
    (3,'high-purity helium','semiconductor processing','semiconductors','USGS MCS 2026','325120','334413')
)
SELECT s.step,s.input_name,s.process_name,s.output_name,s.source_id,
       f.input_title AS broad_category,i.title AS broad_buyer,f.amount AS category_million_usd
FROM steps s LEFT JOIN base.flows f ON f.series='purchases'
    AND f.input_code=s.commodity AND f.industry=s.buyer
LEFT JOIN base.industries i ON i.industry=s.buyer ORDER BY step
