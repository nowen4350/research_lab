# What does NOVEC's own history say about July 2027?

**Continuing NOVEC's recent growth puts the July 2027 data center peak at 2,198–2,473 MW, below the utility's 2,555 MW.** Compound growth over three years had the smallest average miss in the past three Julys and gives 2,440 MW. Three outcomes at one utility cannot show that it is the best method.

This is an exploratory comparison, chosen after all three outcomes were known. It leaves the [sealed test](targets-protocol.md) of 2,316 against 2,555 MW unchanged and adds no entry to it.

## Five simple forecasts

Each forecast uses the four latest July actuals printed in the report issued the year before the target. We score it against the first actual, in the following year's report. The input is coincident peak MW from the [saved report values](utility-results.json). The [utility study](utilities.md) links the source slides.

| Forecast | 2024 error, MW | 2025 error, MW | 2026 error, MW | Mean absolute error, MW | July 2027, MW |
|---|---:|---:|---:|---:|---:|
| No change | −241 | −338 | −463 | 347 | 1,850 |
| Repeat the last MW increase | +22 | −97 | −126 | 82 | 2,316 |
| Repeat the last growth factor | +149 | −25 | −18 | 64 | 2,473 |
| Add the mean increase of the last three years | −71 | −132 | −182 | 129 | 2,198 |
| Compound growth over the last three years | +78 | +23 | +44 | 48 | 2,440 |
| *Utility projection, for comparison* | −49 | +21 | +203 | 91 | 2,555 |

Errors are forecast minus actual. The first actuals were 1,049, 1,387 and 1,850 MW. The compound rule uses the geometric mean, (last / three years earlier)^(1/3).

The ranking is fragile. Leave out 2024 and repeating the last growth factor does best. Leave out 2026 and the utility does best, with a mean miss of 35 MW. Both fixed-MW rules fell short in 2025 and 2026 because the yearly increase kept growing, from 241 to 337 to 466 MW. Both growth rules assume that continues in proportion.

Subtracting the compound rule's three past errors from 2,440 gives 2,363–2,417 MW. That shows the size of past misses and is not a confidence interval. A 2027 increase outside recent experience would fall outside it.

## Did fewer centers explain the misses?

**Only in 2026.** Every year had fewer centers than the utility projected, but the MW miss changed direction. We split each miss into the number of centers and the average MW per center, sharing the overlap equally.

| July | Centers projected → actual | MW per center projected → actual | Actual minus projected, MW | From centers, MW | From MW per center, MW |
|---|---:|---:|---:|---:|---:|
| 2024 | 63 → 55 | 15.9 → 19.1 | +49 | −140 | +189 |
| 2025 | 74 → 67 | 19.0 → 20.7 | −21 | −139 | +118 |
| 2026 | 95 → 88 | 21.6 → 21.0 | −203 | −149 | −54 |

In 2024 and 2025, higher load per center offset most or all of the shortfall in centers. In 2026 it no longer did, and the count accounts for about three quarters of the miss.

Knowing the center count in advance would not have been enough. The true count times the last known MW per center missed by 80 MW on average, close to repeating the last MW increase. The utility's projected count times that same density missed by 58 MW, partly because counts that were too high offset densities that were too low. For 2027 that version gives 2,186 MW from 104 projected centers. It relies on a utility projection, so it stays outside the five forecasts.

This split is arithmetic. It cannot say whether larger buildings, faster filling or reclassified sites changed the average. Counts were also restated: July 2024 went from 55 to 59 to 58. On the 2026 report's figures the 2024 split becomes −85 MW from centers and +133 from MW per center, with the same signs.

## Limits

- Three targets share overlapping histories at one fast-growing utility. We tried five rules, so the smallest error is partly luck.
- NOVEC restates past values. Scoring against the 2026 report instead moves each mean error by less than 1.5 MW and keeps the order. The reports themselves could differ in definition.
- One July hour is not annual energy, connected capacity or national demand. Do not add this forecast to the [US scenarios](targets.md).
- None of the rules knows about connection dates, grid limits or customer plans.

The next evidence is the first reported July 2027 actual. A fair test of the compound rule would need its forecast sealed separately before then.

## Replay

These commands need only Git and the locked environment:

```sh
uv run --locked --offline python research/data-centers/meter.py
uv run --locked --offline python -m pytest -q research/data-centers/test_meter.py
```

Add `--show` to the first command to print the results. [Tests](test_meter.py) corrupt every projection and every other report to confirm that no forecast changes, and check that later restatements leave the original scores alone.

[Calculation](meter.py) · [Results](meter-results.json)
