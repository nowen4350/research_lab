# Eleven papers, one named data release

A reviewer looking for independent evidence can miss a shared source by following citations alone. Among 11 papers in a small PubMed search, **all 11 describe using the Global Burden of Disease Study 2021**. Seven had a recorded citation to the same [GBD incidence and disability paper](https://doi.org/10.1016/S0140-6736(24)00757-8). That paper reports on the release. Its citation is one clue to reuse.

[Reviewed graph](../../frontier/graphs/cca.source.json) · [Search counts](README.md) · [Cohort overlap in a different study](../early-warning/cohorts.md)

## Check the comparison offline

```bash
python3 frontier init
python3 frontier reuse cca.source data:gbd:2021 pmid:38642570
python3 frontier graph cca.source --target data:gbd:2021
python3 research/cholangiocarcinoma/cell_check.py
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

## What happens when we compare one number?

We followed the common source to five global reports in the set. We selected the worldwide number of **new gallbladder and biliary tract cancer cases** estimated for 2021. This is a historical, modelled count for the combined category. A rate per 100,000, a projection, a national subgroup or a count of cholangiocarcinoma alone would answer a different question.

| Where the count appears | 1990 | 2021 |
| --- | ---: | ---: |
| [39742398, abstract](https://onlinelibrary.wiley.com/doi/full/10.1111/liv.16199) | — | 216,768 |
| [39848314, abstract](https://pubmed.ncbi.nlm.nih.gov/39848314/) | — | 216,768.3 |
| [40139093, abstract](https://pubmed.ncbi.nlm.nih.gov/40139093/) | — | 216,768 |
| [40421298, abstract](https://www.frontiersin.org/journals/medicine/articles/10.3389/fmed.2025.1520714/full) | 107,797 | 216,768 |
| [40826385, abstract](https://link.springer.com/article/10.1186/s12876-025-04121-5) | 107,798 | 216,768 |
| [39742398, Table 1, global row](https://onlinelibrary.wiley.com/doi/full/10.1111/liv.16199) | 107,797.8 | 216,768.3 |

The table row adds precision from an existing report. Dashes mean no count transcribed from that abstract. We found all seven abstract values in the local records. We checked their meaning against the sources. Exact cause codes, download dates and age and sex filters have not been independently reconstructed for each paper.

**2021.** If each abstract rounds to its printed precision and ties may go either way, any value from 216,768.25 through 216,768.35 can explain all five displays. This narrow range describes **printing precision**. The [published 95% uncertainty interval](https://pubmed.ncbi.nlm.nih.gov/39848314/) is much wider, from 181,888.0 to 245,237.6. We would treat these as one possible lineage when pooling the historical estimate. The analyses and projections can still differ.

**1990.** The two integer displays touch at 107,797.5 if opposite tie conventions are allowed. The table value rules out that explanation for all three. A value of 107,797.8 gives 107,798 under nearest-integer rounding and 107,797 under truncation. That is one possible explanation. The authors' actual formatting conventions remain unknown. The one-case difference does not establish a statistical mistake.

[Printed values](incidence.json) · [Decimal calculation](cell_check.py). To check the seven literal values again, save `lab-papers --json show pmid:ID` in a private folder under `pmid:ID.json` for each of the five PMIDs. Pass that folder to `cell_check.py --records`. This checks the digits and precision, leaving interpretation to the reader.

**Next check.** Record the exact cause definition, location, sex, age, year, measure, unit and data revision for each estimate before combining them. Keep a dimension unresolved when the publication omits it. This graph alone cannot identify shared people or quantify covariance.

## Recreate the paper selection

After noticing the change in language in the existing SQL timeline, we searched `lab-papers search '"biliary tract" Bayesian' --scope abstract --source pubmed --after 2025 --before 2025` (18 hits). The 11 reports come from a separate SQL filter that uses the [broader topic vocabulary](../../data/pubmed/warehouse/literature.sql) and an [exploratory model-language check](scope_sensitivity.sql).

Use the local database built from `full-pubmed26n1767-e21942ab6af869c6`. Look for the named input in each article's methods and compare the citation list separately. The input labels in the graph are reading judgments. They can be reviewed with the source locators.

```bash
data/pubmed/sql --cca < research/cholangiocarcinoma/source_reports.sql
lab-papers --json overlap pmid:39742398 pmid:39848314 pmid:40139093 \
  pmid:40421298 pmid:40427934 pmid:40629282 pmid:40826385 pmid:40837750 \
  pmid:40910256 pmid:40973594 pmid:41008799 pmid:38642570
```
