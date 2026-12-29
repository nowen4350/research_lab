# How local was the apparent replacement?

**At most 9.61% of the Chinese losses coincide with gains from other origins in the same tariff code, customs district and month.** This is an accounting test on [the later vintage](steel_balance_vintages.md#same-trade-question-in-another-vintage). At the original level of product grouping that vintage gives 49.51% against [48.48% in the monthly finals](trade_forecast.md#what-the-imports-can-tell-us). The new test keeps the same 11 offset months and the same later denominator of 238,667,194 kg. Most of the broad match needs some flexibility. Tinplate in particular can recover its whole broad match at the same ten digits **if crossing district boundaries is free**.

I chose geography after looking at the [orders in Milwaukee](steel_balance_milwaukee.md) and [other proposed routes](steel_balance_routes.md). There is no claim of prediction. A buyer can unload, clear, warehouse and consume steel in different places. Even within a single code and district the metal may have the wrong grade or owner. The bounds below restrict one way of explaining the **trade statistic**. They give no lower or upper bound on the fraction of users served.

## One denominator

For each AISI type, product group and calendar month, compare with a year earlier. Within that cell, let `L` be China's net decline if positive, `G` the positive net gain by everyone else together, and `M = min(L,G)`. Use zero for either absent sign. The original rule sums M and divides by summed L, including losses with no offset.

Within each cell disaggregate by HTSUS ten digits and customs district. Let `a[i]` be a positive Chinese decline and `b[i]` a positive other-origin gain in subdivision i, zero otherwise. Their gross sums can exceed L and G because other locations or codes move in the opposite direction. Choose which gross quantities survive those cancellations, subject to the net totals. For the most generous match keep co-located pairs first. The ceiling is

```
min(M, sum over i of min(a[i], b[i]))
```

It is attainable in this accounting. Keep pairs until reaching the smaller of M and the available pairs. Fill any remaining net quantity from the remaining gross quantities on that side. Discarding a gain at one location to cover a decline elsewhere is free in this exercise. Only the pairs credited to replacement have to respect the stated match.

| Constraint on the pairs | All steel, maximum kg | % of net Chinese loss | Both can coatings, maximum kg |
| --- | ---: | ---: | ---: |
| Original broad group | 118,160,831 | 49.51 | 41,458,630 |
| Same six digits | 114,985,807 | 48.18 | 41,458,630 |
| Same ten digits or same district | 106,248,224 | 44.52 | 41,458,630 |
| Same ten digits | 88,988,919 | 37.29 | 38,346,213 |
| Same district | 57,278,907 | 24.00 | 9,921,115 |
| Same six digits and district | 42,654,046 | 17.87 | 9,860,710 |
| Same ten digits and district | **22,929,079** | **9.61** | **6,746,342** |

Every row retains month and broad group. The two-coating denominator is 62,242,643 kg. Each row is a separate maximum. Among 222 group-months with a positive broad match, 90 have zero at the finest level and only 32 retain their entire match. None of the ten can-coating cases retains it all. The total match for carbon tinplate alone falls from 32.10 million to 5.80 million kg. All 32.10 million can coincide at ten digits with unrestricted routing.

**How much flexibility?** Allowing any district within each ten-digit code adds 66,059,840 kg of potential match. Pair locally first and match residuals across districts. This achieves both nested ceilings at once. If a pair may keep either code or district, build a flow network. Each loss has one capacity, with two outlets to its code and its district. Each gain can draw via either of its own two links but has one shared capacity. Cap total credit at M. Check the flow against a cut. Simply adding the two separate maxima overcounts. At least **11,912,607 kg** of the broad match would require changing *both* code and district under these rules. None of that minimum comes from the can coatings.

## What can reverse the comparison?

* **Less generous cancellation.** Net signed changes within each ten-digit code nationally before pairing, still capping the sum in the broad group at M. The ceiling drops from 37.29% to **29.74%**. Net within each district first and the corresponding share is 19.46% instead of 24.00%. These alternatives can remove pairs retained by the first method.
* **Adverse netting at full detail.** For each possible allocation of the two net totals, credit every local pair possible. Minimize that local overlap over allocations. The minimum is **4,164,577 kg** (1.74% rounded to two decimals), against 22,929,079 at the maximum. If x and y survive the cancellations, the sum of their pairwise minima is the minimum over subsets S of x on S plus y outside S. Interchange those two minima. For each S first cancel the Chinese side on S and the other side outside S. The [program](steel_balance_districts.py) keeps nondominated pairs of sums while building S. This floor assumes every surviving local pair counts, regardless of actual use.
* **Change the denominator.** Apply the original arithmetic independently at ten digits by district, even where the broad group has no net Chinese loss or no net gain elsewhere. This gives 44,193,716 / 370,512,527 = **11.93%**. In the other 71 months the same fine ratio is **12.75%**. With the common broad denominator method the 71 months give 6.71% against 9.61%. The ranking reverses. This is evidence against treating the eleven months as especially successful at local substitution.
* **Recoding and concentration.** July 2021 splits 7210500000. Omit all year-over-year comparisons crossing that change, July 2021–June 2022, and the finest ceiling is still 9.17%. Matching six digits can bridge some administrative changes, at the cost of pooling real differences. Leave out any one of the 11 months and the ten-digit district ceiling ranges from 8.05 to 10.13%. These are sensitivity ranges.

## Controls on the calculation

Nine further [Census reports](https://usatradeonline.census.gov/home) use the [same selections](steel_balance_inputs.json) as the later nationwide extract, replacing all districts combined with 44 separate districts. All 405,328 monthly and 87,019 annual fields add to their 83,158 monthly and 9,685 annual national counterparts. Annual district fields agree with monthly sums including January–October 2026. Check every result page, country, district, tariff code, unit, rate and subcode. Missing combinations contribute zero reported weight. [Geographic combinations and suppression](https://www.census.gov/foreign-trade/guide/sec2.html) can affect this comparison.

An independent SQL recount starts from the locked JSON, uses the same code map, shifts previous dates forward and recovers all 11 months, net losses, broad match and finest ceiling for steel and the finest ceiling for the coatings. The [tests](test_steel_balance_districts.py) check 11,664 net allocation problems by exhaustive assignment and 6,561 alternative routing problems by independent matching. See `later_census/codes_and_revisions/location_check_kg` in [aggregate results](steel_balance_results.json) and the [offline replay](steel_balance.md#evidence-and-replay).
