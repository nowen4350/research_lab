-- If a coefficient b was copied into an odds-ratio column, a log-Wald
-- interval might be centered at exp(b). This is a clue, never a correction.
-- Require three printed decimal places on all three fields and at least two
-- distinct matches in one paper. Allow half a unit in the last place.
WITH parsed AS (
    SELECT pmid, estimate, ci_low, ci_high,
           regexp_extract_all(fragment, '[0-9]*\.[0-9]+|[0-9]+') AS vals
    FROM reported_intervals
    WHERE ci_low >= 0.1 AND ci_high > ci_low AND estimate BETWEEN 0.001 AND 10
), precise AS (
    SELECT DISTINCT pmid, estimate, ci_low, ci_high
    FROM parsed
    WHERE vals[2] = '95'
      AND regexp_full_match(vals[1], '[0-9]*\.[0-9]{3}')
      AND regexp_full_match(vals[3], '[0-9]*\.[0-9]{3}')
      AND regexp_full_match(vals[4], '[0-9]*\.[0-9]{3}')
), compatible AS (
    SELECT * FROM precise
    WHERE estimate + .0005 >= ln(sqrt((ci_low - .0005) * (ci_high - .0005)))
      AND estimate - .0005 <= ln(sqrt((ci_low + .0005) * (ci_high + .0005)))
)
SELECT pmid, citing_pmids, estimate AS printed, ci_low, ci_high,
       round(exp(estimate), 4) AS exp_printed, round(sqrt(ci_low * ci_high), 4) AS geometric_mean
FROM compatible JOIN studies USING (pmid)
QUALIFY count(*) OVER (PARTITION BY pmid) >= 2
ORDER BY citing_pmids DESC, pmid, estimate
