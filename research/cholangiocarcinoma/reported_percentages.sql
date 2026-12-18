-- A narrow format chosen after reading PMID 41955548. A mismatch is a review lead.
-- Normalize horizontal spaces, retain zeros after the decimal, and compare integers.
WITH papers AS (
    SELECT pmid, scope, year,
           CASE WHEN year = 2026 THEN '2026' ELSE '1990-2025' END AS period,
           lower(regexp_replace(abstract, '\p{Zs}', ' ', 'g')) AS body
    FROM articles WHERE year BETWEEN 1990 AND 2026 AND abstract IS NOT NULL
), ratios AS (
    SELECT pmid, unnest(regexp_extract_all(body,
      '(?:^|[^\p{N}\p{L}.,+/-])[0-9]{1,7}\s*/\s*[0-9]{1,7}(?:\s+(?:patients?|assessments?|cases?|participants?|samples?|subjects?|individuals?))?\s*\(\s*[0-9]{1,3}(?:\.[0-9]{1,3})?\s*%\s*\)'
    )) AS phrase
    FROM papers WHERE contains(body,'/') AND contains(body,'%')
), tokens AS (
    SELECT pmid, regexp_extract_all(phrase, '[0-9]+(?:\.[0-9]+)?') AS numbers FROM ratios
), printed AS (
    SELECT pmid, numbers[1]::BIGINT AS num, numbers[2]::BIGINT AS den,
           replace(numbers[3], '.', '')::BIGINT AS units,
           CASE length(split_part(numbers[3], '.', 2))
             WHEN 0 THEN 1 WHEN 1 THEN 10 WHEN 2 THEN 100 ELSE 1000 END AS scale
    FROM tokens
), compared AS (
    SELECT *, abs(100 * num * scale - den * units) AS gap
    FROM printed WHERE num <= den AND den > 0 AND units <= 100 * scale
)
-- Aggregate output
SELECT period, scope, count(DISTINCT p.pmid) AS abstracts,
       count(DISTINCT c.pmid) AS with_ratio, count(c.pmid) AS ratios,
       countif(2 * gap > den) AS outside_rounding,
       count(DISTINCT c.pmid) FILTER (WHERE 2 * gap > den) AS papers_to_check,
       countif(gap >= 5 * den * scale) AS at_least_five_points
FROM papers p LEFT JOIN compared c USING (pmid)
GROUP BY period, scope ORDER BY period, scope;
