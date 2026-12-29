# Did US tin mill deliveries recover after Weirton closed?

**Yes by 2025, with a loss in 2024 even as foreign deliveries grew.** In [USITC publication 5745, June 2026 preliminary investigation](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=116), 2024 arrivals from China rose but deliveries of that steel in the US fell. Other origins more than offset the loss. US mills shipped enough less that combined deliveries still declined. In 2025 deliveries from both China and other countries rose and the combined market passed 2023, even with another decline in domestic deliveries.

This is direct evidence about reported **new flow into the US market**. One importer [said the closure impaired its ability to meet contracts](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=71). Neither counterfactual output at the plant nor the customer's unmet tons are public. I went looking for evidence after seeing [the Weirton scenario](steel_balance.md#testing-the-weirton-shutdown) and the earlier China comparisons. There is no holdout. A separate [unit check](#a-likely-unit-error-in-appendix-e) rules out using the report's historical appendix as a weight series.

## The annual balance

Count tin- and chromium-coated steel, [including plastic-coated products in this investigation](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=56). Use calendar years and short tons. Take importer receipts from [table 4.2](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=96), US shipments from [4.11](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=117) and levels or signs from [C.1](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=203). The last table orders changes as 2023–25, 2023–24, 2024–25. Its signs include redacted cells. Check them against the [market discussion](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=30).

[The producers reported all US shipments as commercial](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=88), with exports separate. [Table 2.2](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=68) distinguishes distributors, can makers and other end users. The Commission describes can makers as the main customers of domestic producers and subject importers. The total includes material that may still be with distributors. A shipment to a US customer establishes fresh market supply without establishing line use.

| Survey measure | 2023 | 2024 | 2025 |
| --- | ---: | ---: | ---: |
| Imported | 1,132,429 | 1,441,922 | 1,720,861 |
| Importers shipped in US | 1,214,804 | 1,411,871 | 1,663,807 |
| Difference | −82,375 | +30,051 | +57,054 |
| Of US deliveries, China + Taiwan + Turkey | 193,955 | 198,327 | 297,742 |
| Of US deliveries, all other foreign sources | 1,020,849 | 1,213,544 | 1,366,065 |
| China, imported / shipped in US | base | up / down | up / up |
| US producers shipped in US | base | down | down |
| Combined US shipments | base | down | up past base |

**First reversal.** [Table 4.3](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=98) shows rising imports from each named country in both years. Chinese importer stocks rose in both. The 2024 drop in Chinese US deliveries despite rising imports is observable. How much was held back is not. All-origin arrivals rose 309,493 while deliveries rose **197,067**. Another 112,426 is the change in the residual.

**Second reversal.** Let `A = U + I`, the market from domestic producers' US shipments and importers' US shipments. [Mill exports and mill inventories](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=204) have already affected those US shipments. Do not subtract exports again. Since `A24 < A23 < A25` and `U23 > U24 > U25`, each of the 2023–24 and 2023–25 losses in domestic shipments was **greater than 197,066 and less than 449,004**. The 2024 market loss and 2025 recovery were each below 251,937. These are strict outer bounds allowing ±0.5 ton per printed level. In 2024 domestic production fell, exports rose and producer inventories fell. In 2025 production fell again, exports fell and inventories rose. [Practical capacity fell more than half](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=83) over the two years, with utilization rising. Both Weirton and U.S. Steel operations changed.

**Stock check.** The [inventory ratios are suppressed](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=187). Under a closed importer balance with only nonnegative other net outflows, 2023 needed opening inventory of at least 82,374. The positive residuals in 2024 and 2025 then cap annual builds at 30,052 and 57,055. If there were no other flows, the three-year net build would be just 4,730, with +32,553 for the named countries and −27,823 elsewhere. These assumptions can fail with changing reporting, transfers or different coverage. Do not splice the earlier investigation's opening stock onto this panel.

## How much of the increase could China explain?

