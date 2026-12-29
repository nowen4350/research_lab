# What does a country field tell us about Defense purchasing?

[Trademarks and Defense suppliers](mark-influence.md) adds four dated group affiliations. The [method](mark-methods.md) separates seller names, parents, product mentions and deliveries.

[Air releases and hidden production](air.md) tests which industries share the same observations.

[Environmental registries](registries.md) add facility and industry evidence. [Voting on candidate identities](votes.md) tests the cost of shared errors.

[Address roles and CAGE stability](places.md) compares recipient cities, performance, trademark ownership and registered addresses.

[Entity resolution and supplier removal](network.md) compares name rules against reported identifiers and measures lost subaward links.

This exploratory check asks whether US trademark records can help identify Chinese companies in FY2025 Defense purchasing. First measure what the awards themselves report. Then test how often a strict name rule produces a candidate for independent verification. Keep names private. A match is useful only if a separate identifier or contemporary document can verify the relationship.

See the [correspondence and integrated circuit screen](correspondence.md) for coverage, ambiguity and replay.

## Direct observations

[Prime transactions](../../data/collections/contracts-v1.json) cover 4,490,292 actions. [Reported procurement subawards](../../data/collections/subawards-v1.json) cover 146,094 rows. These are different reporting systems. The [country check](countries.py) counts CN and CHN only, keeping Hong Kong and Macao separate. It scans the original archives because the local projections omit some country fields.

| FY2025 Defense field | China-coded rows | Distinct IDs among those rows | Null country rows overall |
| --- | ---: | ---: | ---: |
| Prime recipient | 0 | 0 awards | 7 |
| Product or service origin | 3,520 | 3,170 awards | 89,709 |
| Prime place of performance | 46 | 36 awards | 89,540 |
| Subaward recipient | 6 | 5 recipient UEIs | 0 |
| Subaward place of performance | 0 | 0 recipient UEIs | 0 |

An award counts if any action matched. A modification can repeat or change a reported country. Origin can describe an item sold by a US distributor. These counts do not measure shipments, value, ownership, compliance or all suppliers at deeper tiers. Null counts cover SQL nulls only. Other non-country codes can also limit coverage.

## Applicant screen

[Trademark cohort](applicants.sql) uses the [November 2026 mirror](../../data/collections/companies.md#trademark-cases). A CN address appears on 3,504,858 owner rows spanning 1,293,295 cases. Among 1,290,395 original applicant rows, 517,114 are classified as individuals and 618,158 as other. Treating every name as a company would badly distort the analysis.

The narrow screen keeps 148,520 original applicant rows with both address and reported nationality coded CN and an explicit [company type](https://huggingface.co/datasets/illeatmyhat/uspto-trademarks/blob/8ebca96fccb92622b2892676620a444ede336f57/lookups/entity_codes.csv) of 03, 09, 10, 11 or 16. This knowingly misses companies recorded as other. [Candidate matching](links.sql) trims whitespace, uppercases names and requires six or more characters. Compare against active CN-jurisdiction entities in [GLEIF](../../data/collections/companies.md#legal-entities) using legal name and the first alternate and transliterated names. Compare independently with reported prime and subrecipient names.

Of 103,601 distinct applicant names, 116 matched exactly one LEI, three matched multiple LEIs and none matched either Defense name list. That low yield also reflects registry coverage, the subset of names retained and differences in script or transliteration.

A [second pass](sensitivity.sql) drops ASCII punctuation and whitespace from the same names and keeps keys of at least six characters. The 103,575 remaining names collapse to 99,297 keys. Of these, 3,881 merge multiple applicant names. There are 367 keys with one candidate LEI and five with several. One key matches a prime name and one matches a subrecipient name. Exactly one key matches both a single LEI and at least one of those Defense lists. This still falls short of verifying identity. It is unsafe to add the two counts or assume that either match explains the six country-coded subawards.

These late-2026 snapshots can miss prior names and include firms formed after FY2025. An exact string can refer to unrelated entities. A missing match cannot exclude an indirect relationship. Before estimating coverage, test against a separately verified set of legal entities using dated registration authority and registry identifiers, including matched and unmatched names. Preserve reporting exceptions and distinguish accounting consolidation from ownership.

## Replay

From the repository root, with the four private collections restored and built, run the SQL first. The Python scan additionally needs the two original procurement ZIPs and temporary disk space for one expanded CSV. It prints total rows, matched rows, null country rows, distinct matched IDs and matched rows with a null ID. The last count is zero throughout.

```sh
just collections sql --collection trademarks-v1 < research/company-evidence/applicants.sql
just collections sql --collection trademarks-v1 --attach registry=gleif-v1 \
  --attach primes=contracts-v1 --attach reported=subawards-v1 < research/company-evidence/links.sql
just collections sql --collection trademarks-v1 --attach registry=gleif-v1 \
  --attach primes=contracts-v1 --attach reported=subawards-v1 < research/company-evidence/sensitivity.sql
PYTHONPATH=. uv run --locked python research/company-evidence/countries.py .local/collections
```
