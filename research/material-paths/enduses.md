# Which historical mineral uses can we trace to a 2017 industry?

Run [the comparison](enduses.sql) against two cached collections.

```sh
just collections sql --collection enduses-v1 --attach prod=production-v1 < research/material-paths/enduses.sql
```

To rebuild, run `just collections restore --collection NAME` then `just collections build --collection NAME` for [enduses-v1](../../data/collections/enduses-v1.json) and [production-v1](../../data/collections/production-v1.json).

The [USGS 2010 crosswalk](https://pubs.usgs.gov/publication/ofr20151163) has 76 commodity sheets after the summary. We preserved 1,910 nonblank rows including notes and headers in source_rows. The 1,071 coded end uses in end_uses yield 1,249 numeric links in industry_links. Join on (sheet, row_no). The mica expression 3314(14-92) remains unresolved. A quantity or percentage belongs to the original row. Parent totals, varying denominators and several codes on one row make sums across links unsafe.

After deduplicating by sheet and code, 347 of 678 pairs carry six digits. Of those, 253 occur in the Census 2017 list and 245 reach one BEA industry. The remaining 94 six-digit pairs need review. Of the 331 shorter pairs, 325 expand to multiple Census industries. The query counts distinct BEA candidates separately because some codes lack a mapping. Even an exact numeric match can change meaning between editions. Check [Census concordances](https://www.census.gov/naics/concordances/concordances.html) and the use description before carrying a link forward.

For a separate time check, [yearbook-v1](../../data/collections/yearbook-v1.json) preserves three [USGS series](https://doi.org/10.5066/P14BRF29) as text. Production covers 45 commodity labels during 2017–23, consumption 29 during 2020–23 and capacity 12 during 2021–23. Coverage varies. Keep commodity form, country groups, source, flags and units together. These observations cannot allocate a historical use across individual buyers.

### How many missing codes might be revisions?

In a separate exploratory check, I took the 94 unmatched pairs and followed each possible starting edition (2002, 2007 or 2012) forward through successive Census full concordances. Taking the union of distinct 2017 destinations per pair left 86 with one candidate, two with multiple candidates and six without one. The workbook cites older classifications. A single candidate still needs the historical industry description checked. These candidates stay out of the exact count.

The three files under [Census concordances](https://www.census.gov/naics/concordances/concordances.html) contain the old code in column A and the successor in C, starting at row 4. The [revision lock](../../data/collections/naics-revisions-v1.json) preserves all 3,453 concordance rows. Replay the [candidate counts](revisions.sql) with the two caches above and naics-revisions-v1.

```sh
just collections sql --collection enduses-v1 --attach prod=production-v1 --attach rev=naics-revisions-v1 < research/material-paths/revisions.sql
```

| File | SHA-256 |
| --- | --- |
| 2002_to_2007_NAICS.xls | a4b00b2195e318420962ba52b77f3c3122e83d893a9f804e820c151847ec85b1 |
| 2007_to_2012_NAICS.xls | 302b8abcd78881f1ea5aa4c6c9104811bf8fa10d57b48d492939de5cacc8cfc5 |
| 2012_to_2017_NAICS.xlsx | 17f463f7e8385df1cc762fadf0dd5c25910aa27034ca96275a906608399188f5 |
