# How much confidence does a 5.5 TWh margin deserve?

**Very little.** We repeated the [2030 calculation](energy.md) with four earlier November generator lists. The mean absolute difference from later growth in US net generation was **67.6 TWh** after the same 5% loss allowance. The lists were more useful than assuming the fleet would stay unchanged. Even so, errors from one technology could hide errors from another.

This is an exploratory comparison constructed after the 2026 schedule test. The four windows overlap. We have no independent estimate of the probability of a shortfall in 2030.

## Compare like with like

For an inventory in November of year `v`, use the same horizons as the 2026 calculation.

1. Start from the national time-adjusted summer capacity two years earlier (`v − 2`). Electricity demand in our US comparison starts from 2024.
2. Use reported operating units at `v`. Add planned plants and subtract listed retirements through `v + 4`, weighting the final year from the month after each change. Use the same eleven generation categories and disregard storage as net supply.
3. For both endpoints use the capacity factors of `v − 1`, 8,760 hours and 95% delivery. Compute the change in annual energy. As a simple alternative, freeze the operating fleet at November `v` with no more builds or retirements.
4. Check two outcomes. First, replace the listed future fleet with the summer capacity subsequently reported for that year, leaving the rates fixed. Second, compare with the actual change in total US net generation over the same years multiplied by 0.95. The second includes different dispatch, calendar hours and additional technologies.

| November list | Annual change between | Fleet frozen at November | Listed builds and retirements | Later capacity at fixed rates | Later US generation × 0.95 | Listed minus generation |
|---|---|---:|---:|---:|---:|---:|
| 2018 | 2016 and 2022 | 36.0 | 202.1 | 147.2 | 145.4 | +56.7 |
| 2019 | 2017 and 2023 | −2.2 | 211.0 | 136.5 | 140.4 | +70.5 |
| 2020 | 2018 and 2024 | 27.0 | 220.6 | 219.6 | 121.3 | +99.3 |
| 2021 | 2019 and 2025 | 64.2 | 235.9 | 286.9 | 279.7 | −43.8 |

All numbers are changes in annual TWh between the two years. Differences use unrounded values. A negative value in the third column reflects a smaller operating fleet in energy terms than the historical baseline. We use national generation as an output check. It does not reveal unmet demand, electricity imports, energy available for new loads or local delivery constraints.

| Mean absolute difference in TWh, four windows | Frozen fleet | Listed changes |
|---|---:|---:|
| Against later capacity at fixed rates | 166.3 | 45.3 |
| Against later US generation after loss allowance | 140.5 | 67.6 |

## A near match can conceal a large error

In 2020 the list produced 220.6 TWh of projected growth by 2024, within 1.0 TWh of the later fleet at those same rates. The absolute differences by technology added to **253.2 TWh**. Relative to later capacity the calculation put coal 87.1 TWh too high and combined-cycle gas 39.7 too high, nuclear 40.9 too low and solar PV 36.3 too low.

Using that later fleet at each endpoint's own capacity factors and hours instead reduces the reconstructed growth to **149.2 TWh**. Across all technologies actual net generation after the allowance rose **121.3 TWh**. A close total in a capacity calculation alone tells us little about which plants were available or how often they ran.

All four lists overstated coal and understated solar PV and wind relative to the later capacity measure. Neither the size nor the direction of the net error is stable. This exercise gives no basis to subtract 67.6 TWh mechanically from the 2030 scenario.

## Limits and replay

We used the four matching November vintages where both historical endpoints and rates fit in the two [national capacity tables](supply-files.json), which span 2016–25. Operating snapshots omit some units temporarily out of service. Net summer values can be missing, especially on earlier combined-cycle equipment. Original planned capacity, subsequent unlisted additions, delays, retirements, reclassifications and changes in dispatch all affect the result. The historical annual series can include later revisions. This is a reconstruction with archived plant lists and current historical statistics.

The [four workbooks](past-files.json) come from [EIA-860M](https://www.eia.gov/electricity/data/eia860m/). The [reader](power_inputs.py) and [calculation](supply.py) are shared with the 2030 scenario. [Comparison code](fleet_history.py), [results](fleet-history.json) and [tests](test_grid_supply.py) cover the annual differences, day counts and cancellation across categories. Run `just verify-data-centers .local` for the [full replay](README.md#replay).
