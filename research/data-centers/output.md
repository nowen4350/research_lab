# What did the new gas plants actually generate?

**In 31 US projects where the scheduled and operating gas units matched, the opening year produced 64.1 TWh.** That was 47.7% of the electricity implied by running continuously at the planned summer rating from the middle of the planned month. This is a deliberately demanding comparison. The full-output benchmark is our calculation. Developers did not promise to run continuously.

## Separate delays from dispatch

The following steps use the **same 31 plant IDs and 90 units** through all four rows. Add their respective opening years across 2019–25. These TWh are net generation at the plant, before grid losses.

| Assumptions changed one at a time | Opening-year TWh | Change from preceding row |
|---|---:|---:|
| Original dates and summer ratings, continuous use | 134.28 | — |
| Substitute reported start months | 111.08 | −23.20 |
| Also substitute revised summer ratings | 109.48 | −1.61 |
| Replace that calculation with reported net gas generation | **64.08** | **−45.40** |

Rows and differences round independently. These sites all reported starts in the target year. Projects pushed into a later year are outside this comparison. The last difference combines dispatch, outages, test production, weather, imprecise dates and limitations of summer ratings. A peaking turbine can provide valuable insurance while generating little electricity. We cannot attribute this difference to delivery failures.

## How the sample changes the answer

Start with 844 units with natural gas as the primary energy source and reported starts in 2019–25. We matched individual unit IDs and prime movers to [EIA-923](https://www.eia.gov/electricity/data/eia923/) page 4 for **111 units**, or 28.11 of 47.55 GW. That sheet includes only certain plants. In 2024 we found one of 97 units there. Treating absent rows as zero would badly bias the result.

Instead use net generation by plant and fuel on page 1. Take sites with at least one new gas turbine (GT, CT or CS), including the associated gas-coded steam sections. Exclude sites with prior gas records, other gas units that would contaminate the attribution, missing ratings or missing generation. This removes 2.37 GW at sites without a new turbine, 14.26 GW with earlier gas activity and 0.07 GW without output records in that order. The remaining 54 plants cover 159 units and **30.84 GW**. Of these, the 31 above match the entire set of gas units scheduled for that year by ID and prime mover.

| Reported start year | New sites | Nameplate GW | Mid-month start at summer rating, TWh | Reported TWh |
|---|---:|---:|---:|---:|
| 2019 | 12 | 4.94 | 22.75 | 13.68 |
| 2020 | 9 | 6.24 | 33.56 | 15.77 |
| 2021 | 9 | 5.21 | 21.06 | 11.01 |
| 2022 | 13 | 6.51 | 27.88 | 17.79 |
| 2023 | 6 | 5.39 | 27.20 | 16.36 |
| 2024 | 2 | 0.58 | 1.86 | 0.38 |
| 2025 | 3 | 1.98 | 1.88 | 0.82 |
| **All seven years** | **54** | **30.84** | **136.19** | **75.81** |
| January–October 2026, preliminary and separate | 3 | 2.13 | 4.11 | 1.64 |

The 27 sites with a combined-cycle code (CT, CS or CA) account for 72.75 of the 75.81 TWh, or **61.9%** of their own 117.57 TWh benchmark. The other 27 produced 3.07 of 18.61 TWh, **16.5%**. These are ratios of totals with very different project sizes. The sample is small and the mix of [2027 units](turbines.md) differs. Applying a single historical percentage to the national schedule would also miss late projects, new entrants and expansions.

Two sites exceeded the midpoint calculation. A start month is coarse, output can precede commercial service and summer capability does not cap every hour. The provisional 2026 panel has one further example. Its monthly survey has narrower individual coverage and a much larger aggregate adjustment than the annual files. We exclude it from all seven-year statistics.

## Can the existing fleet respond?

Compare annual net generation from natural gas at US facilities, including commercial and industrial producers. The first column of changes includes EIA's aggregate rows. The next uses plants reporting gas in both years. The final two columns restrict those plants to unchanged reported equipment. Each year's sample can differ.

| Year | All gas generation change, TWh | Same plant IDs, TWh | Plants with unchanged gas units | Change at those plants, TWh |
|---|---:|---:|---:|---:|
| 2019 | +116.69 | +103.15 | 1,067 | +25.49 |
| 2020 | +38.26 | +20.73 | 1,074 | +7.54 |
| 2021 | −47.60 | −58.66 | 1,186 | −45.02 |
| 2022 | +107.88 | +88.53 | 1,309 | +36.47 |
| 2023 | +119.00 | +101.03 | 1,335 | +44.97 |
| 2024 | +63.84 | +59.67 | 1,358 | +11.42 |
| 2025 | −58.90 | −59.14 | 1,404 | −43.02 |

As a separate check, we compared all seven annual changes with the natural gas series (`NGETPUS`, annual rows ending in 13) in [EIA table 7.2a](https://www.eia.gov/totalenergy/data/browser/?tbl=T07.02A), using `us_gen.csv` from the [power manifest](supply-files.json). All agreed within 2 MWh before rounding the display. That reconciles the national totals. The series share a data source, and this check cannot validate which units supplied the power.

For example, 1,335 plants generated **45 TWh more** gas-fired electricity in 2023 with unchanged reported gas units. So total electricity can grow faster than turbine installations over a year. None of this identifies spare capacity on a hot afternoon, how much growth was caused by data centers, or whether a utility could repeat it. Substitution for coal, gas prices, weather, maintenance and regional congestion can all affect the result.

## Counting rules and checks

- Match the [November EIA-860M](https://www.eia.gov/electricity/data/eia860m/) operating list from the year after the start to [EIA-923 annual net generation](output-files.json) in the start year. For 2026 use November 2026 and generation through October. Keep signed MWh for reported fuel `NG` on the main US sheet, rounded to kWh per row. Exclude plant ID 99999 from all plant matches and account for its change separately.
- For new sites, reject any gas record in the preceding year's fuel table or November inventory, even with zero generation. Check subsequent November inventories for older gas units or other units dated inside the window. This is a filter on observable IDs. An older site can be renumbered, a prior fuel can change or a unit can disappear between inventories. Dual-fuel output assigned to other fuels is excluded.
- For the unchanged comparison in year `t`, require each gas unit listed as operating in November of `t−1`, `t` and `t+1` to have the same generator key, prime mover, operating date, nameplate and summer rating. All must have started before `t−1`. Changes between snapshots and improvements outside these fields remain possible. The test uses later information and selects survivors.
- [Tests](test_opening_output.py) reconcile the opening cohort to the independent [calendar totals](calendar-results.json), account for entering, leaving and common plant IDs plus aggregate adjustments, check leap years and reject duplicate or ambiguous matches. The [extractor](opening_output.py) reads the nine zipped Excel workbooks in memory. [Full results](output-results.json) retain denominators and exclusions.

[2027 assessment](targets.md) · [How to reproduce](README.md#2027-replay)
