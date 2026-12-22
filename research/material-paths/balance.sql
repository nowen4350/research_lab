-- One commodity and one industry can share a code without being interchangeable.
WITH totals AS (
    SELECT industry,sum(amount) AS detail_m
    FROM base.flows WHERE series='purchases' GROUP BY industry
)
SELECT count(*) AS industries, max(abs(intermediate_m-detail_m)) AS max_difference_m,
       (SELECT count(*) FROM base.flows WHERE series='purchases' AND amount>0) AS purchases,
       (SELECT count(*) FROM base.flows WHERE series='supply' AND amount>0) AS outputs,
       (SELECT count(DISTINCT code) FROM base.crosswalk WHERE matches=1) AS unique_naics,
       (SELECT count(DISTINCT code) FROM base.crosswalk WHERE matches>1) AS multiple_candidates,
       (SELECT count(*) FROM base.crosswalk WHERE matches=0) AS unmapped
FROM totals JOIN base.industries USING (industry)
