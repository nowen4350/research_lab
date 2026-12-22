# Ten more Decembers favor the original queue

The adjustment learned from December 2013 **lost to the original rule in eight of ten years**. At equal weight per year it lost 1.26 points per 100 schedules. Its worst and best possible mean differences after completing missing arrivals were −1.28 and −1.23. Excluding 2020 left a loss of 1.02. The extra calibration failed the [advance test](years-protocol.md).

We [froze the ten schedules](https://github.com/nowen4350/research_lab/commit/a8c092c) after examining [2014](switches.md). We held both 2013 fits fixed throughout 2015–24. Each rule chose 17,938 updates across 72,219 reporting-carrier schedules from the same three origins to the same eight destinations. A miss cost three times a false alarm. We charged 0.05 for every reservation. These illustrative scores measure historical alert decisions only. Carrier mix, reporting coverage and disruption levels can change.

## What Boston changes

Positive differences favor the adjusted rule. Units are net points per 100 schedules remaining. Omitting a destination leaves reservations fixed.

| December | Schedules | Adjusted minus original | Without Boston |
|---|---:|---:|---:|
| 2015 | 6,589 | −0.38 | +0.69 |
| 2016 | 6,427 | −1.24 | +0.39 |
| 2017 | 6,601 | −1.23 | −0.69 |
| 2018 | 8,427 | −1.99 | −0.67 |
| 2019 | 8,638 | +0.24 | +1.16 |
| 2020 | 3,295 | −3.37 | −4.05 |
| 2021 | 8,046 | −1.89 | +0.32 |
| 2022 | 8,299 | +0.76 | +1.28 |
| 2023 | 7,733 | −2.96 | −1.45 |
| 2024 | 8,164 | −0.50 | +0.68 |

Removing Boston flipped four signs and raised the win count from two to six. The mean was still −0.23. Omitting each of the seven other destinations one at a time gave means from −1.75 to −0.81. A count of annual wins alone would miss the size of the occasional losses.

The adjusted queue beat random in eight years (mean +1.36, range −1.70 to +2.61), closest decisions in six (+0.07, −0.92 to +0.96) and no monitoring in all ten (+9.69, +7.20 to +11.14). Random uses exact daily inclusion probabilities. [All omission results](years-results.json) include the least favorable endpoint and year counts. The ranges describe these months and possible missing labels. They do not quantify uncertainty about future schedules.

## The gap between forecast and outcome

Across the adjusted queue the model expected 2,264 useful raises and 528 false raises. It got 1,892 and 666. It underestimated useful withdrawals (3,354 expected, 3,667 observed) and overestimated new misses (317 expected, 222 observed). The opposite errors partially offset. Of 1,239 schedules without a complete pair, 290 were in this queue. They earned no gross credit. Missing signals cannot change decisions, while known signals with missing arrivals contribute both possible labels to the bounds.

Next distinguish a stale destination effect from changes in the base delay rate by comparing a rolling city adjustment with an intercept-only update on separate months.

## Replay

With the [2013 files](README.md) and the [ten pinned BTS reporting-carrier archives](years-lock.json) cached, use the last line. Otherwise run both lines. The first fetches missing December ZIPs under the private transit directory. Both reconstruct the partitions. The second checks all forecasts before grading.

```sh
python research/transit/years.py --freeze --download | diff - research/transit/years-lock.json
python research/transit/years.py | diff - research/transit/years-results.json
```
