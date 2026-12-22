# How does the literature sample change over time?

[How long does a reported association persist?](lag.md) Check one registry study against the timing it actually reports.

In 2025, **5 of 1,770** abstracts matching cholangiocarcinoma or bile duct cancer directly contained Bayesian language. Adding records that used only broader biliary terms raised the count to **21 of 2,179**. That changes the apparent rate from 0.28% to 0.96%. It also changes the question.

**Follow a shared source.** [Eleven reports name the same data release](shared-data.md). Seven have a recorded citation to a common reference. [Compare the same estimate in five abstracts](shared-data.md#what-happens-when-we-compare-one-number) with `python3 research/cholangiocarcinoma/cell_check.py`, using only the printed values in Git.

The [topic recipe](../../data/pubmed/warehouse/literature.sql) searches the full local article table before joining the narrower observational study screen. It assigns direct terms priority over broader mentions and saves title matches separately. The resulting file contains topic records and aggregate method counts across the full collection of abstracts from 1990 through 2025.

## How much does the search change the result?

[Reference tables](results.json) use PubMed `full-pubmed26n1767-e21942ab6af869c6`. Match the disease in the title or abstract and count method markers in the **abstract**. The last column excludes records that mention an age–period–cohort model or BAPC in the title or abstract. It is an exploratory check chosen after examining the timeline.

| Publication years | Disease terms | Bayesian marker | Marker after excluding model terms |
| --- | --- | ---: | ---: |
| 2020–24 | Direct | 15 / 7,380 (0.20%) | 15 / 7,375 (0.20%) |
| 2020–24 | Broader only | 5 / 1,457 (0.34%) | 3 / 1,454 (0.21%) |
| 2025 | Direct | 5 / 1,770 (0.28%) | 4 / 1,768 (0.23%) |
| 2025 | Broader only | 16 / 409 (3.91%) | 6 / 396 (1.52%) |

Of the 16 hits in the last row, ten also mention the model. All ten identify the same GBD release. Excluding this language removes much of the jump, though a difference remains. These small counts mix disease burden projections with research on individual patients.

Over 1990–2025, 21,751 abstracts had a direct disease match and 4,194 more had broader matches alone. Of the direct matches, 6,240 mentioned a confidence interval or p-value, 25 had Bayesian language and seven had both. Across all 25,616,178 abstracts in the date range, the corresponding counts were 4,317,030, 82,868 and 10,456. These categories overlap. A p-value or confidence interval is a reporting cue, insufficient to classify a paper's whole analysis as frequentist.

An abstract qualifies for the Bayesian marker if it uses selected Bayesian terms, Bayes factors, credible intervals or posterior probability or distribution language. The search removes several common strings including naïve Bayes and Bayesian information criterion. It can miss methods described only in the full text.

## Run

With [small local databases](../../data/marts/), use `just study-sql research/cholangiocarcinoma/timeline.sql`. The [seven saved queries](queries-v1.json) use `biliary-v1` and preserve both direct and broader mentions.

With the reference databases installed, run `uv run --locked python data/pubmed/summary_tables.py "$PUBMED_ROOT" --check` from the repository root. To use other inputs, prepare the [PubMed demo or a full topic database](../../data/pubmed/) and set `PUBMED_ROOT`. The demo has no 2025 results. Run individual queries as follows.

```bash
data/pubmed/sql --cca < research/cholangiocarcinoma/timeline.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/cca_methods.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/method_counts.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/cca_fractions.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/reported_percentages.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/scope_sensitivity.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/source_reports.sql
```

| Query | How to interpret it |
| --- | --- |
| [Timeline](timeline.sql) | Counts direct and broader abstracts in five-year periods. The last period includes only 2025. |
| [Topic methods](cca_methods.sql) | Compare direct title matches with direct mentions anywhere in the title or abstract. |
| [Method counts](method_counts.sql) | Compare confidence interval and p-value mentions with Bayesian terminology. Both can occur in the same abstract. |
| [Printed fractions](cca_fractions.sql) | Check adjacent fractions and percentages against their printed precision. The synthetic example deliberately prints 5/20 as 20%. |
| [Broader fraction screen](reported_percentages.sql) | Include intervening nouns and denominators of one. [Read all nine large gaps](../statistical-checks/percentages.md) through 2026. |
| [Model language](scope_sensitivity.sql) and [paper selection](source_reports.sql) | Describe the 2025 age–period–cohort cluster and find the reports to check for shared data. |

A mention of a method does not establish how the analysis was carried out. These counts describe reporting and retrieval. They cannot measure treatment effectiveness or prognosis. Changes in indexing, terminology, and abstract availability also affect the results.
