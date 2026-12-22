-- 2017 benchmark use, commodity to purchasing industry, in millions of dollars.
-- Equal industry/commodity numbers suggest a bridge, not a traced shipment.
WITH edges(input_code, industry) AS (VALUES
    ('331410','331420'), ('331420','335920'), ('335920','335311'),
    ('331420','335311'), ('335920','331420')
)
SELECT e.input_code, e.industry, f.amount AS purchases_m, f.flag,
       round(100*f.amount/i.intermediate_m,3) AS pct_intermediates
FROM edges e
LEFT JOIN base.flows f ON f.industry=e.industry AND f.input_code=e.input_code
    AND f.series='purchases'
LEFT JOIN base.industries i ON e.industry=i.industry
ORDER BY e.input_code, e.industry
