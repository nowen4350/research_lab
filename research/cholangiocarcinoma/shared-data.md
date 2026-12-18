# Eleven papers, one named data release

A reviewer looking for independent evidence can miss a shared source by following citations alone. Among 11 papers in a small PubMed search, **all 11 describe using the Global Burden of Disease Study 2021**. Seven had a recorded citation to the same [GBD incidence and disability paper](https://doi.org/10.1016/S0140-6736(24)00757-8). That paper reports on the release. Its citation is one clue to reuse.

[Reviewed graph](../../frontier/graphs/cca.source.json) · [Search counts](README.md) · [Cohort overlap in a different study](../early-warning/cohorts.md)

## Check the comparison offline

```bash
python3 frontier init
python3 frontier reuse cca.source data:gbd:2021 pmid:38642570
python3 frontier graph cca.source --target data:gbd:2021
```

The first comparison uses the 55 unordered pairs of papers with the same reviewed dataset link. Five pairs had a recorded direct citation between them. Seven papers cited the reference report, giving 21 pairs. Three of the five direct pairs also shared the reference. That leaves **5 + 21 − 3 = 23** pairs discoverable by at least one of these two clues and **32 without either**. Three reports lacked outgoing references in this PubMed snapshot. An absent edge is inconclusive.

This was an **exploratory check**. We chose the reference after looking at shared citations. We did not test every possible graph search. The sample contains no negative controls. It cannot estimate how often a citation falsely implies shared inputs.

## Source check

The query found papers with Bayesian terminology in the abstract and age–period–cohort language in the title or abstract. Ten used broader biliary terms without a direct term. One also mentioned bile duct cancer. All had PubMed year 2025. We reviewed the named data source in each report. The [GBD data guide](https://www.healthdata.org/sites/default/files/2024-06/IHME_GBD_2021_DATA_TOOLS_GUIDE_06262024.pdf) distinguishes outputs provided by the project.

| Scope of the analysis | Evidence for the data release |
| --- | --- |
| Global gallbladder and biliary burden, inequality or projections | [39742398](https://doi.org/10.1111/liv.16199), [39848314](https://pubmed.ncbi.nlm.nih.gov/39848314/), [40139093](https://pubmed.ncbi.nlm.nih.gov/40139093/), [40421298](https://doi.org/10.3389/fmed.2025.1520714), [40826385](https://pubmed.ncbi.nlm.nih.gov/40826385/) |
| China, including analyses across several gastrointestinal cancers | [40427934](https://doi.org/10.3390/healthcare13101096), [40629282](https://pubmed.ncbi.nlm.nih.gov/40629282/), [41008799](https://doi.org/10.3390/cancers17182954) |
| Other populations or country groups | [40837750](https://doi.org/10.4251/wjgo.v17.i8.109245), [40910256](https://pubmed.ncbi.nlm.nih.gov/40910256/), [40973594](https://pubmed.ncbi.nlm.nih.gov/40973594/) |

The shared source tells us **where to look for dependence**. The authors can select different causes, ages, countries, measures and years, or use different forecasting models. For example, a projection covering several cancers among younger adults in China answers a different question from a worldwide all-age estimate for gallbladder and biliary cancers. Counting reports as independent confirmations would require a further check. Collapsing them to one estimate would discard real distinctions.

**Next check.** For each estimate under comparison, record the cause definition, location, sex, age, year, measure, unit and whether the number is a historical estimate or a projection. Compare two reports on a matched cell first. Keep a dimension unresolved when the publication omits it. This graph alone cannot identify shared people or quantify covariance.

## Recreate the paper selection

After noticing the change in language in the existing SQL timeline, we searched `lab-papers search '"biliary tract" Bayesian' --scope abstract --source pubmed --after 2025 --before 2025` (18 hits). The 11 reports come from a separate SQL filter that uses the [broader topic vocabulary](../../data/pubmed/warehouse/literature.sql) and an [exploratory model-language check](scope_sensitivity.sql).

Use the local database built from `full-pubmed26n1767-e21942ab6af869c6`. Look for the named input in each article's methods and compare the citation list separately. The input labels in the graph are reading judgments. They can be reviewed with the source locators.

```bash
data/pubmed/sql --cca < research/cholangiocarcinoma/source_reports.sql
lab-papers --json overlap pmid:39742398 pmid:39848314 pmid:40139093 \
  pmid:40421298 pmid:40427934 pmid:40629282 pmid:40826385 pmid:40837750 \
  pmid:40910256 pmid:40973594 pmid:41008799 pmid:38642570
```
