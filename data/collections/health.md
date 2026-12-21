# Medicare, drug regulation and drug-safety articles

Three collections with separate locks. Together they hold 12 archives and 111,706,236 compressed bytes, retrieved December 21, 2026. Archives and databases stay private under `.local/collections`.

| Collection | Lock | Contents | Bytes |
| --- | --- | --- | ---: |
| `medicare-v1` | [lock](health-medicare-v1.json) | Seven CMS CSV files | 49,829,560 |
| `openfda-drug-v1` | [lock](health-openfda-drug-v1.json) | Four openFDA ZIP files | 37,109,416 |
| `pmc-drug-safety-v1` | [lock](health-pmc-drug-safety-v1.json) | 1,293 articles as XML | 24,767,260 |

With the archives cached, `build` works offline. A refresh downloads again and needs a new output path.

```sh
just collections build --lock data/collections/health-medicare-v1.json
just collections refresh --collection openfda-drug-v1 --out .local/openfda.json
```

## What the tables measure

All columns are text. Cast numbers in the query.

| Table | Rows | Coverage and interpretation |
| --- | ---: | --- |
| `medicare_geography` | 36,994 | [Original Medicare Geographic Variation](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county), 2014 to 2024. National, state and county rows for several age groups. Filter `BENE_GEO_LVL`, `BENE_AGE_LVL` and `YEAR` before summing. The `Territory` and `ZZ` rows have no code. CMS marks suppressed values `*`, so use `TRY_CAST`. |
| `medicare_part_d`, `medicare_part_b` | 14,536; 799 | Drug spending for 2020 to 2024 in wide columns. Part D has an `Overall` row beside each manufacturer row. Part D spending is gross drug cost before manufacturer rebates. |
| `medicare_drug_geography` | 117,661 | 2024 Part D claims and cost by drug, national and state. |
| `medicare_service_geography` | 268,350 | 2024 Part B physician and supplier services by HCPCS code, place of service, nation and state. |
| `medicare_hospitals`, `medicare_hospital_services` | 3,044; 145,879 | 2024 inpatient totals by hospital, and by hospital and DRG. CMS leaves out small cells, so DRG rows do not add up to hospital totals. |
| `drug_products`, `drug_submissions` | 52,166; 189,510 | [Drugs@FDA](https://open.fda.gov/apis/drug/drugsfda/) from 29,537 applications. Of these, 26,826 have submissions. Original approval is `submission_type='ORIG'` with status `AP`. |
| `drug_recalls` | 18,237 | [Enforcement reports](https://open.fda.gov/apis/drug/enforcement/) from June 2012 to December 16, 2026. One row per recalled product. Count `event_id` for recall events. Two rows await classification and one of them has no recall number. |
| `drug_shortages` | 1,611 | [Shortage list](https://open.fda.gov/apis/drug/drugshortages/) by package, including resolved and discontinued entries. A snapshot, not a history. |
| `event_reports`, `event_drugs`, `event_reactions` | 12,000; 23,896; 31,165 | [Adverse event reports](https://open.fda.gov/apis/drug/event/), file 13 of 36 for the third quarter of 2026. |
| `articles`, `article_sections` | 1,293; 5,805 | [PMC open access articles](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) with top-level sections in reading order. 192 have no body text, mostly conference abstracts. |

Join recalls, shortages and approvals through the application numbers in the `openfda` JSON column. Medicare drug files have names only, so matching them to FDA products needs a reviewed crosswalk.

## Limits

- The event file is a fixed slice for building and testing methods. It is not a random sample of the quarter's 421,396 reports. Do not estimate rates or disproportionality from it. A report does not show that a drug caused an event.
- openFDA keeps only current files. URLs are reused and the number of event files can change, so a refresh may differ or fail. Exact replay needs the pinned archives.
- openFDA device recalls, 510(k) records and labels are left out. The device recall and 510(k) files exceed the 125 MB transfer limit.
- The Medicare tables describe Original Medicare, apart from the Medicare Advantage counts in the geography file and the Part D files, which cover both.
- Articles match a title search for pharmacovigilance, drug safety, drug recalls, drug shortages or Medicare, published 2023 to 2025. Only CC BY and CC0 articles are kept. `year` is the earliest date in the article, so one is 2022. Tables and captions inside a section are flattened into its text.
- data.cms.gov stalled during some transfers on December 21, 2026. Stop a refresh with no progress after a minute and repeat it.

## Refresh the article selection

The [selection](health-pmc-v1.json) pins 1,293 of 1,296 search results by version, XML MD5 and license. Three had other licenses. Refresh reads those exact files and stops if one changed or disappeared. To move the selection forward, write a new file and add a new versioned group that points to it.

```sh
uv run --locked python -m data.collections.health_pmc data/collections/health-pmc-v2.json
```

[Sources and openFDA reader](health.py), [PMC selection and reader](health_pmc.py), [tests](test_health.py).
