-- Exploratory. Check whether a change in vocabulary reflects a change in topics.
-- Detection of Bayesian terms uses the abstract only. Look for the named model
-- in the title or abstract and keep counts in the full and remaining groups.
WITH tagged AS (
    SELECT CASE WHEN year = 2025 THEN '2025' ELSE '2020-2024' END AS period,
           scope, bayes OR posterior_term AS bayesian,
           regexp_matches(lower(concat_ws(' ', title, abstract)),
              '\b(bapc|age[-\s\p{Zs}‐‑–—]+period[-\s\p{Zs}‐‑–—]+cohort)\b') AS age_period_cohort
    FROM articles
    WHERE abstract IS NOT NULL AND year BETWEEN 2020 AND 2025
)
SELECT period, scope, count(*) AS abstracts,
       countif(bayesian) AS bayesian_terms, countif(age_period_cohort) AS apc_terms,
       countif(bayesian AND age_period_cohort) AS both,
       countif(NOT age_period_cohort) AS other_abstracts,
       countif(bayesian AND NOT age_period_cohort) AS other_bayesian_terms
FROM tagged GROUP BY period, scope ORDER BY period, scope;
