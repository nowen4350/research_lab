# When a broken air conditioner stays broken

**In the preliminary 2024 US survey, 6.88 million households reported losing cooling after a breakdown they could not afford to fix.** About two million of the households reporting that problem alone went without cooling for at least 30 days. A shortage can matter through price and delay even while most installed equipment keeps working. The survey records affordability under existing conditions. It cannot turn a [shipment shortfall](cooling.md) into a forecast of outages.

[Protocol](service-protocol.md) · [Survey estimates](survey.json) · [Estimator](survey.py) · [Supply chain](factories.md)

## What we tested

Use all 16,676 observations in the [EIA 2024 RECS preliminary release](https://www.eia.gov/consumption/residential/data/2024/index.php?view=microdata), public file v1. The older [2020 release](https://www.eia.gov/consumption/residential/data/2020/index.php?view=microdata), v7, contributes 18,496 observations to a separate comparison. We knew the earlier equipment tables and both codebooks. [The decisions](service_rules.py) and [digests](service-lock.json) were fixed before scoring either microdata file. The three tests concern 2024 only.

| 2024 responses | Unweighted households | Millions, weighted | Standard error, millions |
| --- | ---: | ---: | ---: |
| Could not afford a repair or replacement after breakdown | 774 | 6.879 | 0.289 |
| Electricity disconnected for inability to pay | 174 | 1.544 | 0.127 |
| Both | 29 | 0.261 | 0.050 |
| Breakdown problem alone | 745 | 6.618 | 0.291 |
| Breakdown alone and at least 30 days without cooling | 238 | 2.002 | 0.165 |

1. **Income gradient passed.** Below $20,000 versus at least $100,000 the raw breakdown-affordability rates were 10.32% and 2.24%. Give both groups the national distribution of dwelling type crossed with cooling degree days and the rates become 11.36% and 2.26%. The ratio is **5.03** (SE 0.63), above three. All households are in the denominator. Tenure, wealth, building quality, age and repair markets remain different.
2. **Reason for loss passed.** The breakdown-to-disconnection ratio was **4.46** (SE 0.40), above two. Both counts include respondents who named both causes. A grid outage or a repair someone could afford is outside this comparison.
3. **Duration failed.** Among those naming the breakdown problem alone, **30.25%** (SE 2.06 percentage points) reported at least 30 days, below the predicted half. `NOACDAYS` counts reported days without cooling. It does not identify continuous repair waits or the specific cause of each lost day.

The three comparable 2020 figures were 5.55, 5.53 and 34.18%. Using only 2024 responses without imputation on the two reasons, the second figure is 4.50. Excluding imputation on duration as well gives 30.52% for the third. This sensitivity changes the population.

For both surveys, use `NWEIGHT`, recompute every statistic including the cell weights with each of 60 replicate weights, then take the square root of 59/60 times the sum of squared differences from the full estimate. See the [2024 guide, p. 10](https://www.eia.gov/consumption/residential/data/2024/pdf/How%20to%20Use%20the%20RECS%202024%20Microdata%20File.pdf#page=10) and [2020 guide, p. 7](https://www.eia.gov/consumption/residential/data/2020/pdf/microdata-guide.pdf#page=7). The four cells cross `TYPEHUQ` 4–5 versus 1–3 with `CDD65` at or above 1,500 versus below. All have both income groups. Smallest 2024 cell sizes are 262 and 246. See the [2024 codebook](https://www.eia.gov/consumption/residential/data/2024/xls/2024%20RECS%20Codebook%20for%20Public%20File%20v1.xlsx) and [2020 codebook](https://www.eia.gov/consumption/residential/data/2020/xls/RECS%202020%20Codebook%20for%20Public%20File%20-%20v7.xlsx) for income bands, response and imputation flags. Thresholds apply to point estimates. No significance test promotes the ratios to structural parameters.

## How much equipment is already installed?

The earlier survey supports a narrower check. In 2020, 26.05 million households reported at least one window or wall unit and 21.43 million used one as their main equipment. Counting four or more as four gives 48.27 million units. About 8.22 million households reported exactly one such unit as their main equipment and no auxiliary type. Of these, about 396,000 reported the breakdown affordability problem (4.82%, SE 0.64 percentage points). The question does not identify which machine failed.

The [national](https://www.eia.gov/consumption/residential/data/2020/hc/xls/HC%207.1.xlsx), [income](https://www.eia.gov/consumption/residential/data/2020/hc/xls/HC%207.5.xlsx) and [climate](https://www.eia.gov/consumption/residential/data/2020/hc/xls/HC%207.6.xlsx) tabulations provide cross-checks. The 2024 preliminary file has no corresponding equipment identifiers for this comparison. [DOE's room AC analysis, p. 81](https://www.energy.gov/sites/default/files/2023-03/rac-ecs-fr.pdf#page=81) uses an average life of nine years. The [2023 ENERGY STAR report, p. 6](https://www.energystar.gov/sites/default/files/2024-11/2023%20USD%20Summary%20Report%20Revised%20102524_508.pdf#page=6) lists 2.486 million certified room AC shipments and a 49% share. Neither can supply a failure age distribution, same-year installed inventory or a mapping of the wider tariff classes to replacement purchases.

A credible household model needs the same geography, equipment type, breakdown date, part availability, repair quote, completed service and access to another unit. Measure the fraction still without cooling at 7 and 30 days in a supplier disruption versus a similar period without one. A fall in import counts alone leaves those probabilities unknown.

[Replay and archived inputs](README.md#replay)
