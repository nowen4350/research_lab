# Company and trademark evidence

Use the [coverage check](../../research/company-evidence/) before interpreting a name match. Restore a pinned release into the private cache once. Skip restore if the ZIPs are present. Build on a disk with several GB of temporary space. The largest GLEIF member expands to 5.15 GB.

```sh
for group in trademarks-v1 gleif-v1; do
  just collections restore --collection "$group"
  just collections build --collection "$group"
done
```

## Trademark cases

[Snapshot](trademarks-v1.json) from [Punleuk Oum's Parquet mirror](https://huggingface.co/datasets/illeatmyhat/uspto-trademarks/tree/8ebca96fccb92622b2892676620a444ede336f57) of the USPTO annual application XML and daily updates through November 30, 2026. This is a third-party conversion. The [official research dataset](https://www.uspto.gov/ip-policy/economic-research/research-datasets/trademark-case-files-dataset) has a different cutoff.

The repository at the pinned revision contains four overlapping files. A wildcard scan of case files gives 26,961,389 rows. The [allowlist](trademark-parts.json) keeps case file 0, owner files 0–1, statement files 0–3 and all other Parquet tables. The excluded files stop in August or September. The [reader](trademarks.py) checks SHA-256, row counts for all 13 tables against the publisher's profile and case serial uniqueness. These checks establish internal consistency. They cannot independently establish completeness against USPTO.

Four ZIPs store the 19 Zstandard-compressed Parquet files without recompressing them. The DuckDB projection includes cases, owner records, name changes, classifications, international classes, foreign applications and statement text. It aggregates 254,311,182 events by year and code. Correspondent details, US classes, design codes, prior marks and Madrid records remain archive-only. Use serial number for case joins and the class sequence where relevant. Aggregate one-to-many tables before joining them.

The owner table includes successive roles. Code 10 denotes original applicant. Keep address, reported nationality, legal entity type and time separate. Owner name changes cannot substitute for the [assignment transaction dataset](https://www.uspto.gov/ip-policy/economic-research/research-datasets/trademark-assignment-dataset), which is outside this release.

## Legal entities

[GLEIF snapshot](gleif-v1.json) from the [Golden Copy service](https://www.gleif.org/en/lei-data/gleif-golden-copy/download-the-golden-copy), December 21, 2026 at 16:00. Each CSV stays in its original ZIP. The [reader](gleif.py) validates the three provider row counts.

- `lei2` contains 3,535,322 entity records. The projection includes legal name, first alternate and transliterated names, jurisdiction, legal and headquarters countries, registration authority and local registration identifier. Treat the authority and local identifier as a pair.
- `rr` contains 495,890 relationship records. Inspect node ID types, relationship type and status before traversing. Accounting consolidation is distinct from ultimate beneficial ownership. Additional relationship types include fund relationships.
- `repex` contains 6,563,551 reporting exceptions. Check the exception category and reason before interpreting an absent parent.

These sources describe different populations and dates. Many firms lack a Legal Entity Identifier. To update, inspect the [current manifest](https://goldencopy.gleif.org/api/v2/golden-copies/publishes/latest) or a new mirror commit and create a new edition with explicit counts and checksums. Refresh of either v1 definition targets the pinned vintage.
