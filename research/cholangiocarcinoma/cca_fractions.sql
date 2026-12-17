-- Look only for adjacent ungrouped integer fractions followed by a percentage.
-- Skip denominators of 1 to avoid status codes like ECOG 0/1.
-- Ties at the last printed digit are allowed in either rounding direction.
WITH hits AS (
    SELECT pmid, year, scope, unnest(regexp_extract_all(
        regexp_replace(abstract, '\p{Zs}', ' ', 'g'),
        '(?:^|[^0-9A-Za-z.,/])([0-9]{1,7})\s*/\s*([1-9][0-9]{0,6})\s*\(\s*([0-9]{1,3}(?:\.[0-9]{1,3})?)\s*%\s*\)',
        ['part', 'total', 'percent'])) AS m
    FROM articles WHERE contains(abstract, '/') AND contains(abstract, '%')
), parsed AS (
    SELECT pmid, year, scope, m.part::BIGINT AS n, m.total::BIGINT AS denominator,
           m.percent AS printed, m.percent::DOUBLE AS pct,
           pow(10, -length(split_part(m.percent, '.', 2))) / 2 AS rounding
    FROM hits
), compared AS (
    SELECT *, 100.0 * n / denominator AS calculated
    FROM parsed WHERE denominator > 1 AND n <= denominator AND pct <= 100
)
SELECT pmid, year, scope, n, denominator, printed, round(calculated, 4) AS calculated_pct,
       round(abs(pct - calculated), 4) AS gap_pp
FROM compared WHERE abs(pct - calculated) > rounding + 1e-10
ORDER BY gap_pp DESC, pmid, n, denominator;
