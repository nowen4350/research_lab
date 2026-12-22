# How much of a generator schedule materializes?

**In November 2026, 323 of 552 planned generating units were confirmed operating. They represented 64.6% of scheduled nameplate MW.** These are US power projects for all customers. No assignment to data centers is observed.

## The test

The [protocol](grid-protocol.md), [code](schedule.py) and [forecast digest](grid-lock.json) were committed together at `5932d53` before scoring November 2026. For each December plan, take the positive nameplate MW scheduled for January–November of the following year. Look for the same plant ID, generator ID and energy source, uniquely reported operating (OP) in November. Storage has a separate denominator. Keep original planned weights even if a generator changes size.

| November vintage | Eligible units | Confirmed units | Scheduled GW | Confirmed GW | GW reporting a start by their original month |
|---|---:|---:|---:|---:|---:|
| 2023 training | 473 | 265 | 33.61 | 21.67 | 7.15 |
| 2024 training | 506 | 302 | 39.81 | 24.48 | 10.15 |
| 2025 training | 548 | 366 | 34.48 | 22.39 | 10.99 |
| **2026 test** | **552** | **323** | **46.80** | **30.25** | **13.16** |

The last column uses the operating date reported in November. That includes 0.74 GW dated before 2026. December files are published with a lag. This tests archived vintages, with no claim that January outcomes were secret at publication.

For 2026, 15.60 GW remained planned and 0.95 GW lacked a match. A missing key can reflect a reporting change. Of the confirmed 30.25 GW, 30.19 GW retained at least 90% of planned size. At November ratings, the confirmed units totaled 30.14 GW. Separately, 132 of 214 storage units were operating, 12.66 of 19.44 GW. Adding those MW to generation would count discharge without charging.

## Does reported progress help?

| Forecast on the 470 test plants | Predicted GW | Forecast minus confirmed GW | Brier score, lower is better |
|---|---:|---:|---:|
| All scheduled units | 46.803 | +16.557 | 0.354 |
| Historical operating share | 29.729 | −0.518 | 0.229 |
| Historical share by stage | 29.953 | −0.294 | 0.199 |

Each Brier score averages the squared error of the operating probability, weighted by December nameplate kW. **The stage test passed.** Relative to pooled history the difference was −0.0296, with a 95% paired interval of −0.0519 to −0.0078. Against the schedule it was −0.1547 (−0.2283 to −0.0866). The 2,000 resamples keep units at a plant together. These intervals condition on one year and one fitted model. They leave uncertainty across years, regions and reporting changes unresolved.

The strongest distinction was whether construction had started. The operating shares were 8.2% for earlier or other stages, 74.2% for U, and 70.5% for V or TS. The last two reversed order. Solar accounted for 32.08 GW of plans and 18.02 GW confirmed. Wind reached 7.69 of 8.82 GW, and gas 4.46 of 5.78 GW.

Dropping keys seen in training kept 420 test units. Stage still improved Brier score (0.171 versus 0.217) but **missed total capacity by more**, 2.59 GW versus 2.10 GW. Choosing individual projects and estimating a national total are different decisions.

## Reverse the denominator

After scoring, we asked how much of the final supply was already on a list. This [second analysis](pipeline.py) is exploratory. Hold the **same 37.13 GW** fixed in every row. These are generators with an operating date in January–November 2026 still reported OP that November, weighted by November nameplate. Count matches in each older Planned sheet even when it predicted a different date.

| December plans | Matched GW by unit and fuel | Share of final 37.13 GW | GW without even a plant ID on that plan list |
|---|---:|---:|---:|
| 2022 | 3.90 | 10.5% | 33.11 |
| 2023 | 14.15 | 38.1% | 22.69 |
| 2024 | 21.10 | 56.8% | 15.69 |
| 2025 | 31.74 | 85.5% | 5.24 |

Only 29.40 of the 31.74 GW with a December 2025 match also had a positive plan due inside that window. The forward test includes some starts subsequently dated earlier, and uses December MW.

Allow the start window to grow with the horizon as a second check. Of 156.17 GW with reported starts from January 2023 through November 2026, 59.64 GW (38.2%) were on the December 2022 list. Over that interval, 59.78 of 114.35 **originally scheduled** GW were confirmed. Both late projects and later additions matter. Short development times, identifier changes, reporting thresholds and incomplete early plans can all affect these comparisons. The same final year underlies all rows.

Use the [forward results](grid-results.json) and [reverse results](pipeline-results.json) to interrogate a plan. Applying one year's completion percentage as a haircut to the [2030 supply calculation](energy.md) would lose the new entrants. The [EIA inventory](https://www.eia.gov/electricity/data/eia860m/) is preliminary and covers plants with at least 1 MW combined nameplate. The separate territory sheets are excluded. See [replay](README.md#replay).
