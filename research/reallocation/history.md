# Did 2025 look different from other years?

**The unusual feature was the breadth of declines from China.** Among highly exposed lines the large-decline rate reached an eleven-window high for both items and kilograms. After a large decline, failure to replace half the gap was less frequent in 2025 than in eight of the previous ten comparisons. The overall share with both problems was second highest, behind 2023.

This was a follow-up after seeing [the five 2025 predictions](README.md). [10b93aa](https://github.com/nowen4350/research_lab/commit/10b93aa4f8b2ca91ddb6840c192ffd8fe1913fed) specified the [rolling and other-origin comparisons](history-plan.md) before collecting 2013–22. The study already had the 2023–25 files. The matched product and concentration diagnostics are exploratory. The [Census archive](https://www.census.gov/foreign-trade/data/IMDB.html) covers earlier tariff changes, pandemic disruption and recovery. This is a benchmark of observed volatility. No year is assumed undisturbed.

## Annual comparisons

Roll the [same executable screen](offset_rules.py) forward using two prior May–July windows and the same exclusions. A large decline is a drop of at least 30% in Chinese receipts. A miss means outside gains fall short of half of the quantity lost. A persistent miss leaves at least half the total May–July deficit in the full-year comparison. The rolling procedure scored **100,009 of 101,966 product-year observations** across all exposure groups. A product can appear repeatedly.

Each pair below is **items / kg**. The middle comparison conditions on a large decline. The other percentages use all matched highly exposed lines. Each product has weight one in its unit. A line with a given unit code can be a very different size from another.

| Year | Matched high lines | Large decline % | Miss given decline % | Both % | Both with persistence % |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2015 | 1,738 / 1,776 | 21.5 / 30.7 | 79.9 / 72.5 | 17.1 / 22.3 | 12.9 / 16.8 |
| 2016 | 1,736 / 1,788 | 25.7 / 35.2 | 83.6 / 74.9 | 21.5 / 26.3 | 18.2 / 20.3 |
| 2017 | 1,652 / 1,696 | 21.5 / 26.4 | 75.0 / 69.4 | 16.2 / 18.3 | 13.1 / 12.4 |
| 2018 | 1,649 / 1,726 | 20.4 / 28.3 | 79.8 / 70.8 | 16.3 / 20.0 | 12.4 / 14.3 |
| 2019 | 1,813 / 1,860 | 35.9 / 46.6 | 78.9 / 71.9 | 28.3 / 33.5 | 24.9 / 29.9 |
| 2020 | 1,671 / 1,589 | 39.7 / 42.5 | 86.9 / 81.5 | 34.5 / 34.6 | 28.8 / 27.7 |
| 2021 | 1,887 / 1,694 | 21.2 / 33.1 | 62.8 / 58.5 | 13.3 / 19.4 | 8.7 / 12.6 |
| 2022 | 1,889 / 1,584 | 25.7 / 31.9 | 73.9 / 70.3 | 19.0 / 22.4 | 15.7 / 17.0 |
| 2023 | 1,948 / 1,594 | 46.4 / 48.1 | 86.6 / 83.1 | 40.2 / 40.0 | 37.0 / 36.4 |
| 2024 | 1,961 / 1,699 | 22.6 / 26.6 | 78.8 / 67.9 | 17.8 / 18.1 | 13.7 / 12.9 |
| 2025 | 2,012 / 1,758 | 53.5 / 52.3 | 74.4 / 69.2 | 39.8 / 36.2 | 33.4 / 27.6 |

The earlier median conditional miss rates were 79.34% and 71.35%. For the joint event the medians were 18.40% and 22.35%. A large conditional miss rate by itself would have been a poor indicator of an exceptional year. The original half-offset and annual persistence cutoffs passed all ten earlier comparisons. The forecast improvement and 55% heading cutoffs failed all ten. The nominal value test passed five of ten. No earlier decision was a new held-out prediction.

### Why the overall share changed

Let x be the fraction with a large decline in the first year, y in the next. Let f and g be the corresponding conditional miss rates. The difference in their products is

```text
y g − x f = (y − x)(f + g)/2 + (g − f)(x + y)/2
```

This identity divides the interaction equally. It assigns no cause to either term.

| Change from 2024 to 2025 in percentage points | All-line joint rate | Decline frequency term | Conditional miss term |
| --- | ---: | ---: | ---: |
| Items | +22.01 | +23.69 | −1.68 |
| Kilograms | +18.11 | +17.60 | +0.51 |

### Missing products and coverage

First treat every missing high line in 2025 as having no large decline. Treat every earlier missing high line as having one. The lower bound in 2025 is still 53.19% against a previous upper bound of 46.65% for items and 51.95% against 48.34% for kg. This bound protects against the observed unmatched targets, including 108 item and 91 kg lines in 2017 and 116 and 81 in 2022. It cannot fill products never eligible for the frame.

Giving the same disadvantage to 2025 on the joint event leaves nine of ten earlier years below it in each unit. Only 2023 exceeds the new rate on observed products. Assigning all missing joint cases in favor of 2025 could reverse that single comparison for items (40.20% versus 40.01%). The kg ranking holds even then (36.57% versus 39.79%).

### Same products across years

Restrict each pair of windows to products that matched by code, short description and first quantity unit and were highly exposed in both base years. Each earlier year now has its own matched subset of 2025. The large-decline rate remains higher for 2025 in all ten comparisons in both units. The joint rate is higher in all ten item comparisons and nine of ten kg comparisons.

| Joint event on shared exposures | Shared lines | Earlier year | 2025 | Difference |
| --- | ---: | ---: | ---: | ---: |
| 2023, items | 1,593 | 38.23% | 39.30% | +1.07 points |
| 2023, kg | 1,238 | 36.03% | 34.25% | −1.78 points |
| 2024, items | 1,720 | 14.01% | 40.70% | +26.69 points |
| 2024, kg | 1,384 | 14.23% | 36.05% | +21.82 points |

The 2023 item comparison reverses on shared products. Of 1,593, 228 had the joint event in both years, 381 only in 2023, 398 only in 2025 and 586 in neither. The change comes from just 17 more lines crossing in one direction than the other. Requiring continued exposure can exclude the products that switched away from China most successfully. This is a check on the composition of the screen. It does not identify what the same firms would have done in a different policy environment.

## Other-origin comparison

A second benchmark takes the largest base-year origin in each low-China product. It must account for at least one quarter of its product's quantity. Break ties by the smaller Census code. Measure the same joint event relative to that origin. Match on heading, unit and focal-origin share bands of 25–50%, 50–75% and 75–100% with shared boundaries assigned to the higher band. Give controls the same total weight as the exposed products in each matched cell.

| 2025 | Matched high / all high | Controls used / eligible | High rate | Weighted control rate | Gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Items | 1,015 / 2,012 | 455 / 701 | 39.51% | 35.31% | +4.20 points |
| Kilograms | 995 / 1,758 | 1,531 / 3,559 | 36.78% | 28.03% | +8.75 points |

The positive gaps are the largest in these eleven windows. In 2024 the differences ran the other way, −12.55 and −9.20 points. Controls can face different shocks, product changes and earlier orders. Some may depend on Chinese inputs. This calculation also differs from the original heading test of median retention. It examines a joint event for a focal origin and weights by exposed products.

## What the comparison can establish

[FailureRate](../../proofs/ResearchLab/Economics/FailureRate.lean) proves the product identity with a positive number of declines, the symmetric change formula, the conditional reversal criterion and the sharp missing-observation comparison. [Studies.Reallocation](../../proofs/Studies/Reallocation.lean) applies `adverse`, `widest`, `adverseJoint`, `earlier_joint` and `conditional_rank` to product counts. [CheckReallocation](../../proofs/CheckReallocation.lean) reads all eleven windows from [the record](historical.json). The [full replay](README.md#replay) rebuilds the quantities, earlier prediction digests, eligibility and controls.

The half-gap measure gives no evidence of an unusually high failure rate once we condition on a large decline. It cannot measure supplier capacity at unchanged demand. Scarcity, weaker orders, lower inventory targets or movement into a different classification could all reduce receipts. A discriminating test needs the original bill of materials, orders, withdrawals from stock and accepted substitutes by date.