China's US shipments rose from 2023 to 2025 but its market share **fell**. The other group outside China, Taiwan and Turkey gained share in 2024 and again in 2025 ([Commission, p. 22](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=32)). Write its US shipments as `N` and China's as `C`. Then

```
1 < C25 / C23 < A25 / A23 < A25 / A24 < N25 / N24
N25 / N24 ≤ 1,366,065.5 / 1,213,543.5
C23 ≤ 193,955.5
```

* China's gain was **under 24,377 short tons**, less than **5.43%** of the 449,003 increase in importers' US shipments. Other foreign sources added more than 424,625, including over 79,409 from Taiwan and Turkey together. The 5.43% bound concerns a change. China's level and its importance to a particular customer can be much larger.
* Excluding China in **both** years, the remaining combined market grew. Its share and the market both rose. Equivalently, freezing Chinese deliveries at their 2023 quantity would leave 2025 above the 2023 total with every other shipment fixed.
* Removing every Chinese delivery in **2025 alone** gives a change from 2023 between −193,956 and +251,937. Both signs satisfy the market and origin inequalities. [Tests](test_steel_balance_after.py) check feasible alternatives without treating any chosen allocation as data. Remove the entire three-country group in 2025 alone and the gap exceeds **45,804** at 2023 use. Removing the group from both years instead leaves −103,788 to +148,151. These are arithmetic stresses. Stocks, alternate suppliers, demand responses, downstream inventories and qualification could change service.

