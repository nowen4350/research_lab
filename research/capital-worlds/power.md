# What can AI promise on an interruptible power contract?

**On the same eight US power systems, the worst hour improved while a larger four-hour service failed.** With limits and hardware fixed before looking at the later year, a 24 GW stream of flexible work could have met its deadline in January–November 2025. In the same months of 2026 it fell short by 4.9135 GWh over 33 hours. Eight GW that had to run immediately still fit. Three of five [transfer predictions](carry-plan.md) were right. The two misses were too pessimistic about immediate service.

This is a contract experiment on historical power demand. No utility promised these sites the connection. The counterfactual assigns every existing customer priority and lets a new user draw only under each area's old peak. Real generation, transmission, ramps, equipment failures, emergency reserves, electricity prices and customer responses could make the result better or worse. We cannot infer national spare capacity from the exercise.

[US results and repairs](carry.md) · [The China test](east.md) · [Advance decisions](#what-an-operator-can-promise-a-day-ahead) · [First protocol](power-plan.md) · [Checks](#checks)

## The national comparison

If code were free and a buyer ordered twice as many executions, the US would start with more installed data-center capacity. China added more generation in 2025. Either fact can tempt a forecast. Neither tells us that tomorrow's work can use that power.

| 2025 | China | US |
|---|---:|---:|
| Total gross generation, TWh | 10,505.74 | 4,519.79 |
| Change, TWh | +480.73 | +128.77 |
| Change from wind and solar, TWh | +465.08 | +97.56 |
| Installed data centers, GW of facility rating | 28 | 52 |
| IT portion, GW | 19 | 39 |
| Data-center consumption, TWh | 117 | 224 |
| Change in that consumption, TWh | +15 | +41 |
| IT portion of consumption, TWh | 80 | 173 |

The first three rows come from [Ember’s annual release](https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv). Use [gross generation](https://files.ember-energy.org/public-downloads/ember_electricity_data_methodology.pdf#page=10), including auxiliary consumption where reported, and its [China](https://files.ember-energy.org/public-downloads/ember_electricity_data_methodology.pdf#page=31) and [US](https://files.ember-energy.org/public-downloads/ember_electricity_data_methodology.pdf#page=91) source rules. China added 3.73 times as many TWh. The remaining rows use one [IEA facility series](https://iea.blob.core.windows.net/assets/3179f7f8-01f6-4dd6-bffa-c9f7b73f1dc9/KeyQuestionsonEnergyandAI.pdf#page=109) and [consumption series](https://iea.blob.core.windows.net/assets/3179f7f8-01f6-4dd6-bffa-c9f7b73f1dc9/KeyQuestionsonEnergyandAI.pdf#page=110) including conventional computing. Divide the two increases and the results are 3.1% in China and 31.8% in the US. This is a scale comparison across series. No causal allocation of generation follows. Annual capacity factors near 48% and 50% do not identify a continuous power right or the hours when servers are unable to run.

There is a large disagreement. An [NEA-hosted account](https://www.nea.gov.cn/20260717/6ba0fac6398740758e0f0de19ef8d27e/c.html) reports about **170 TWh** of 2025 Chinese data-center electricity. [Another account](https://www.nea.gov.cn/20261023/975015cebc4c41cfb1171e8c4e5945f4/c.html) calls it computing centers. They may share an underlying source. Relative to [national end use](https://www.nea.gov.cn/20260121/715f79826488476a9162da7c8bd77c80/c.html) of 10,368.2 TWh it is about 1.64%. That differs from the IEA number by 53 TWh, equivalent to 6.05 GW averaged over a year. Combining 170 with a previous IEA year would fabricate a growth rate. Facility definitions, estimated utilization, off-grid coverage and IT versus whole-site boundaries need reconciliation. The 170 figure even exceeds 19 GW of IT running all year, which is possible for whole facilities.

At the [2025 summer news conference](https://www.nea.gov.cn/20250731/83ffa46373ec42dd99e0e3271028c151/c.html) the national maximum was 1,508 GW. [By July 2026](https://www.nea.gov.cn/20260731/d742990704f54ce280b3aab5ba7cdd03/c.html) the reported high was 1,553 GW, up roughly 45 GW. The annual [China Electricity Council summary](https://www.chinapower.org.cn/detail/460068.html) reports 3,896.64 GW of generation capacity at end-2025 and warns of regional summer pressure. Those figures cannot be subtracted to compute a connection allowance. [Inner Mongolia’s energy bureau](https://nyj.nmg.gov.cn/zwgk/zfxxgkzl/fdzdgknr/jytabl/202606/t20260602_2910924.html) describes an 83% green share through electricity trading in western Inner Mongolia's computing sector, two registered long-term contracts through April and a proposed distribution scheme for Horinger. An energy certificate or a proposed line cannot establish delivery in a particular hour. The [US turbine and connection evidence](../data-centers/power-gate.md) faces a related timing problem.

## What an operator can promise a day ahead

In the [first protocol](power-plan.md) each balancing authority has a local job using 5% of its 2024 peak every hour. Serve all or none for one hour. A useful and reliable service delivers at least 8,322 of 8,760 requests, with no more than eight broken promises. These thresholds were chosen here. A declined request reduces deliveries. An accepted request that cannot be filled also counts as a miss. We observe the demand trace even after rejection. This is an unusually informative setting compared with [selective transactions](../trade-stop/selection.md).

[EIA-930](https://www.eia.gov/electricity/930-content/about.html) has day-ahead demand forecasts and later adjusted demand. Perfect foresight checks the realized demand plus the job against the cap. The basic advance rule substitutes forecast demand. The buffered rule adds the nonnegative 99th percentile of 2024 demand minus forecast, calculated locally before scoring. Missing forecasts mean decline. Missing demand cannot earn a completion. Values below are successful and missed commitments. The perfect column counts hours with no delivery, including missing observations. The run counts consecutive confirmed failures to fit.

| Authority | 2024 cap GW | Perfect hours lost | Longest run | Basic delivered / missed | Buffered delivered / missed |
|---|---:|---:|---:|---:|---:|
| CISO | 47.571 | 0 | 0 | 8,712 / 0 | 8,659 / 0 |
| ERCO | 85.544 | 82 | 6 | 8,593 / 7 | 8,348 / 0 |
| ISNE | 24.255 | 33 | 7 | 8,724 / 2 | 8,679 / 0 |
| MISO | 118.635 | 51 | 8 | 8,665 / 6 | 8,600 / 0 |
| NYIS | 28.990 | 78 | 11 | 8,677 / 27 | 8,613 / 0 |
| PJM | 153.121 | 57 | 10 | 8,668 / 11 | 8,524 / 1 |
| SWPP | 54.247 | 59 | 7 | 8,490 / 2 | 8,173 / 0 |
| TVA | 34.351 | 5 | 5 | 8,741 / 0 | 8,682 / 0 |

All eight had at least 99% forecast and demand pairs in both years. All eight hit 95% with hindsight, two missed at most eight hours, and seven had an interruption exceeding four hours. The basic rule qualified six and the buffered rule seven. Four of five US calls met the [locked criteria](power-lock.json). I predicted at most four successes for the basic rule. Both [Chinese calls](east.md#national-check) met their criteria, bringing the first result to six of seven.

The threshold matters. With the looser 95th percentile all eight qualify. At 99.9% just five do. SWPP's delivered count falls from 8,342 to 7,452. In NYIS the extreme buffer is 17.753 GW against a cap of 28.99 GW, leaving only 46 deliveries. Examine data quality before relying on extreme forecast residuals. Two adjusted NYIS hours in 2025 are zero. The 2024 comparison using the 2023 cap yields five basic and eight buffered qualifiers. These sensitivities were added after scoring.

## Who sees the forecast

EIA says forecasts are typically public by 11 a.m. Eastern **on the day of service**. Operator access can precede public access. No archived file shows what a specific buyer knew when committing. Replacing F by the adjusted demand one week earlier at the same fixed clock hour leaves two basic and one buffered qualifiers. Estimate that rule's own margin with the first 168 training hours omitted. It is a weak comparator with possible revisions. The results do not measure the value of buying a particular feed.

Holding old demand fixed also assumes the operator does not raise the connection price, move a different customer's work or curtail a site after seeing the new customer. An invitation to bid can itself select the most difficult hours. The next test needs first-issued forecasts, dispatch instructions, utility and customer meter traces, orders declined by both sides, idle draw and actual jobs late. A five-minute or second-scale measurement may show failures hidden by hourly averaging.

## What counts as usable capital

One working hypothesis for [capital reproduction](reproduction.md) is that a free design can turn physical inputs into functioning investments faster. The service attached to the design has to be available at the required time. [Mobile batch work](carry.md#how-much-does-time-buy) has a much larger feasible set than real-time work. In the 2025 exercise, adding four hours of waiting multiplies guaranteed throughput by 2.89. If service efficiency doubles but the task mix moves from all four-hour work to all immediate work, the resulting 17.19 units still fall short of the former 24.86. This holds job quality and the conversion between units fixed. The old service remains feasible if customers still want it. The change in task mix is a demand scenario.

The [robot coverage comparison](execution.md) assumes deliverable compute, including a fraction available to the new task. A claimed national multiplier needs geographically matched power, compatible processors and jobs at a common deadline. Multiplying either annual energy figure by [modeled chip arrivals](execution.md#what-arrived) would count two complementary inputs as independent multipliers.

## Checks

Run `just verify-grid` from the repository root with the locked environment. This checks the two [sets of calls](power.json), [shortage histories](power-panel.json), [compressed US cycles](power-cycles.json), [120 exact schedules and upper bounds](window.json), six peak histories and 12 tests. The [controller](power.py) reconstructs verdicts. [Rule tests](test_power.py) include 1,820 small allocation problems. [Queue tests](test_window.py) compare to 5,808 all-interval checks and 6,912 enumerated prefix decisions. All clock labels follow fixed Pacific standard time for US data and workbook timestamps for China.

Run `just verify-grid-data .local` with the [36 digested inputs](power-evidence.json) in `.local/power-paths/work/`. [Extraction](power_records.py) checks 69 passages, 274,560 US authority-hours, 272,304 modeled Chinese province-hours and six annual series. Seven EIA files match the [earlier study](../data-centers/hourly.md), plus the later file through November 2026. The ledger includes 46 local searches with 28 empty, evidence gaps and the source vintage. The two protocols are retrospective and partly sighted. The first was sealed at `7835ab6` and the transfer at `75e9317`.

Run `just verify-proofs` to rebuild the library and [reader](../../proofs/CheckGridService.lean). The reader checks 13 named rows. The [service](carry.md#what-is-proved) and [allocation](east.md#what-is-proved) notes distinguish the formal results from the extraction and historical examples.

[Release grid-v1](../../releases/grid-v1.json) pins the twelve calls, hourly and regional examples, proofs and 36 inputs. With the [restored archive](../../releases/), run `just replay grid-v1 grid`, `just replay grid-v1 grid-data`, `just replay grid-v1 knowledge` and `just replay grid-v1 cached-grid proofs/.lake/packages`.
