# How does the literature sample change over time?

Compare papers that name cholangiocarcinoma or bile duct cancer directly with those that use broader biliary terminology. Count mentions of methods in titles and abstracts to see how sensitive a search is to its scope.

The [topic recipe](../../data/pubmed/warehouse/literature.sql) searches the full local article table before joining the narrower observational study screen. It assigns direct terms priority over broader mentions and saves title matches separately. The resulting file contains topic records and aggregate method counts across the full collection of abstracts from 1990 through 2025.

## Run

Prepare the [PubMed demo or a full topic database](../../data/pubmed/) and set `PUBMED_ROOT`. Run these commands at the repository root.

```bash
data/pubmed/sql --cca < research/cholangiocarcinoma/timeline.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/cca_methods.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/method_counts.sql
data/pubmed/sql --cca < research/cholangiocarcinoma/cca_fractions.sql
```

| Query | How to interpret it |
| --- | --- |
| [Timeline](timeline.sql) | Counts direct and broader abstracts in five-year periods. The last period includes only 2025. |
| [Topic methods](cca_methods.sql) | Compare direct title matches with direct mentions anywhere in the title or abstract. |
| [Method counts](method_counts.sql) | Compare confidence interval and p-value mentions with Bayesian terminology. Both can occur in the same abstract. |
| [Printed fractions](cca_fractions.sql) | Check adjacent fractions and percentages against their printed precision. The synthetic example deliberately prints 5/20 as 20%. |

A mention of a method does not establish how the analysis was carried out. These counts describe reporting and retrieval. They cannot measure treatment effectiveness or prognosis. Changes in indexing, terminology, and abstract availability also affect the results.
