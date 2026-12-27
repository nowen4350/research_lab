-- Compare full removal of *industry value added* with a priced service input.
-- Neither variable separately identifies creation or paid runtime.
WITH costs AS (
    SELECT
        f.industry, b.title, b.output_m,
        CASE f.input_code
            WHEN '518200' THEN 'hosting'
            ELSE 'software'
        END AS kind,
        CASE f.input_code WHEN '518200' THEN 1 ELSE 2 END AS expected,
        count(f.amount) FILTER (f.series = 'purchases') AS purchases,
        count(f.amount) FILTER (
            f.series = 'requirements' AND s.intermediate_m IS NOT NULL AND s.output_m > 0
        ) AS coefficients,
        sum(f.amount) FILTER (f.series = 'purchases') / b.output_m AS direct,
        sum(f.amount * (1 - s.intermediate_m / s.output_m))
            FILTER (f.series = 'requirements') AS embodied
    FROM base.flows f
    JOIN base.industries b USING (industry)
    JOIN base.industries s ON f.input_code = s.industry
    WHERE f.input_code IN ('511200', '541511', '518200')
    GROUP BY f.industry, b.title, b.output_m, kind, expected
)
SELECT industry, title, kind,
       CASE WHEN purchases = expected AND output_m > 0 THEN direct * 10000 END AS direct_bp,
       CASE WHEN coefficients = expected THEN embodied * 10000 END AS embodied_bp
FROM costs
ORDER BY industry, kind
