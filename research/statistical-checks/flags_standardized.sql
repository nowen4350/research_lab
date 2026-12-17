-- Descriptive comparison only. Retain only strata observed in both groups.
WITH checked AS (
   SELECT pmid, count(*) AS pairs, bool_or(p_value IS NOT NULL) AS has_p,
          count(signal) > 0 AS flagged
   FROM reported_intervals GROUP BY pmid
), strata AS (
   SELECT year // 5 * 5 AS period, least(pairs, 3) AS mentions, has_p,
          countif(citing_pmids >= 100) AS high_n,
          countif(citing_pmids < 100) AS lower_n,
          countif(citing_pmids >= 100 AND flagged) AS high_f,
          countif(citing_pmids < 100 AND flagged) AS lower_f
   FROM checked JOIN studies USING(pmid)
   GROUP BY 1,2,3
)
SELECT count(*) AS shared_strata, sum(high_n) AS high_papers, sum(lower_n) AS lower_papers,
       round(100*sum(high_f)/sum(high_n), 3) AS high_pct,
       round(100*sum(high_n * lower_f / lower_n)/sum(high_n), 3) AS lower_reweighted_pct,
       round(100*sum(lower_f)/sum(lower_n), 3) AS lower_observed_pct
FROM strata WHERE high_n > 0 AND lower_n > 0;
