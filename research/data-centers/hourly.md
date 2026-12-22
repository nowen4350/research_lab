# Same annual electricity, different hours

Can a 1 GW facility meet every hour of demand with wind and solar that together generate a year's worth of energy? In the 2025 pooled example **22.6% of load needs another source** without storage. A four-hour battery reduces that to 9.4%, but the peak call on another source still reaches 855 MW.

These are residual requirements of an invented portfolio. Actual grids dispatch other resources, trade power and carry reserves. The exercise estimates neither blackout risk nor the carbon footprint of a particular operator.

## Replay the hours

We took three Pacific standard time years of [EIA-930 balancing authority reports](https://www.eia.gov/electricity/gridmonitor/). We ran the [query](hours.sql) using [Python](hours.py) and an in-memory DuckDB. It groups by UTC hour ending and region, plus one pool across all reporting regions in the contiguous US. Duplicate authority-hours or gaps in the time axis fail. Pooling assumes unrestricted transmission, no line losses and access to all regions at once.

Within each area and year, divide each source's nonnegative hourly generation by its own mean, then average the two profiles. Each contributes half of annual generation. The calculation deliberately uses realized annual totals to match exactly 8,760 GWh (8,784 in 2024). It tests **timing**. It does not size new projects before weather is known. The 1 GW is total facility demand including cooling.

| Year | Pooled backup without storage | Pooled with 4 h | Texas with 4 h | Mid-Atlantic with 4 h | California with 4 h | Hours needing pooled backup with 50% extra generation and 24 h |
|---|---:|---:|---:|---:|---:|---:|
| 2023 | 22.86% | 9.51% | 12.50% | 17.49% | 16.90% | 0 |
| 2024 | 22.39% | 9.48% | 13.29% | 17.31% | 16.27% | 63 |
| 2025 | 22.63% | 9.39% | 12.69% | 17.01% | 16.02% | 0 |

The last column deliberately tests a design that covered every hour in 2025 against two earlier years. Even in 2025, it still needed backup for 51 hours using the Texas profile alone, 108 in the Mid-Atlantic, and 453 in California. These are EIA reporting regions. We did not infer the cause of individual gaps. Generation mix, installed capacity, weather, reporting and dispatch all changed across years.

Charge and discharge are each limited to 1 GW. A four-hour store holds 4 GWh available to the load. We assume 85% round-trip efficiency and count losses at charge time. Surplus charges the battery first, then spills. Discharge against deficits, then use backup. Start and end at the same inventory. Verify energy conservation each run. In the pooled 2025 case the 822.4 GWh backup requirement balances 617.8 GWh of unused generation and 204.6 GWh of losses.

Changing the share of annual generation supplied by solar to 0%, 25%, 50%, 75% or 100% gives 11.74%, 8.22%, 9.39%, 20.31% or 33.46% backup in the 2025 pooled four-hour case. This is a sensitivity analysis. Construction costs and land availability would change with the mix.

## Can computing move instead?

In a separate scenario without storage, allow a share of each day's work to be scheduled anywhere in those 24 hours. Assume all shiftable work is available at the start of the day, equal energy per unit of work, perfect generation foresight and extra IT and electrical capacity at the same fraction. The remaining service must run each hour. No work is dropped.

For flexible share `f`, spare throughput `s` and generation `g` in an hour, serve the fixed `1 − f` first. Usable energy for the flexible queue is `min(f + s, max(0, g − (1 − f)))`. Each day the queue needs `24f` GWh. Any shortfall after summing the usable energy needs backup, on top of backup for fixed load. Spare capacity is essential. With zero spare throughput and no storage, rescheduling cannot change the total.

| Movable work and extra throughput | 0% | 10% | 25% | 50% |
|---|---:|---:|---:|---:|
| 2025 pooled backup share | 22.63% | 18.75% | 13.71% | 8.40% |

The 25% case assumes 1.25 GW of peak service capability. Flexible training jobs, latency-sensitive inference and idle equipment draw differ in practice. Treat this as an optimistic case for a given throughput limit. The [local paper search](sources.md) surfaced [a separate power-system study](https://pubmed.ncbi.nlm.nih.gov/42491471/) showing how the dispatch mix can change the emissions effect of moving work. The percentages here are our own.

## A limit we can prove

With **lossless, unlimited-rate** storage, no curtailment, no other source and exact annual parity, let `C(t)` be cumulative generation minus load through hour `t`, including `C(0) = 0`. The smallest repeating store has energy capacity `max C − min C`. Every feasible stock is the same trajectory plus an opening level, so the range is necessary. Opening at `−min C` attains it.

The 2025 minimum in this ideal case is 425.46 GWh pooled, 441.34 Texas, 481.10 Mid-Atlantic and 1,055.61 California. At exact annual parity any positive losses require extra generation or backup. These values do not apply to the overbuilt portfolios.

[Lean application](../../proofs/Studies/DataCenters.lean) `Studies.DataCenters.hourly_storage_iff` proves the criterion for a constant 1 GW load and hourly GWh. It uses [the general stock bound](../../proofs/ResearchLab/Economics/Buffer.lean). [Tests](test_hours.py) compare 606 short trace and capacity pairs with brute-force opening levels, check rotation invariance and compare flexible scheduling with enumeration on 125 small profiles. Numerical results are from the executable replay.

## Measurement limits

We use adjusted net generation. The files through June 2024 report combined solar and wind series by resource, while later files distinguish generators with and without integrated storage. Use the standalone fields after that split. This break can affect comparisons. The test clips negative totals only after aggregating within the geographic scope.

The calendar has 26,304 hours. When every reporter in a region misses one resource for an hour, we use the same UTC hour on the adjacent days. Entirely unreported regional wind series in CAR and FLA contribute zero. Other 2025 gaps were 24 hours in TEX, six in NY and one in MIDA for both resources. The earlier years had one hour each in MIDA. Authority-level gaps inside a partially reported region may remain. Setting the regional gaps to zero gave 9.42% pooled and 12.83% Texas backup for the 2025 four-hour comparison. See [results](hourly-results.json) and [replay](README.md#replay).
