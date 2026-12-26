# How much of the shift to Vietnam could have passed through unchanged?

**Vietnam mattered to the US recovery. A joint increase on the two trade routes is weak evidence of simple forwarding.** Among 30 selected product groups with compatible counts, Chinese exports to Vietnam also grew in 25. In 12 groups even the entire recorded Chinese flow to Vietnam could account for less than half the US increase from Vietnam under a one-for-one, same-year assumption. [A monitor assembly example](monitor.md) shows why correctly declared Vietnamese goods can still require Chinese components.

[Results](diversion.json) · [US sample](README.md) · [Origin code comparison](diversion.py) · [Shipment bound](paired_exports.py) · [Replay](#replay)

## Two routes

These are two examples selected after inspecting US shipment changes. Both have a single US statistical line in each comparison year. The quantities are individual units. The US measures imports by reported origin. China reports exports by destination. There is no shipment or firm identifier linking them.

| Calendar years | Engine oil or fuel filters, 842123 | Computer monitors, 852852 |
| --- | ---: | ---: |
| US arrivals from Vietnam, 2024 | 33,314,867 | 3,276,442 |
| US arrivals from Vietnam, 2025 | 74,902,461 | 10,263,343 |
| Increase | 41,587,594 | 6,986,901 |
| China to Vietnam, 2024 | 5,453,608 | 1,264,235 |
| China to Vietnam, 2025 | 8,102,198 | 1,757,147 |
| Maximum share of the increase explained by that 2025 route | 19.5% | 25.1% |
| US arrivals lost from China | 75,138,246 | 13,668,518 |
| Net gain from all other origins, including Vietnam | 69,739,315 | 11,048,690 |

Let G be the positive gain in US arrivals from Vietnam and X be the **entire** Chinese export quantity to Vietnam in that year. Under the stated assumptions, between zero and min(G,X) units of the gain could come from those shipments. Matching commodities does not establish a positive lower bound. We let every Chinese unit go to the US, including units that would in practice serve Vietnam or other buyers.

This ceiling covers recorded same-year exports of intact products under the same six-digit code, with one incoming unit per outgoing unit. It excludes earlier stocks, other routes, unreported shipments, parts, changes of classification and discrepancies between customs calendars. A kit assembled in Vietnam may still stop arriving if China stops shipping parts. We cannot establish local value added or unlawful conduct from either ledger.

## Which results relied on Vietnam?

Reuse the [earlier sample and restrictions](protocol.md). For May–July subtract April cumulative quantities from July in each year. A line needs a stable ten-digit US code, description and unit. Require at least 1,000 units in each 2023 and 2024 reference window. High exposure means mainland China supplied at least 25% in 2024. A large drop means Chinese volume fell at least 30% in 2025. The sample includes all eligible uses, including consumer products. This follow-up was designed after seeing the earlier results.

| May–July, 2025 compared with 2024 | Counted in items | Counted in kg |
| --- | ---: | ---: |
| Matched high exposure | 2,012 | 1,758 |
| Large drop | 1,077 | 919 |
| Vietnam gained on those lines | 483 (44.8%) | 235 (25.6%) |
| Vietnam gained on the same lines in 2024 versus 2023 | 378 (35.1%) | 183 (19.9%) |
| Vietnam gained on other high exposure lines in 2025 | 420/935 (44.9%) | 280/839 (33.4%) |
| Net gain elsewhere replaced at least half the loss | 276 | 283 |
| Of those, removing just Vietnam's increase lost that status | 71 | 20 |
| Removing increases across six Southeast Asian origins lost that status | 115 | 52 |

For each line use L for the loss from China and Z for the **net** change everywhere else. Crossing the threshold requires 2Z ≥ L. A country's increase g matters to that classification when 2(Z − g) < L ≤ 2Z. This measures how much the recorded outcome relied on the increase. No claim that it was caused by a tariff. Increased Vietnamese arrivals were also common without a large Chinese drop. Orders, advance buying, shipping lags and changes in demand were uncontrolled.

The six origins are Vietnam, Thailand, Malaysia, Indonesia, the Philippines and Cambodia. This is a selected comparison group. Sum positive gains by origin while preserving actual declines. Removing gains in Mexico alone changes 27 item and 20 kg recoveries. For India it changes 18 and 49. Counts overlap. With imports for consumption, Vietnam changes 63 of 272 and 23 of 299. With the same eligibility rules applied anew to full calendar years, it changes 51 of 207 and 15 of 226.

## Matching the annual records

Start with **all 51 annual item lines** where the Vietnam increase mattered. This selects for potential dependence by construction. They covered 46 six-digit product groups. Query [UN Comtrade](https://comtradeplus.un.org/) for China's annual exports to Vietnam for every group. The [ten responses](diversion-files.json) cover both years. A May 2025 China monthly probe and a Vietnam-reported 2025 annual import probe for the two examples returned no rows. Neither enters the calculation. Calendar evidence cannot date the transfers to the tariff window.

Require original H6 data, world second partner, total customs procedures and transport, exports from China to Vietnam and reported unestimated counts, unit code 5. No dollar-to-unit conversions. We have matching counts in both years for 30 groups covering 31 US lines. Sixteen groups lack usable counts. Of the 30, China's exports rose in 25, but **13** could not cover the entire increase and **12** could not cover half. Just ten groups had a single US statistical line in both years. Seven also had usable counts. All seven had increased China-to-Vietnam shipments and four could not cover half.

A six-digit group can include several different US products. Sum only the gains on selected US lines within a group, allowing the full upstream pool to serve them. Even if we allocate those units to erase as many recoveries as possible, at least **11 of the 31** still replace half. For each line the smallest deduction that reverses the result is floor((2Z − L)/2) + 1. Pay these integer costs smallest first within a group. Any set of the same size costs at least the sum of those smallest costs. [Exhaustive small tests](test_diversion.py) compare all feasible splits of a shared pool.

The [Census definition of origin](https://www.census.gov/foreign-trade/reference/definitions/index.html) distinguishes production from shipping route. [Iyoha and colleagues](https://citp.ac.uk/publications/exports-in-disguise-trade-rerouting-during-the-us-china-trade-war) measured the effect of the earlier tariff shock using same-quarter eight-digit trade. Their estimated increase fell from 3.6 percentage points with country matching to 1.4 with firm matching. A [Federal Reserve study, figure 3 and note 7](https://www.federalreserve.gov/econres/notes/feds-notes/vietnams-export-boom-to-the-u-s-the-role-of-Chinese-firms-20260717.html) excluded potential rerouting and still found Chinese-invested firms' share of Vietnam's US exports rose from 11% in 2018–19 to 25% in 2020–23. Neither supplies a 2025 evasion rate.

## What if Chinese supply stops?

Across **all high-exposure lines**, use each line's May–July 2024 imports as the amount to replace. Set China's flow to zero and start from 2025 receipts from the other origins. Divide the positive gap by the reference quantity separately for each line. Give each line one vote. The [earlier calculation](origins.md#a-complete-stop-and-a-doubled-order) reported mean fulfillment. Here we report the median gap and vary the country assumptions.

| Static scenario | Median gap, items | Median gap, kg |
| --- | ---: | ---: |
| Remove direct Chinese origin | 61.8% | 54.6% |
| Also remove Vietnam's increase | 64.9% | 56.2% |
| Instead remove half the six origins' increases | 65.0% | 56.1% |
| Remove all six increases | 68.0% | 58.1% |
| Remove all six origins' volume, including existing supply | 77.2% | 61.8% |
| Direct loss only, requirement 20% lower | 52.2% | 43.2% |

The first scenario leaves 1,846 of 2,012 item lines and 1,544 of 1,758 kg lines short. Removing regional increases is a stress assumption chosen to test the interpretation. The extreme case also removes entirely independent plants. None estimates the fraction of US consumption or defense orders that would go missing.

For the annual filter example the earlier import target was 547,440,366 and 2025 receipts from outside China were 422,816,099. Keeping everything else fixed leaves 124,624,267 units to find. Even with zero illicit forwarding this gap remains. Real unmet need requires dated orders minus qualified domestic deliveries, deployable inventory and surviving compatible imports, with no double counting. Track each stock draw once and carry shortages across deadlines. [The cooling study](../trade-stop/cooling.md) illustrates why an annual balance can conceal missed deadlines.

The [open factory question](../../frontier/questions.md#capacity-diversion) needs Vietnamese importer and exporter IDs, dated component receipts, inventory, output, domestic sales and shipments to other destinations. Compare the same manufacturers before and after the change with buyers whose China supply did not fall. Mark unresolved flows separately.

## Replay

Run `just verify-diversion` from Git. Run `just verify-diversion-data` with the 21 pinned files under `.local/reallocation/diversion/`. This checks nine [Census editions](files.json), ten Chinese export responses and two research pages. The calculation uses [the existing reader](trade_tape.py) and [exposure rules](offset_rules.py). All raw files stay private.

Local searches used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, abstract scope, no year filter, first five results. The queries `tariffs Vietnam China`, `transshipment tariffs` and `"trade diversion" China` returned one, zero and three records. None measured 2025 pass-through. The two linked studies provide historical context. This analysis is exploratory throughout.
