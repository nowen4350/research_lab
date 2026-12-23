# Are utilities hitting the demand numbers?

**Northern Virginia Electric Cooperative had strong growth and still missed its July 2026 projection by 203 MW.** Dominion exceeded its earlier 2025 forecast on another measure. Both observations argue for measuring demand directly. A signed connection, a completed shell and an operating server fleet can arrive years apart.

## Follow each forecast for one year

NOVEC reports the number of data centers, their contracted capacity in MVA and their coincident peak load in MW. We take the next July forecast and compare it with the first July actual in the following annual presentation. Each change uses the base in its own filing, since NOVEC revises prior values.

| July | Peak MW forecast → actual | Planned increase → actual increase, MW | Sites forecast → actual | Forecast from repeating last increase, MW |
|---|---:|---:|---:|---:|
| 2024 | 1,000 → 1,049 | 192 → 241 | 63 → 55 | 1,071 |
| 2025 | 1,408 → 1,387 | 359 → 337 | 74 → 67 | 1,290 |
| 2026 | 2,053 → 1,850 | 666 → 466 | 95 → 88 | 1,724 |
| 2027 | 2,555 → pending | 705 → pending | 104 → pending | 2,316 |

Source slides at PJM are [2023 p. 10](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2023/20231018/20231018-item-03b---novec-large-load-request.pdf#page=10), [2024 p. 14](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2024/20241025/20241025-item-03b---novec-large-load-request.ashx#page=14), [2025 p. 15](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2025/20250916/20250916-item-04b---novec-large-load-request.pdf#page=15) and [2026 p. 20](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5b---novec.pdf#page=20).

In 2026 the cooperative saw about 70% of projected **growth** in coincident load, while reaching 90% of projected **level**. It revised the 2025 base from 1,387 to 1,384 MW. The two errors therefore differ by 3 MW. In 2024 it beat the load forecast with eight fewer centers than expected. Counting buildings alone loses their size and utilization.

The three one-year forecasts missed by 91 MW on average in absolute terms. Simply repeating the preceding increase missed by 82 MW. Three overlapping comparisons at one utility cannot establish a general winner. The [next test](targets-protocol.md) fixes the forecasts before July 2027.

Longer horizons moved substantially. July 2027 coincident peak forecasts fell from **3,239 to 3,170 to 3,076 to 2,555 MW** over the four presentations. The most recent estimate is still 38% above July 2026.

## A different metric at Dominion

Use **billing demand** in Dominion's own load-serving territory. Take the prior year's forecast, then the first historical observation in the next year's filing after the target year. Do not use a current-year estimate as an observation.

| Year | Prior forecast MW | First reported actual MW | Latest history MW |
|---|---:|---:|---:|
| 2024 | 4,066 | 3,584 | 3,636 |
| 2025 | 3,882 | 4,237 | 4,237 |

Compare [2023 p. 9](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2023/20231018/20231018-item-03a---dominion-large-load-request.pdf#page=9), [2024 p. 6](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2024/20241025/20241025-item-03ai---dominion-data-center-large-load-request.pdf#page=6), [2025 p. 5](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2025/20250916/20250916-item-04ai---dominion-data-center-large-load-request.pdf#page=5) and [2026 p. 3](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5ai---dominion_energy.pdf#page=3). The 2026 number is still marked as a forecast.

[Dominion pp. 5–10](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20260929/20260929-item-5ai---dominion_energy.pdf#page=5) uses an average five-year ramp to demand of 63% of contracted capacity. For 2027 its capacity and coincident demand projections are 11,590 and 5,075 MW. The second figure includes sites still filling up. [Exelon pp. 1–2](https://www.pjm.com/-/media/DotCom/planning/res-adeq/load-forecast/exelon-documentation.pdf#page=1) also assumes a five-to-eight-year ramp and 70% utilization for large loads. Those assumptions can guide sensitivities. Neither yields an annual energy profile for US data centers.

**Limits.** Peaks, bills, capacity requests and annual energy cannot be summed across these series. Fewer new buildings can reflect timing, revisions or new definitions. These two examples were selected for publicly comparable tables. They do not measure nationwide completion, GPU installation or unmet customer demand. Compare the separate [Texas observations](texas.md).

[Source digests](utility-files.json) · [Extraction](utility_track.py) · [Values and revisions](utility-results.json) · [2027 scenarios](targets.md)
