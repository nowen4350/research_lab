-- Replace the codes below with any six-digit 2017 NAICS codes.
-- Ambiguous or unmapped codes return one diagnostic row per candidate, without amounts.
WITH requested(code) AS (VALUES ('333611'),('334413'),('325120')),
matched AS (
    SELECT r.code, n.title, c.industry, c.matches
    FROM requested r LEFT JOIN base.naics n USING (code)
    LEFT JOIN base.crosswalk c USING (code)
)
SELECT m.code, m.title, m.industry, m.matches, f.input_code, f.input_title,
       f.amount AS purchases_million_usd,
       round(100*f.amount/nullif(i.intermediate_m,0),2) AS pct_intermediate,
       round(f.amount/nullif(i.output_m,0),6) AS per_dollar_of_output
FROM matched m LEFT JOIN base.industries i USING (industry)
LEFT JOIN base.flows f ON f.industry=m.industry AND m.matches=1
    AND f.series='purchases' AND f.amount>0
QUALIFY row_number() OVER (PARTITION BY m.code ORDER BY f.amount DESC, f.input_code, m.industry)<=10
ORDER BY m.code, f.amount DESC, f.input_code, m.industry
