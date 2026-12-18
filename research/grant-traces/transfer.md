# Who gets the 100 reviews?

**The forecast missed both targets.** Grouping by institute and award size found 19 persistent publication gaps. A uniform selection of 100 projects would find 23.82 in expectation. Simply taking the 100 largest obligations found 29. This one comparison gives little reason to deploy either ranking.

Run `just verify-grant-review "$FUNDING"` with [the saved inputs](README.md#recreate-the-fy2019-review-lists). [Forecast protocol](protocol.md) · [Selection digest](commitment-v1.json) · [Score](transfer-v1.json) · [Cohort totals](fy2019-v1.json).

## What was held back?

The [FY2016 exploration](README.md) supplied 711 records, of which 155 still lacked a dated paper after five years. The [protocol commit](https://github.com/nowen4350/research_lab/commit/62e2cabc766eba2469fa72aeea65a5249400a679) fixed how to pool groups, break ties and measure success. The [next decision](https://github.com/nowen4350/research_lab/commit/186cf61c6c4d5138c0858750ad28f0b030ec7ab2) committed the FY2019 predictions and both lists before scoring.

Of 4,983 new parent R01 projects in FY2019, 4,902 matched NIH awards. Another 80 matched other HHS agencies and one had no match. Of the NIH projects, 827 lacked a linked publication in 2020–21. Of these, 630 had a paper dated 2022–24 (76.2%). **197 still had no dated link within five years.** This is a retrospective test of publication years. Later corrections can affect every cohort. The archive does not reconstruct an office's 2021 records.

## How did the rankings do?

| Rule | Persistent gaps per 100 | Difference from uniform expectation |
| --- | ---: | ---: |
| Group forecast learned on FY2016 | 19 | −4.82 |
| Largest FY2019 net obligations | 29 | +5.18 |
| Uniform without replacement | 23.82 expected | 0 |

The forecast needed at least 29 hits to beat the uniform expectation by five and to match the largest awards. The two lists shared four projects. The central 95% range for a uniform sample is **16–32**. This is the exact hypergeometric distribution for 100 draws from 827 records with 197 hits. It describes random lists for this single cohort. It gives no uncertainty interval for transfer to another year.

Across all 827 forecasts the observed rate was 23.82%. The group mean was 21.99%, versus 21.80% for the constant pooled forecast. Mean squared probability error (Brier score, lower is better) was **0.18364 grouped** and **0.18187 pooled**. The extra distinctions did not improve prediction here.

Seven eligible projects had an undated link. Assigning every unknown date to the five-year window would lower 197 to 196 and leave both selected hit counts unchanged with lists fixed. Missing acknowledgments remain unmeasured.

## What would change the decision?

A persistent gap could mean a missing link, another kind of output or a longer delay. The test measures where records still look incomplete. It cannot identify unproductive work or estimate the benefits of an extra grant.

Before proposing a new ranking, measure an outcome an office could act on. For a random sample of early flags, compare what independent reviewers can verify against the archive and record minutes per useful correction. Reserve an untouched cohort for any new test. A priority derived from the 29 hits here would be exploratory.

The [grader](grade_review.py) recomputes the [choices](funding_review.py) and checks the digest before using later years. It verifies counts against a separate [first-publication calculation](outcomes.sql). The tests enumerate all uniform draws for 330 small population and budget combinations.
