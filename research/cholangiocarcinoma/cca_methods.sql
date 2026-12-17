-- Count abstracts, including those with multiple and no method mentions.
WITH docs AS (
    SELECT in_title, lower(regexp_replace(abstract, '\p{Zs}', ' ', 'g')) AS body,
           confidence, p_value, frequentist, bayes OR posterior_term AS bayesian
    FROM articles
    WHERE scope = 'direct' AND abstract IS NOT NULL AND year BETWEEN 1990 AND 2025
), cohorts AS (
    SELECT 'Title or abstract' AS matching, * FROM docs
    UNION ALL
    SELECT 'Title only', * FROM docs WHERE in_title = 'direct'
)
SELECT matching, count(*) AS abstracts, countif(confidence OR p_value) AS ci_or_p,
       countif(bayesian) AS bayesian_terms, countif(frequentist) AS frequentist_word,
       countif((confidence OR p_value) AND bayesian) AS both,
       countif(regexp_matches(body, '\bkaplan[ –-]meier\b')) AS kaplan_meier,
       countif(regexp_matches(body, '\bcox.{0,30}\b(regression|model|hazard|analysis|analyses)')) AS cox,
       countif(regexp_matches(body, '\blogistic[- ]regression\b')) AS logistic_regression,
       countif(regexp_matches(body, '\bpropensity[- ](score|match|weight)')) AS propensity
FROM cohorts GROUP BY matching ORDER BY abstracts DESC;
