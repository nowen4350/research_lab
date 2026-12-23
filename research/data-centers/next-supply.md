# How much more could the 2027 US fleet generate?

**About 92 TWh more net generation than in 2026, if each technology runs at its 2025 capacity factor.** Taking every date in the November 2026 list at face value gives 116 TWh. This is an energy proxy for changes in the fleet. Actual generation also follows demand and weather, and the proxy missed its annual change by 65 TWh on average in 2021–25.

This is an exploratory calculation made after the outcomes were known. It uses reported plants, dates and output, with no analyst forecast. Developers' own planned dates are an input.

## Method

1. From the November inventory before the target year, compute each unit's months in service in the target year and the year before. A plant opening in June 2026 adds half a year of output to the 2027 change. A plant opening in June 2027 adds half a year too. Retirements work the same way.
2. Multiply the change in average net summer MW by the last complete year's national capacity factor for its technology and 8,760 hours. The 2027 case uses 2025 rates. A backtest for year `t` uses rates from `t − 2`.
3. Split the result into changes already made by November and later additions and retirements. The adjusted version scales the last two by pooled ratios of later-reported to listed energy, using only years complete at the planning date.

| 2027 minus 2026, TWh | Listed | Ratio, 2019–25 | Adjusted |
|---|---:|---:|---:|
| Full-year effect of changes through November 2026 | 44.6 | — | 44.6 |
| Additions from December 2026 | 89.6 | 0.799 | 71.6 |
| Retirements from December 2026 | −18.6 | 1.304 | −24.3 |
| **Net generation change** | **115.6** | | **91.9** |
| After an assumed 5% delivery loss | 109.8 | | 87.3 |

Solar supplies 88.7 TWh of the listed net change, wind 31.5 and combined-cycle gas 10.8. Coal subtracts 12.2 and gas steam 7.9.

The addition ratio nets late projects against plants that were not on the list. It is not a completion rate. Applying each past year's own pair of ratios gives 86.8–101.7 TWh.

## Backtest

Observed changes are total US net generation scaled to 365 days. "Later fleet" repeats the calculation with dates reported in the November after the target year.

| Year | Listed | Adjusted | Later fleet | Mean of five earlier changes | Observed |
|---|---:|---:|---:|---:|---:|
| 2019 | 56.4 | — | 30.5 | −0.3 | −50.4 |
| 2020 | 26.2 | — | 1.4 | 23.0 | −131.8 |
| 2021 | 67.0 | 42.1 | 42.5 | 7.4 | 110.9 |
| 2022 | 73.2 | 48.1 | 53.7 | −16.0 | 121.0 |
| 2023 | 50.8 | 24.0 | 20.5 | 8.7 | −47.4 |
| 2024 | 84.9 | 65.8 | 60.4 | 39.0 | 113.6 |
| 2025 | 81.8 | 64.7 | 66.3 | 0.5 | 128.2 |

| Mean absolute error, TWh | 2019–25 | 2021–25 |
|---|---:|---:|
| Listed fleet against generation | 75.7 | 53.0 |
| Adjusted fleet against generation | — | 64.9 |
| Later fleet against generation | 76.1 | 63.7 |
| No change against generation | 100.5 | 104.2 |
| Mean of five earlier changes against generation | 100.5 | 99.7 |
| Listed fleet against later fleet | 23.6 | 22.9 |
| Adjusted fleet against later fleet | — | 3.3 |

- **The adjustment estimates fleet change well.** It reduced that error from 22.9 to 3.3 TWh in five years.
- **Knowing the fleet does not determine generation.** Even the later-reported fleet missed by 63.7 TWh. The listed version scored better against generation in 2021–25 because its overstatement of the fleet offset strong demand growth in four of those years. Every fleet estimate available was positive in the three years when generation fell.
- **The past errors are wide.** Subtracting the largest and smallest adjusted errors from 91.9 gives 20–165 TWh. That is the range of five observations, not a confidence interval.

## What this can and cannot say

- The estimate is a change at plants. Full-year 2026 generation is not yet available. Generation in the 12 months to September 2026 was 4,522.2 TWh, up 133.7 from a year earlier. Adding 91.9 gives an illustrative 4,614 TWh, but that base ends three months before 2026 does.
- The delivery line applies the study's flat 5% allowance. It ignores imports, congestion and curtailment caused by location.
- Nothing here measures spare capacity, supply at peak or power available to data centers. Existing plants can run more or less than in 2025, so 92 TWh is neither a ceiling nor a guaranteed amount.
- Retirements are uncertain. Later-reported retirement energy was 1.30 times the listed amount over seven years but only 0.58 times in 2025.
- New units are assigned the national average rate from their first month. [New gas plants](output.md) often started well below full output. New solar and wind may differ from the national average.
- The eleven technology groups omit storage, oil, biomass and other fuels. Units not in `OP` status are left out in both years, including 5.98 GW expected to return to service in the November 2026 list. Planned uprates and derates are also omitted.
- Capacity factors and generation come from current files, not the values first published at each planning date. Overdue plans and retirements are moved to December of the inventory year. Two early lists each have under 3 MW of undated plans, which are skipped. One 70.9 MW wind record with a closing date before its opening date is excluded.

## Replay

Rescore the saved annual aggregates from Git, then run the tests.

```sh
uv run --locked --offline python research/data-centers/next_supply.py
UV_NO_DEV=0 uv run --locked --offline python -m pytest -q research/data-centers/test_next_supply.py
```

Rebuild from nine November inventories, the two capacity-factor tables and the national generation series. It takes about 35 seconds and uses four processes.

```sh
uv run --locked --offline python research/data-centers/next_supply.py .local
```

The source hashes are in the existing [past](past-files.json), [schedule](grid-files.json), [calendar](calendar-files.json) and [power](supply-files.json) manifests. [Full results](next-supply-results.json) · [2027 assessment](targets.md)
