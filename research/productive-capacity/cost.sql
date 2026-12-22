-- BEA 2017. Direct commodity purchases and embodied industry value added
-- are alternative measures with different denominators. Never add them.
WITH exposure AS (
    SELECT buyer.industry, buyer.title,
           CASE WHEN count(f.amount) FILTER (f.series='purchases')=2
                THEN sum(f.amount) FILTER (f.series='purchases') / buyer.output_m END AS direct,
           CASE WHEN count(s.intermediate_m) FILTER (f.series='requirements' AND
                     f.amount IS NOT NULL AND s.output_m>0)=2
                THEN sum(f.amount * (1 - s.intermediate_m / s.output_m))
                     FILTER (f.series='requirements') END AS embodied
    FROM base.industries buyer JOIN base.flows f USING(industry)
    JOIN base.industries s ON s.industry=f.input_code
    WHERE f.input_code IN ('511200','541511')
      AND buyer.industry IN ('333242','334413','334510','334517','622000','333611')
    GROUP BY buyer.industry,buyer.title,buyer.output_m
)
SELECT industry,title,round(direct*10000,3) AS direct_bp,
       round(embodied*5000,3) AS half_bp,round(embodied*9000,3) AS ninety_bp,
       round(embodied*10000,3) AS full_bp
FROM exposure ORDER BY industry
