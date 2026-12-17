-- Each paper can have both kinds of language or neither. Restrict to abstracts.
WITH populations AS (
    SELECT x.cohort, m.* FROM methods m, LATERAL (
        SELECT '1 All 1990-2025' AS cohort
        UNION ALL SELECT '2 All 1990-2020' WHERE year <= 2020
        UNION ALL SELECT '3 Screen 1990-2020' WHERE screened
        UNION ALL SELECT '4 Direct 1990-2025' WHERE scope = 'direct'
        UNION ALL SELECT '5 All 2021-2025' WHERE year >= 2021
        UNION ALL SELECT '6 Direct 2021-2025' WHERE scope = 'direct' AND year >= 2021
        UNION ALL SELECT '7 All 1990-1999' WHERE year < 2000
    ) x
), signs AS (
    SELECT *, confidence OR p_value AS conventional, bayes OR posterior_term AS bayesian
    FROM populations
)
SELECT cohort, sum(papers) AS abstracts,
       sum(papers) FILTER (WHERE conventional) AS ci_or_p,
       sum(papers) FILTER (WHERE frequentist) AS frequentist_word,
       sum(papers) FILTER (WHERE bayesian) AS bayesian_terms,
       sum(papers) FILTER (WHERE posterior_term) AS posterior_terms,
       sum(papers) FILTER (WHERE conventional AND bayesian) AS both,
       sum(papers) FILTER (WHERE NOT conventional AND NOT bayesian) AS neither
FROM signs GROUP BY cohort ORDER BY cohort;
