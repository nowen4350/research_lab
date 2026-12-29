# What changes when the steel releases are revised?

**The result is still about half. The products, dates and size of the stock problem move.** A later Census extract matches 49.51% of Chinese losses within the same steel type, product and month. The [original](trade_forecast.md#what-the-imports-can-tell-us) matched 48.48%. Other origins now cover two thirds of the losses in the two can-steel groups. Even so, adding US mill shipments and allowing exports to vary still leaves four or five declines in fresh tinplate supply among nine fully offset months with mill data.

This is a retrospective stress test of [the can study](steel_balance.md). I knew the outcome of both the original screen and the initial mill comparisons before choosing this check. It does not change the old forecast or give a new one. Results come from the [later_census, containers and processed_tomato_equivalent_tons sections](steel_balance_results.json).

## Same trade question in another vintage

The first column uses archived FT900A monthly finals, the second the [Census USA Trade Online](https://usatradeonline.census.gov/home) reports retrieved on December 29, 2026 UTC. [Annual revisions](https://www.census.gov/foreign-trade/guide/revisions.html) can correct or relocate transactions. The releases are related. Agreement checks the accounting and supplies no independent replication of Census measurement.

| Comparison | Monthly finals | Later extract |
| --- | ---: | ---: |
| China down and all origins flat or up | 11 of 82 | Same 11 |
| Gross losses in those months, kg | 223,299,038 | 238,667,194 |
| Matched in same cell, kg | 108,247,989 | 118,160,831 |
| Match | 48.48% | 49.51% |
| Match outside the two coatings | 74,831,391 / 156,096,253 | 76,702,201 / 176,424,551 |
| C29 and C29A match | 33,416,598 / 67,202,785 | 41,458,630 / 62,242,643 |
| Match with all 82 months included | 26.81% | 27.77% |
| Drop any one of the 11 months | 44.85–51.41% | 45.70–53.32% |

[Requiring the same ten-digit code and customs district](steel_balance_districts.md) cuts the later 49.51% to at most 9.61% of those same losses. Allowing routing across districts can explain much of the difference.

The same rule pays the smaller of a positive net gain from other origins and a Chinese loss in each cell. Dropping one month pushes the result above half three times in the first vintage and five in the second. This measures sensitivity to individual months. The eleven overlap in economic conditions. There is no sampling interval.

* Updating **only** the two coatings would give **53.26%**. Adding the rest brings it back below 50%. The largest unmatched cell changes from carbon tinplate to alloy oil country goods. The new leading three are A19, C29 and C23, with 11.55, 11.41 and 11.35 million kg unmatched. The choice of cans used the original ranking.
* China changes in eight of 94 C29 observations and 22 of 94 C29A observations. For [USITC 5492 D-2](https://www.usitc.gov/publications/701_731/pub5492.pdf#page=392), first-half 2022 falls from 113,826,309 kg in the monthly finals to 103,018,705. That rounds to the Commission's **113,559 short tons**. But for first-half 2023 this substitution **creates** a 12,937 short ton discrepancy where the older figures agreed to a ton. Of the five comparisons in the table, four later totals agree to within one ton. There is no common exact vintage here.
* In 2021, the full set totals 29.601 billion kg in the monthly finals, 28.502 billion in the later extract and 28.577 billion in the [June 2023 Commerce workbook](https://www.trade.gov/sites/default/files/2023-06/SIMA%20Monthly%20Long.xlsx), Census rows. I cannot assign the individual revisions to late filings, real movement between months or changes of classification.

## What stayed in the US

Use imports for consumption and US shipments for C29 only. Keep the [same AISI series and reporting break](steel_balance.md#matching-months-to-us-shipments) and use the later **monthly** Census exports for both versions of imports. Net subtracts the full export change. A second calculation subtracts only foreign exports in case shipments already exclude US-origin exports. For the range, each month may have any export overlap from zero to total exports. Allow the same shipment rounding as before. Timing, product scope and unduplicated measurement remain assumptions.

| Later year-over-year change, metric tons | China | Total imports | Plus mill shipments | Full net | Range |
| --- | ---: | ---: | ---: | ---: | ---: |
| June 2021 | −4,605 | +11,844 | −15,356 | −16,900 | −23,282 to −8,974 |
| May 2022 | −12,892 | −282 | +3,118 | −206 | −7,763 to +10,675 |
| February 2024 | −1,040 | +518 | −17,182 | −15,687 | −24,500 to −8,369 |
| April 2024 | +6 | +10,515 | −11,185 | −9,591 | −17,809 to −2,967 |

The intersection with the 11 offsets still has two measurable C29 offsets. June 2021 survives. **February 2024 replaces April**, where the Chinese sign reverses. The full panel also loses a February 2022 offset. June 2025 is still beyond reported mill shipments. The June 2021 net range over six months spans both signs. At twelve months it is positive throughout (+159,953 to +352,348 tons). For February 2024 even twelve months gives −603,903 to −392,994. May 2022 shows how subtracting exports alone can reverse a small gross gain. Nothing here measures when an order arrived.

| Later imports, paired months | Months | Gross declines | Full net declines | Feasible declines |
| --- | ---: | ---: | ---: | ---: |
| All | 52 | 27 | 28 | 25–36 |
| China down, total flat or up | 9 | 4 | 4 | 4–5 |
| China down, total down | 22 | 17 | 18 | 15–20 |
| China flat or up | 21 | 6 | 6 | 6–11 |
| Also in original 11, regardless of tinplate signs | 6 | 5 | 6 | 4–6 |

On monthly final imports, full net also changes the sign once in 52. Gross declines number 29, full net 30, feasible 25–35. The 10 offsets in that vintage have five gross declines and four to six feasible ones.

**One observation per date.** For a month with combined flow `s`, rounding allowance `r` and exports `x`, retained flow ranges from `s − r − x` to `s + r`. Consecutive annual comparisons can share a level. To find joint extremes, split by calendar month. For each count, carry the smallest and largest attainable last levels. If they are `a,b` and the next range is `L,H`, a fall permits `L` to `min(H,b−1)` in integral kg. A nonfall permits `max(L,a)` to `H`. Discard empty intervals. A feasible predecessor at the appropriate extreme suffices. Merge equal counts, adding a fall only on selected comparisons. Sum extrema across calendar months. [Tests](test_steel_balance_census.py) compare all 5,000 small interval and mask combinations with direct enumeration. Bounds in different rows need not be attained together.

## Earlier discrepancies

* **2015.** The two months missing from the old detail ZIPs, September and October, account for a 14,830,087 kg Chinese loss in the new series, both coatings. The other ten give a gain of 1,182,234. The full change is −13,647,853. Excluding Japan, world imports rose 69,292,033 kg. This reverses the direction suggested by reading the ten paired months as a year.
* **2018.** The later Korean C29 consumption total is 54,740,683 kg, **8,410 below** the [nominal limit](steel_balance.md#did-the-national-flows-agree). The old final ZIPs overshoot it by 4,021,798. General imports give 54,319,573, within 37 kg of the sum reported for Korea in WITS. C29A consumption imports still exceed the nominal figure by 82,711. No measure here identifies quota charges, exclusions or a violation.
* The later August–December 2018 comparisons now include December. China added 10,925 metric tons of tinplate and Korea lost 27,120. Aggregate imports fell 111,783 and monthly US shipments fell 24,400. Subtracting total export changes leaves **−115,961**. This is a national counterpart to a buyer's search for alternatives. It cannot tell us which rolls were accepted.

## Weirton under the later trade series

Repeat the [uniform loss scenario](steel_balance.md#testing-the-weirton-shutdown), counting **no Chinese imports from May 2024**. Use the later imports for both coatings. Use exogenous observed exports, including in this counterfactual. No further response by buyers, mills or exporters is modeled. The first year ends in April 2025. The last deadline is October 2026. Quantities below are short tons, rounded.

| Export treatment | First-year gain | Pooled opening required in year one | Highest chromium share for year-end coverage | 30-month margin |
| --- | ---: | ---: | ---: | ---: |
| No overlap | 412,665 | 26,978 | 1.4202% | −20,904 |
| Re-exports only | 412,832 | 26,878 | 1.4149% | −22,931 |
| All exports | 462,832 | 22,646 | 1.3619% | +129,421 |
| All post-idling, none in reference | 349,758 | 49,316 | 0.5969% | −154,064 |
| All in reference, none post-idling | 525,740 | 7,221 | 2.1852% | +262,580 |

Each repeated reference month uses one export number. The last two rows attain the extremes simultaneously at each cumulative deadline. **Even the lowest first-year gain exceeds 300,000**. Even the most favorable path requires opening stock and fails to cover the year-end losses if more than about 2.19% were chromium and the two coatings cannot substitute. The 30-month pooled sign is unidentified. The full export option assumes the decline in exports frees material for US customers, even if the export decline was itself caused by idling. Holding every export commitment to its observed path without China could be infeasible. Actual lost volumes, mix, inventory, demand and replacement deliveries remain unknown.

## A second boundary at the can

A US packer can import finished containers. Count them separately from steel. [Schedule B 7310.21.0000](https://www.census.gov/foreign-trade/schedules/b/2024/c73.pdf#page=6) covers iron or steel cans under 50 liters closed by soldering or crimping, in individual units. The import query takes the whole 731021 heading for these cans. [Ordinary packaging entered with its contents](https://www.usitc.gov/publications/docs/hts/General%20Notes.pdf#page=1) normally follows the contents. The heading includes nonfood cans and misses other packaging. The [CMI food series](https://www.cancentral.com/wp-content/uploads/CMI-Food-History-for-CC-1970-2025.pdf) counts food and pet-food cans. It is neither a census of steel weights nor a pack schedule.

Give trade every chance to explain a decline. In each year start from covered domestic shipments `C`, add anything from zero to **all** consumption imports of these cans and subtract zero to **all** exports, to the extent already counted. At the low end, assume exports came from covered supply. At the high end, add every import without an export deduction. Allow either the printed total ±0.5 million or the human plus pet sum ±1 million. In 2025 the two differ by seven million. If coverage is at least `p`, the range is `C_low − exports` to `C_high / p + imports`. This assumes the relevant trade corrections are bounded by that heading and that production for unreported uses does not enter. Other packaging, warehouse movements or imported filled food could move a broader measure outside it.

| Change in fresh can supply, billion units | Reported panel | If coverage is at least 98% |
| --- | ---: | ---: |
| 2015 versus 2014 | −0.283 to +0.122 | −0.838 to +0.675 |
| 2020 versus 2019 | +1.631 to +4.337 | +1.112 to +4.917 |
| 2022 versus 2021 | −3.916 to −1.003 | −4.502 to −0.467 |
| 2023 versus 2022 | −3.097 to −0.753 | −3.633 to −0.256 |
| 2023 versus 2021 | −5.724 to −3.045 | −6.311 to −2.547 |
| 2025 versus 2024 | −0.167 to +2.272 | −0.651 to +2.774 |

[CMI's 98% statement](https://www.cancentral.com/canresources/statistics/) concerns metal-can manufacturing overall. Extending it to each year's food cans is an assumption. Of eleven annual changes only 2022 and 2023 remain unambiguously down under that extension, and only 2020 is unambiguously up. If the lowest feasible 2021 flow was all used and needed again in both following years, annual deadlines require opening stock of at least **3.013 billion cans** even at the two later upper limits. A common 5.451% reduction in that requirement permits zero. That is a test of constant use. There is no observed stock balance or reason to require that use.

**A real origin change.** In 2025 imports rose 271.2 million cans. China fell 8.5 million, Mexico rose 277.9 million, with gains in 11 of 12 months. Excluding the biggest increase still gives Mexico +226.0 million. Count 0025 throughout and join 0050 to [its July 2025 successors 0070 and 0075](https://www.usitc.gov/tariff_affairs/documents/484%28f%29_committee_changes_for_july_1_2025-final.pdf#page=11). The former identifies aerosol use. The latter contributed 284.6 million Mexican cans in 2025 but does not identify a food user. In January–October 2026 versus 2025 Mexican shipments gain 9.4 million. Removing the largest increase now gives **−31.7 million**. Neither a sustained switch nor steel origin follows from the bilateral totals.

## Did a smaller pack leave less to ship?

A separate balance follows stock at US processors. The California League of Food Producers (CLFP) reports voluntary pack and inventory estimates. I selected tomatoes after looking for stock data for several canned foods and seeing the swings. Use the 100% reporting estimates on p. 2 of each issue. Measure **changes in thousands of raw-product-equivalent tons** from one June–May pack year to the next. Disappearance equals pack minus inventory build. It can include exports, losses or other movements.

| Year ending May 31 | Pack | Change in build | Disappearance | Of which, if comparable, all bulk paste | Bulk paste for sale only |
| --- | ---: | ---: | ---: | ---: | ---: |
| [2022](https://www.westconfoods.com/wp-content/uploads/2022/06/CLFP-6.21.22.pdf#page=2) | −547 | +1,099 | −1,646 | — | — |
| [2023](https://www.westconfoods.com/wp-content/uploads/2023/06/FINAL_SOH_All_June-1-2023.pdf#page=2) | −274 | −20 | −254 | +519 | −420 |
| [2024](https://www.onesourcefoodsolutions.com/wp-content/uploads/2024/07/CLFP-Tomato-Stocks-On-Hand-06.01.24.pdf#page=2) | +2,251 | +2,838 | −587 | −536 | +272 |
| [2025](https://www.westconfoods.com/wp-content/uploads/2025/06/Final_SOH_All_June-1-2025.pdf#page=2) | −1,715 | −1,836 | +121 | +375 | −97 |
| [2026](https://www.westconfoods.com/wp-content/uploads/2026/06/Final_SOH_All_June-1-2026.pdf#page=2) | +592 | −312 | +904 | +342 | +582 |

In 2024 the pack jumped 20.4% and disappearance fell. In 2025 the pack fell 12.9% but **less accumulation** protected withdrawals. Stock still rose by 759,000 tons. The comparison was +192,000 through [December 1, 2024](https://www.westconfoods.com/wp-content/uploads/2025/01/Final_SOH-All_December-1-2024.pdf#page=2) and −71,000 over the rest of the year. The [March 2023](https://www.onesourcefoodsolutions.com/wp-content/uploads/2024/06/CLFP-Tomato-Stocks-On-Hand-03.01.23.pdf#page=2) nine-month gain of 264,000 even became an annual decline. The [March 2024](https://www.westconfoods.com/wp-content/uploads/2024/03/Final_SOH_All_March-1-2024.pdf#page=2) decline persisted.

**Why this fails as a proxy for cans.** [Page 3](https://www.westconfoods.com/wp-content/uploads/2025/06/Final_SOH_All_June-1-2025.pdf#page=3) estimates raw paid-for ton equivalents at 99% bulk reporting, grossed to 100%. I verified that each issue carries forward both paste series unchanged and reconstructed disappearance from pack and successive June stocks. The first paste column includes own remanufacture. The second covers sale in drums, bins and bulk, excluding own remanufacture and food-service and retail packages. The columns are nested. They have opposite signs in three of four comparisons. In 2025, subtracting only the second change from the total leaves +218,000. Subtracting all bulk gives **−254,000**. The latter assumes comparable conversion, no duplication from reprocessing and matching coverage. Neither difference isolates cans. The first year lacks a second opening bulk stock in this set.

**Two further challenges.**

* The 2023 cover says just under 3.1 million tons, p. 2 gives 3.140 million, and the 2024 comparison gives 3.053 million. This last change adds 87,000 to the earlier year's disappearance. The 2024 decline is still 500,000 using first figures. Use the two columns in each issue. Annual identities close exactly. Two interim differences are off by 1,000. CLFP describes rounding in pounds but labels the positions in tons and confirms their scale on the cover. Allowing ±500 tons per pack or stock figure moves an annual change by at most 3,000.
* Reporters handled 90.8%, 91.4%, 95.1%, 94% and 92.1% of tonnage. Hold published pack fixed. The December issue also describes a 2017–19 assumption for production outside California. If nonreporters have `k` times the stock per processed ton of reporters, total inventory is `reported stock × (1 + k × (1 − share) / share)`. Use one value at each shared June date. For common `k` of 0, 1 and 2, the 2025 changes are +137,000, +36,185 and −64,630. The sign changes at 1.359. With separate ratios in [0,1], changes can span **−517,397 to +690,582**. The 2024 sign also becomes ambiguous. The 2026 gain remains at least 136,874. This varies inventory alone. It cannot bound the effects of missing pack or changes in the processor population.

**A canner's own constraint.** Pacific Coast Producers [named Silgan and Ball as can suppliers in 2016](https://pacificcoastproducers.com/wp-content/uploads/2016/05/PCPQrterlySpring-2016FINAL.pdf#page=1). In 2021 the Woodland canner reported an organic tomato harvest at [73% of expectation](https://pacificcoastproducers.com/wp-content/uploads/2021/08/080921-PCP-Crop-Report-FINAL.pdf), then [70%](https://pacificcoastproducers.com/wp-content/uploads/2021/08/082321-PCP-Crop-Report-FINAL.pdf) and [70% again](https://pacificcoastproducers.com/wp-content/uploads/2021/09/092021-PCP-Crop-Report-FINAL.pdf). It reported effects on peeling and case output, plus limited availability of San Marzano style products with only 55% of the desired crop despite high processing yield. Repeated completion dates are inconsistent. Use issue dates. Neither supplier shares nor particular steel deliveries in 2021 are established.

Its [first steam peeler](https://pacificcoastproducers.com/wp-content/uploads/2016/05/PCPQrterlySpring-2016FINAL.pdf#page=2) was rated at 60 tons per hour, illustrated as 96,000 fifteen-ounce cans or 14,000 number tens. Suppose those rates scale with crop and the only choice is size. Per planned hour a share `s` of input in the smaller size gives `14,000 + 82,000s` cans. At 70% crop the most possible in that illustration is 67,200. A planned smaller-size share above 64.88% rules out maintaining count. At 55% the threshold is 47.32%. Yields changed, the firm also markets [pouches](https://pacificcoastproducers.com/wp-content/uploads/2020/04/Perfect-Tomato-Pouches.pdf), and peeler capacity is distinct from filling output. These are conditional arithmetic examples, with no conversion into actual cans, line time lost or steel.

## Reconstruction

* [Public report builder](https://www.census.gov/foreign-trade/data/USA_Trade_Online_Reimagined_User_Guide.pdf#page=1), district-level HS trade, all districts. Monthly January 2014 through October 2026 and separate annual reports with January–October for 2026. Quantity 1 in kg for steel and individual units for cans. All subcodes and rate provisions. World and China, with Korea and Japan for the coatings or Canada and Mexico for cans. Keep general imports separate. Exports are world totals split between domestic and foreign. Require the components to add. [Schedule B chapter 72](https://www.census.gov/foreign-trade/schedules/b/2024/c72.pdf#page=10) uses 7210110000, 7210120000, 7212100000 and 7210500000. The chromium import split starts July 2021 in these observations.
* For 154 months the two product panels have 8,173 monthly quantities and 845 annual quantities including the last partial year. The all-steel calculation adds 83,158 monthly and 9,685 annual quantities over 94 months. These panels overlap. Every reported annual cell equals the sum of reported months. Absent partner cells contribute no *reported* weight. To challenge the three absent China coating-months, query all 249 individual partner codes for August 2014, September 2023 and February 2024 and separately for 2014, 2015, 2018 and 2024. All 62 comparisons to world totals close exactly, including the absent February 2024 China tinplate entry.
* [Crosswalk](steel_balance_revisions.py) takes the union of the six [Census AISI files](https://www.census.gov/foreign-trade/reference/steelprodcodes.html) used in the original study. It includes all 758 current and discontinued ten-digit codes on [Commerce's July 3, 2024 list](https://www.trade.gov/steel-products-hts-codes) and adds 7209182510 and 7209182580. Of 491 other kg codes in headings 7206 through 7306 from the Census dictionary, ten appear in annual reports. They lie outside both lists and are excluded. Earlier code coverage is a limitation.
* Each map duplicates 7228308010. Count it once under reinforcing bars as in the Commerce list. Moving it to hot-rolled bars leaves the selected match unchanged but reconciles only two of ten 2026 months. Keep 7302909000 with the used-rails heading under which it appears, labeled 41 in the monthly files. The preferred mapping agrees to a kg with **every one of the 87 type × group cells on both origin sides in all ten 2026 monthly reports**, treating absent cells as zero recorded trade.
* [Report selections](steel_balance_census.py) and [all-steel selections](steel_balance_revisions.py) reconstruct the JSON bodies for the 28 read-only data requests. The [source register](steel_balance_inputs.json) records a request digest for each, the response digest, URL and retrieval time. Use the [offline replay](steel_balance.md#evidence-and-replay) to verify all of them. Do not regenerate this vintage by querying a live site.