**Would unchanged use be plausible?** [CMI food-can shipments](https://www.cancentral.com/wp-content/uploads/CMI-Food-History-for-CC-1970-2025.pdf) fell from 24.383 billion to 23.698 billion in 2024, then rose to 24.609 billion. Use those printed totals as an explicitly conditional need index. The 2023 market exceeded the next year's importer deliveries and was below 2,235,654 because the Commission calls the nonsubject group largest throughout. For constant steel flow per food can, the break-even domestic decline in 2024 lies between **236,730 and 259,875**. The shipment bounds above straddle that range.

Repeat the uniform 25,000 monthly loss from May 2024 and assume no net change elsewhere in US mill shipments. Use actual **importer deliveries from all sources**. In 2024 fresh supply falls short of flat 2023 need by 2,933 before rounding but exceeds can-scaled need by 36,730–59,875. In 2025 it exceeds both, by 149,003 and 128,280–135,918. [U.S. Steel also idled capacity](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=31). Sales would have moved without the closure. Nonfood use, can weights, imported containers and inventory make the need index unreliable. The [monthly scenario](steel_balance_vintages.md#weirton-under-the-later-trade-series) uses clearance, a different year and different China assumptions.

## Does closing both stock balances settle it?

**Even with unchanged steel use per food can, all six outcomes remain possible.** Drop the assumed monthly mill loss. Compare each year's fresh supply with 2023 supply times the food-can count ratio. After either a 2024 deficit or a 2024 surplus, each of these 2025 outcomes fits the reported quantities and directions tested here.

* Deliveries fall short of that year's target even with China.
* Deliveries exceed it, but deleting the Chinese deliveries puts them below it.
* Deliveries still exceed it after that deletion.

Try an extra restriction **for 2025 only**. Suppose each country's importer survey inflow lies within [table 4.9 consumption imports](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=112), which give 147,303 short tons for China, 131,890 for Taiwan and 78,703 for Turkey. With closed balances and rising inventories each shipped less than it received. Subtract the maximum for Taiwan and Turkey from 297,742. Allow half a ton per printed level. This would put Chinese deliveries **above 87,147 and below 147,304 short tons**. Scope and dates could differ. The [coverage check below](#a-likely-unit-error-in-appendix-e) argues against applying that restriction across years.

The [exact arithmetic test](test_steel_balance_after.py) goes further, requiring the same fraction of customs mass in the survey for all three in 2025. Six hypothetical paths vary the market fall and recovery. Each matches the import and shipment totals in 4.2 and 4.11 and all 75 changes from the 25 series extracted from C.1. Stocks stay positive. Importers carry every unshipped ton. Mill production plus opening inventory pays for US shipments, exports and closing inventory. Capacity more than halves while utilization rises. These identities apply before deleting deliveries. The deletion holds all other deliveries fixed. The comparison allows no draw from customer stocks and no substitution. It establishes ambiguity in annual fresh supply relative to one target. It gives no frequency, inferred confidential level or estimate of lost production.

There is a second source issue. [Page 4.3](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=95) says every named origin gained share of imports over 2023–25. [Table 4.3](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=98) shows China's quantity share falling over that period. Run all six paths first with the table's signs, then lower China's opening import share to satisfy the prose. All six outcomes survive separately in each run. This discrepancy concerns shares of arrivals. The earlier 5.43% limit uses shares of US deliveries.

## Which customers could switch?

The [survey](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=14) covers three US producer responses and 27 importers. [Most domestic and subject volume went to can makers](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=25). In 2025 the Commission places domestic shipments entirely in other tinplate and other tin-free steel. Foreign sources outside the three named countries supplied [most drawn-and-ironed tinplate and laminated tin-free steel](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=100). [Most Chinese shipments were under 39 inches](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=103). Bigger shipments elsewhere need not fit the same lines.

* **Reported service.** [All three producers and 15 of 27 importers](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=71) reported no supply constraints. The importer counts reporting constraints were 11 in 2023, nine in 2024 and seven in 2025. In addition to the Weirton report, an importer described about four months of disruption from a Turkish mill fire in 2025. Another respondent [reported ample domestic supply](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=140) in a discussion mentioning oil filters. [Table 2.5](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=73) reports 11 rising, six flat and 11 falling US demand responses from importers. That sums to 28. Avoid a common denominator across questions.
* **Interchangeability.** [Tables 2.7 and 2.8](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=76) give always or frequently for US and Chinese product from three of three producers but only nine of 18 importers. For Chinese and Taiwanese material it is eight of nine importers. For US and other sources it is three of 16. Respondent identities and product mix can differ.
* **Purchasers.** A [lost-sales inquiry](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=139) received 12 of 12 answers. The purchasers reported buying or importing 6,430,856 short tons over three years. Their three-country total of 714,905 exceeds corresponding importer US deliveries by **24,881**. Purchases and direct imports can precede deliveries, and the reporting frames differ. Do not add the panels. [Nine purchasers](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=140) reported declining domestic purchases, eight buying from one or more of the three instead of domestic product. Five to eight must be in both groups on a common roster.
* [Table 5.16](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=142) gives four for China, six Taiwan and seven Turkey among those eight. At least three China switchers also cited Turkey. At most one cited China alone. Five to eight used multiple sources and one to four cited all three. [Enumerate](steel_balance_after.py) two sets of six and seven on the common eight with China's four fixed up to relabeling. Require all eight in the union. If each price-primary answer nests in a lower-price answer for that source and both nest in the switch, five to seven cited multiple sources and two to four all three. Six cited lower prices and only three made price primary. [Four ranked qualification first](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=74) in the broader purchase question. Counts are neither shares of tons nor a random sample.

[One identified buyer dispute](steel_balance_silgan.md) shows the distinction between making a grade and offering it against a deadline. The mill said contracted orders for 2025 pushed the extra volume past 120 days.

## A likely unit error in appendix E

**Do not use [table E.1](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=217) as short tons.** Its 25 quarters run from 2020 Q1 through 2026 Q1 despite the title ending in 2025. It has three columns, China plus Taiwan plus Turkey, the rest of the world and the world total. The table says short tons and cites consumption imports accessed May 10, 2026. [Page 29, note 179](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=39) uses it for a longer comparison. Summing the printed integers reproduces both cited growth rates.

I compared the cells with separate [Census USA Trade Online](https://usatradeonline.census.gov/home) reports retrieved December 29, 2026 UTC. Select all customs districts, country subcodes and rate provisions. Use world and partners 5700, 5830 and 4890. Subtract their sum from world for the remainder. The cited eight codes are 7210110000, 7210120000, 7210500020, 7210500090, 7212100000, 7212500000, 7225990090 and 7226990180. The last three are broader residual categories. For continuity also test 7210500000 through June 2021 before the observed split. The narrow version drops those three residual categories and retains the predecessor.

**The diagnostic uses dollars only to test the unit label.** Sum the original field to a quarter before rounding. For physical quantities use primary kg divided by 907.18474 for a short ton. For the alternative label compare [CIF](https://www.census.gov/foreign-trade/reference/definitions/index.html#CIF) plus [calculated duty](https://www.census.gov/foreign-trade/reference/definitions/index.html#calculated_duty), in thousands of dollars. The latter is an estimate of duty. No dollar amount supplies a missing weight.

| Candidate for printed integers | Matches through 2022 out of 36 | All matches out of 75 |
| --- | ---: | ---: |
| Short tons, literal eight or linked | 0 | 0 |
| General-import short tons or consumption metric tons, literal eight | 0 | 0 |
| Customs, CIF or customs plus duty, each in thousands, literal eight | 0 | 0 |
| CIF plus duty in thousands, literal eight | **36** | **51** |
| CIF plus duty in thousands, linked | 18 | 33 |

The 51 matches include one rounding tie. In 2023 Q1, sources outside the three named countries sum to $462,753,500 under the CIF plus duty calculation. The printed integer is 462,754. Counting only distances strictly below half a printed unit gives 50 matches. Counting a tie with either nearest integer gives 51. The leading match has 21 named-country cells, 15 other and 15 world. The columns are dependent. Even allowing one printed unit of difference does not rescue a physical cell. **Twenty-four cells remain unmatched** under the leading explanation. These comparisons use later Census data after [annual revisions](https://www.census.gov/foreign-trade/guide/revisions.html). The pattern strongly suggests a unit problem. It cannot tell us which query produced every number. A frozen copy of the May 10 extract with measure definitions could settle it.

| Change for China + Taiwan + Turkey from 2021 | 2024 | 2025 |
| --- | ---: | ---: |
| Appendix integers as printed | +20.12% | +127.09% |
| Census weight, literal eight codes | +19.71% | +95.08% |
| Weight including the discontinued code | **−0.39%** | **+62.33%** |
| Narrow two coatings, later Census | −1.00% | +61.72% |
| Narrow two coatings, original monthly finals | −2.07% | +59.99% |

**The 2024 sign depends on product continuity.** The discontinued heading adds 33,582,963 kg in 2021. Linked volumes were 200,009,174 kg in 2021, 199,224,593 in 2024 and 324,664,897 in 2025. The increase through 2025 remains large. The alternate starting point matters. In 2023 the same series was only 117,027,204 kg. The parties [disputed the choice of base year](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=38).

**An independent arithmetic check.** In 2025 the appendix's four world cells sum to 3,157,094. Census quantity gives 1,823,128 short tons. Divide the questionnaire import quantities by the corresponding Census tonnages. For the three countries, other sources and world the results round to 96.3%, 93.9% and 94.4%, exactly the [three published coverage figures](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=93). For 2023 the three-country comparison reaches 124.2%. The surveys cannot be a fixed subset of this later customs series. The Commission [used questionnaires for its principal comparisons](https://www.usitc.gov/publications/701_731/pub5745.pdf#page=37). The unit check challenges a historical comparison. It leaves the two delivery reversals above intact.

[Reconstruction](steel_balance_appendix.py) uses six additional report selections. It reconciles 2,532 physical and 3,798 monetary measurements for January 2020–October 2026 to 795 annual fields including a partial 2026. Only complete years and the 25 appendix quarters enter the tests. [Replay](steel_balance.md#evidence-and-replay) verifies every request digest, archived response and survey input. See [aggregate results](steel_balance_results.json) under `after_closure_short_tons` and `appendix_units`.
