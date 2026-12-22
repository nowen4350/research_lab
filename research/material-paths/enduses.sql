WITH pairs AS (
    SELECT DISTINCT sheet, code FROM base.industry_links
), coverage AS (
    SELECT p.sheet, p.code, count(DISTINCT c.code) AS candidates,
           count(DISTINCT c.industry) AS industries
    FROM pairs p LEFT JOIN prod.crosswalk c ON starts_with(c.code, p.code)
    GROUP BY p.sheet, p.code
)
SELECT length(code) AS digits, count(*) AS pairs,
       countif(candidates = 0) AS unmatched, countif(candidates = 1) AS single_code,
       countif(candidates > 1) AS multiple_codes,
       countif(industries = 1) AS single_bea, countif(industries > 1) AS multiple_bea
FROM coverage GROUP BY digits ORDER BY digits
