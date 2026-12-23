# What did China and the United States physically produce?

**The largest gap in the copper comparison comes after mining.** China produced 1.75 times the US mine tonnage and 13.46 times the refinery tonnage in 2024. A separate goods check found that re-exports accounted for 88% of the increase in US exports of revolving excavators and related shovels between 2020 and 2024.

This exploratory check revisits the [dollar comparison](../export-entry/breadth.md). Nominal thresholds can move with prices. Changing to physical units still leaves questions of origin, product mix and the amount made for domestic customers.

## Production by stage

[USGS Mineral Commodity Summaries 2026](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release) reports these 2024 quantities in its world tables. We selected large construction inputs and two stages of the same metal. All figures below are millions of metric tonnes, preserving source rounding.

| Output | China | US | China / US |
|---|---:|---:|---:|
| Copper mined | 1.84 | 1.05 | 1.75 |
| Copper refined | 12.4 | 0.921 | 13.46 |
| Raw steel | 1,010 | 79.5 | 12.70 |
| Primary aluminum smelted | 44 | 0.676 | 65.09 |
| Cement | 1,800 | 85 | 21.18 |

These measure production within each economy. Imported feedstock can support domestic processing. The copper observations do not trace the same ore. Adding successive stages would count some metal twice. None of these quantities measures unused capacity or the ability to make a particular finished part.

## How much passed through?

[UN Comtrade](https://comtradeplus.un.org/en/reference-tables?table=flow) reports total exports X, domestic exports DX and re-exports RX for the US in these records. Under [US Census definitions](https://www.census.gov/foreign-trade/reference/definitions/index.html), re-exports leave in substantially the same condition. Domestic exports can include further processing of imported goods. A domestic export is neither a count of wholly local components nor a measure of local value added.

| Selected US product | Gross units 2024 | Domestic | Re-exported | Re-export share |
|---|---:|---:|---:|---:|
| Front-end shovel loaders 842951 | 37,101 | 29,622 | 7,479 | 20.16% |
| Revolving shovels, excavators and loaders 842952 | 12,683 | 6,524 | 6,159 | 48.56% |
| Metal machining centers 845710 | 9,711 | 7,411 | 2,300 | 23.68% |
| Static converters 850440 | 46,749,026 | 14,018,241 | 32,730,785 | 70.01% |

For 842952, US exports grew from 8,531 to 12,683. Of the 4,152 additional units, 3,666 were re-exports and 486 domestic. For machining centers, domestic shipments rose from 3,695 to 7,411. The correction varies by product.

The starting year matters. Revolving equipment exports peaked at 20,429 units in 2022. Starting in 2021 instead of 2020 changes the gross movement through 2024 to a decline of 583. A second product shows why the split matters even for the **direction** of growth.

| Change from 2021 to 2024, US units | Gross | Domestic | Re-exports |
|---|---:|---:|---:|
| Front-end loaders | +2,045 | **−1,753** | +3,798 |
| Revolving shovels, excavators and loaders | −583 | −2,307 | +1,724 |
| Metal machining centers | +1,890 | +1,484 | +406 |

US front-end loader exports grew while US domestic exports fell. Domestic sales could have absorbed more production, so we cannot infer a fall in plant output.

## Comparing like flows

We queried world destinations for both reporters, 2020–24, covering ten selected six-digit categories in chapters 84 and 85. They include the four above, jet and turboprop parts, centrifugal pumps, ball bearings, multiphase AC motors above 75 kW, wind generating sets and large liquid dielectric transformers. We used the reported HS revisions H5 then H6 from 2022. This pilot matches codes and does not reconstruct the earlier HS92 universe. The sample favors equipment, is small and was inspected before choosing examples.

- The 2024 chapter totals gave no usable weights. Across the 50 product-years, **zero** had positive gross net weights free of estimation flags for both countries. We exclude flagged, missing and zero values. Treating absent weights as zero production would mislead.
- We retain positive whole item counts (unit 5) without the quantity estimate flag. In 45 US product-years all three flows passed and summed exactly. Only 21 had a comparable Chinese gross count. China exported more items in all 21 pairs. For example, 2024 front-end loaders totaled 127,226 versus 37,101. Only the centrifugal pump code had pairs in every year.
- China supplied only gross exports in this extract. We compare gross against gross and show the US split separately. Missing Chinese re-export counts remain unknown. Counts within a product code can still mix different sizes, power ratings and qualities.

The next test is matching factory output in rated units to origin-specific shipments for the same product and year. For transformers use delivered MVA by voltage class. Preserve domestic sales, component imports and plant lead times separately. No national ranking of gains from cheaper software follows from this pilot.

## Replay

Start with `just verify-physical` to reconcile the [published counts](physical.json). Each trade row contains Chinese gross units, US gross, US domestic, US re-exports and the US re-export percentage, in order. Null means excluded or missing. Run `just verify-physical-data .local` on PN51 with the [six archived API replies](physical-files.json) under `.local/physical` and [minerals-v1](../../data/collections/minerals-v1.json) under `.local/source-cache`. The [reader](physical.py) verifies the digests and exact keys. The 2024 six-digit reply includes product descriptions. All trade requests use partner and secondary partner zero, all transport and customs procedures. The public preview returned the requested 40 rows per year plus eight chapter rows in a separate diagnostic.

Checked December 23, 2026. A local arXiv abstract search on `reading-04566c8439fd6f69` for `"re-exports" "trade"` with limit five returned zero results. This is limited coverage. The quantities come from the official series.
