# A short winner list predicts another short list

In two separate periods about 90% of well-observed, concentrated product–industry pairs remained concentrated one year later. But the firms changed in about a quarter of those pairs. And neither the number of offers nor the national number of firms supported a reliable inference of technical scarcity.

This extends the [company evidence](../leverage/companies.md). A useful first screen asks who wins repeatedly. A much harder test asks for a second producer who can supply the required grade, volume and timing while the original source is unavailable. [Removing old agreements](vehicles.md) leaves only 11 and 16 of the concentrated pairs with ten distinct later arrangements. See [the supplier model](backups.md) and [one processor’s disclosures](antimony.md).

## Who was counted

We read 15,845,115 actions across four [Treasury Defense contract files](https://www.usaspending.gov/download_center/award_data_archive). [The two earlier archives](earlier.json) were posted in the December 2026 series. [The later pair](../production-graph/vintages.py) uses the August 2026 series, including incomplete FY2026. We take October through March in **every** fiscal year. Offsets, corrections and reporting lags may differ across archives. We count awards, never weight by dollars, and keep only actions with a positive obligation.

| FY | Archive rows | Actions with both codes in scope | Award and code pairs before checking ID | Invalid or conflicting recipient | Usable offers |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2023 | 4,404,782 | 1,813,099 | 1,806,498 | 2 | 202,240 |
| 2024 | 4,420,868 | 1,825,148 | 1,818,869 | 3 | 212,080 |
| 2025 | 4,489,792 | 1,841,172 | 1,834,988 | 3 | 230,298 |
| 2026 | 2,529,673 | 1,776,932 | 1,771,056 | 0 | 208,169 |

The unit is a numeric four-digit product code paired with a six-digit NAICS industry code. One award can occur in more than one pair. A single unambiguous recipient identifier is required for that award within the pair and window. The [acquisition rule](https://www.acquisition.gov/far/19.102) assigns the industry by the purpose of the procurement. Cross-industry suppliers can be split and specialized products can be lumped together. The recipient may be a distributor.

## Two predictions that came apart

[The initial product-only comparison](offers-protocol.md) kept only 4 concentrated codes and 111 controls. Its −18.87 percentage point gap was **open** under the minimum of ten per group. [We registered one refinement](pairs-protocol.md) after that result, then [locked two predictions for the earlier years](transfer-protocol.md) after seeing FY2025–26. Fewer earlier recipients were supposed to predict more concentration later, with no higher one-offer rate in the earlier-years replication.

| Earlier → later FY | Endpoint | Retained pairs, few vs many | Few | Adjusted many | Difference in points |
| --- | --- | ---: | ---: | ---: | ---: |
| 2025 → 2026 | ≤3 winners again | 333 vs 1,182 | 90.39% | 4.31% | +86.08 |
| 2023 → 2024 | ≤3 winners again | 430 vs 1,312 | 90.00% | 4.88% | +85.12 |
| 2025 → 2026 | One recorded offer | 74 vs 1,184 | 40.62% | 43.58% | −2.96 |
| 2023 → 2024 | One recorded offer | 99 vs 1,282 | 55.01% | 44.33% | +10.68 |

Each endpoint compares ≤3 distinct prior winners with more than three, after requiring at least ten prior awards. We average pairs equally within each of six prior award-volume bins, then use the few group’s bin frequencies on both sides. This controls broad differences in purchasing frequency only. The units, buyers and contract vehicles can recur across years. The percentages describe this population. There is no independence assumption or sampling interval.

- **Concentration** requires ten later awards regardless of offer coverage. In FY2025, 554 of 1,971 pairs had few winners. Of the 554, 505 returned and 333 met the later volume and comparison rules. Among the 333, 301 stayed concentrated, yet 81 of those 301 gained at least one new winner. In the earlier years, the sequence was 582 of 2,080 → 554 returning → 430 retained → 387 still concentrated → 102 with a new winner. Count alone misses turnover.
- Keeping only later award keys absent from the earlier window left 295 of 327 and 382 of 423 concentrated. This does not identify new solicitations. Grouping by reported parent with a recipient fallback gave 300 of 337 and 350 of 436. Both checks preserve a large difference.
- **Bidding** requires at least five later awards with a consistent positive count. Among the 74 few-recipient pairs in the later comparison only 2,016 of 22,435 awards had usable counts. Assigning missing outcomes in opposite directions on the fixed sample leaves a gap from −14.61 to +6.36 points, and −12.20 to +25.62 in the earlier comparison. Even the observed signs disagree. Changing three winners to five changes the later gap to +3.55 points. Restricting to purchase orders and definitive contracts gives +4.56 points on just 20 few-recipient pairs. [FPDS delivery-order instructions](https://www.fpds.gov/help/Create_a_DO_TO_IDV.htm) allow the number of offers to come from a referenced single-award vehicle. One entry need not mean a fresh competition.

See [coarse results](offers.json), [pair results](pairs.json), [earlier results](transfer.json) and [the transformation](contracts.py). The persistence prediction passed on transfer. Both directional bidding predictions failed.

## Do the four clues describe the same supplier?

The registered pair screen asks for few winners, a majority of awards classified small, a strict majority of one-offer awards among at least five known, and any non-US product code via a US recipient. Among 554 few-recipient pairs in FY2025, 243 had a small-business majority and 59 had any non-US origin, regardless of recipient country. **Two** passed all four. Neither repeated a year later. One passed in FY2023 and did not repeat either. Attrition can explain a failure to repeat.

The overlap can even involve different firms. We therefore reran a stricter, exploratory screen on a recipient within a pair with ≤3 winners. Require ten wins by that recipient, and a majority of awards with a US recipient code and non-US product origin. Here we exclude the listed US possessions in [the query](contracts.py) too. Keep the small-business and offer thresholds on that recipient.

| First period | Recipient and pair cells | Majority classified small | Majority with foreign origin via US | Both | All four clues |
| --- | ---: | ---: | ---: | ---: | ---: |
| FY2025 | 524 | 216 | 5 | 2 | 1 |
| FY2023 | 551 | 243 | 1 | 0 | 0 |

No cell repeated even the volume, concentration, majority-small and any-foreign-via-US combination in both windows of either comparison. A small-business determination uses sector rules. It says little about shift staffing. An origin field can miss foreign components in a domestically transformed item. A non-US code in government purchases does not measure how much the recipient imports or how much of its output depends on imports. No individual cell is labeled a critical link.

## An outside count of firms

We [registered a separate comparison](firms-protocol.md) before matching the [2023 Census employer file](https://www.census.gov/data/datasets/2023/econ/susb/2023-susb.html). We used the [national six-digit firm and enterprise-size counts](https://www2.census.gov/programs-surveys/susb/tables/2023/us_state_naics_detailedsizes_2023.txt), the [2017 NAICS basis](https://www.census.gov/programs-surveys/susb/technical-documentation/methodology.html) and [the 2022 to 2017 crosswalk](https://www.census.gov/naics/concordances/2022_to_2017_NAICS.xlsx). Keep only identical codes unique in both directions. Of 329 matched manufacturing industries, 21 had at most 50 employer firms and 328 had an under-20 enterprise subtotal. A [firm](https://www.census.gov/programs-surveys/susb/about/glossary.html) can have several establishments and be counted in several industries. Coverage excludes many businesses without employees.

In FY2025–26, 1,515 eligible pairs became 1,435 after excluding switches, 1,350 in manufacturing and 1,252 with stable codes and US firm counts. There were 252 persistently concentrated pairs across 55 industries and 1,000 persistently broad pairs across 202 industries. Median sector counts were 497 and 506.5 firms. Only **one** concentrated pair belonged to an industry with at most 50 firms. In **231** of the 252 the majority of firms were in enterprises with fewer than 20 employees. Small firms can be numerous.

Against a randomly drawn broad pair in the same volume bin, a concentrated pair had fewer employer firms 50.87% of the time with ties split equally. This cleared the weak 50% criterion. But giving each industry one vote per group and bin reduced it to 39.46%. Omitting one industry at a time gave 44.43–52.13%. In the earlier procurement comparison the same benchmark gave 52.49% and 41.98% after collapsing. Only three of 307 were in industries with ≤50 firms. This evidence is too sensitive to repeated codes to infer sector scarcity.

[Results](firms.json) · [Earlier years](earlier-firms.json) · [Calculation](firms.py). Next require two documented producers approved for a particular specification and evidence that an alternate delivered in the required window. A new award to a reseller using the same upstream producer would fail that test.
