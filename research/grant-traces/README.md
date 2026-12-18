# When does a grant first show a linked paper?

**Of 711 NIH projects with no linked publication in the first two calendar years after FY2016, 556 had one by year five (78.2%).** A two-year check would have flagged many projects whose records later showed papers. The data cannot tell us when those links first appeared in a database.

In a [second cohort](transfer.md), 630 of 827 early gaps also closed. A rule using award size and institute missed its target for choosing 100 records to inspect.

Run `just verify-grant-review "$FUNDING"` for both years with [the local files](#replay). [2016 aggregates](fy2016-v1.json) · [Selection SQL](cohort.sql) · [Follow-up SQL](outcomes.sql) · [2019 test protocol](protocol.md).

## How long should a reviewer wait?

The exploratory comparison follows the same 4,524 new R01 projects. Windows begin on January 1 of the next calendar year. Fiscal years start in October, so projects have unequal time between the award and the start of follow-up.

| Publication years | Projects with a link | Without one | First linked after year two | Distinct papers |
| --- | ---: | ---: | ---: | ---: |
| 2017–18 | 3,813 | 711 | 0 | 17,375 |
| 2017–21 | 4,369 | 155 | 556 | 44,657 |
| 2017–25 | 4,457 | 67 | 644 | 65,256 |

Including 2016 in both shorter windows changed the result to 504 of 646 (78.0%). This includes some time before award. A separate check found links to earlier publications for 333 projects. The [core project number](https://report.nih.gov/exporter-data-dictionary) is shared across funding years. A link alone cannot show that a particular transaction enabled the paper.

**Missing dates.** The matched cohort had 69,849 distinct PMIDs over all years. The local snapshot lacked 138. Seven of the 711 early flags had an undated link, all in the group with a later dated paper. Giving all seven an early date changes the rate to 549 of 704 (78.0%). This bounds the effect of those observed missing dates only. It cannot bound absent acknowledgments, unrelated papers that cite a shared resource or later reporting corrections.

**Missing links.** The denominator includes 58 projects with no link in any annual file. A first implementation dropped them from the award-year sensitivity calculation when every observation was null. Explicit filtered counts and a second query restored them. The primary count stayed the same. The remaining 67 at nine years warrant a record check. They are not evidence of failed research.

## Follow the dollars once

1. Start with 4,603 unique parent R01 projects marked new in the [2016 ExPORTER project file](https://reporter.nih.gov/exporter/projects/download/2016). Match the exact core number to the Federal Award Identification Number within HHS (`075`). The [Treasury file](https://www.usaspending.gov/download_center/award_data_archive) identified 4,524 at NIH (`7529`), 78 at other HHS agencies and one without a match. No title or investigator matching.
2. Sum the 4,987 signed NIH actions, including 104 decreases. This gives **$2,202,445,350 in FY2016 obligations**, with one zero-net project retained. These are commitments for a single fiscal year. [Treasury defines the spending fields](https://www.usaspending.gov/federal-spending-guide).
3. Check against ExPORTER. New applications alone total $2,178,659,608. In 154 projects this cost differs from the action sum. Including all parent R01 applications for the same project and year gives $2,203,258,139. That reconciles 100, introduces one new discrepancy and leaves 55 differences to investigate. Keep the two measures separate.
4. Collapse 76,645 link records to 75,265 distinct project–PMID pairs over all years. Use the [local PubMed](../../papers/) year for each matched article. [NIH's linkage process](https://report.nih.gov/faqs) integrates several sources. The [ModMag example](../micromachines/bench.md#follow-the-funding) shows how sources can disagree.

The 4,369 projects linked within five years carry $2,114,071,537 of those obligations. Repeating each project's net for every project–paper pair would report **$24,243,542,160**, an 11.47-fold overcount. The SQL keeps the incorrect sum as a diagnostic.

There are 48,627 pairs within five years. Of 44,657 distinct papers, 36,374 also have a link to another project in the 19 files. Dividing each paper equally among all observed supporting projects gives the cohort 19,383.33 paper equivalents. This illustrates how a counting convention changes the answer. Actual contributions are unobserved.

## Can this tell us where to invest?

The next dollar requires a comparison with what would have happened without funding. Neither source supplies declined applications and review scores. [Jacob and Lefgren](https://pmc.ncbi.nlm.nih.gov/articles/PMC3156466/) used both successful and unsuccessful applicants. [Wang, Jones and Wang](https://www.nature.com/articles/s41467-019-12189-3) compared narrow wins and near misses and examined who remained in the system. A study of later results among survivors alone would miss attrition.

Our [transfer test](transfer.md) measures coverage of records selected for inspection. The value of making a correction would require actual reviews.

## Replay

The [funding loader](../../data/funding/) pins three source releases. The study also uses a private 975,954-byte PMID and year lookup from `full-pubmed26n1767-e21942ab6af869c6`. Only its SHA-256 is published. The analysis reads local files and checks the input versions and every aggregate. An empty or ambiguous match fails.

```bash
just verify-grants "$FUNDING"

# Rebuild or independently verify the year lookup with the original read-only database.
uv run --locked python research/grant-traces/grant_study.py "$FUNDING" \
  --pubmed "$PUBMED_ROOT/native/full.duckdb" --check
```

For a new analysis use separate manifests and `--record "$FUNDING/new-result.json"` with `--pubmed`. Inspect the difference and publish a [fresh release](../../releases/). Never change the old inputs to fit a revised answer.

### Recreate the FY2019 review lists

Run `just verify-grant-plan "$FUNDING"` for the 2016 check and the [frozen selections](commitment-v1.json). The [selection script](funding_review.py) checks the training file, [protocol](protocol.md), both releases and the two private publication-year lookups. It reconstructs each forecast as an exact fraction, ranks the projects and compares a single SHA-256 digest over all candidates, amounts, predictions and both lists. It never prints their identities. The digest commits us to the entire decision before we measure performance.

On a new machine build the [five input manifests](../../data/funding/#build-the-local-tables) and run the 2016 lookup above first. Then regenerate the other lookup on the same snapshot.

```bash
uv run --locked python research/grant-traces/funding_review.py "$FUNDING" \
  --pubmed "$PUBMED_ROOT/native/full.duckdb" --check
```

The methods reading started in the same PubMed snapshot and arXiv `reading-04566c8439fd6f69`. Local title searches for `"impact of research grant funding"` and `"early-career setback"` across both collections returned two and three records, respectively. The selected reports were [PMID 21857758](https://pubmed.ncbi.nlm.nih.gov/21857758/) and [PMID 31575871](https://pubmed.ncbi.nlm.nih.gov/31575871/). The latter also appeared as [a preprint](https://arxiv.org/abs/1903.06958). These searches give design examples, with no claim of exhaustive coverage.
