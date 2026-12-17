-- Track the vocabulary of abstracts over time. Keep broader biliary mentions separate.
WITH tagged AS (
    SELECT year // 5 * 5 AS first_year, scope, in_title,
           confidence OR p_value AS ci_or_p,
           bayes OR posterior_term AS bayesian
    FROM articles
    WHERE abstract IS NOT NULL AND year BETWEEN 1990 AND 2025
)
SELECT first_year, least(first_year + 4, 2025) AS last_year, scope,
       count(*) AS abstracts, countif(in_title = scope) AS title_matches,
       countif(ci_or_p) AS ci_or_p, countif(bayesian) AS bayesian_terms,
       countif(ci_or_p AND bayesian) AS both
FROM tagged GROUP BY first_year, scope ORDER BY first_year, scope;
