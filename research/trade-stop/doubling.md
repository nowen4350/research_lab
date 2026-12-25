# What would have to double?

**Restoring lost imports and filling a larger order are separate jobs.** In the US experiment with direct trade stopped, meeting existing orders already requires 2.087 times recorded activity in textiles, apparel and leather. Doubling final machinery orders changes that ratio to 2.103. Almost all that textile constraint was there before the new order. The corresponding machinery requirement rises to 1.808 times its own baseline.

A plant survey asks a different and useful question. Even assuming that every supplier has all the materials and workers it needs, US heating and cooling equipment plants report an emergency ceiling about **1.36 times current production** in 2026 Q3. The two exercises use different populations and accounting units. A purchase decision needs a physical product test like [cooling](cooling.md) or [the shared materials budget](materials.md).

## Can existing factories do it?

The [Census 2026 Q3 workbook](https://www2.census.gov/programs-surveys/qpc/tables/2026/2026-qtr-table-final-q3.xlsx) reports actual production as a fraction `u` of each stated capacity. If we can retain fraction `r` of that capacity during a disruption, doubling actual production requires `r ≥ 2u`. This arithmetic needs a positive, comparable capacity base and an unchanged unit of account. It says nothing about how long it takes to get there.

| US industry or group | Full utilization | Emergency utilization ± one SE | Emergency ceiling per unit now | Additional share of emergency capacity needed to double |
| --- | ---: | ---: | ---: | ---: |
| Manufacturing | 75.5% | 61.7 ± 0.9% | 1.62 | 23.4% |
| Ventilation, heating, AC and commercial refrigeration (3334) | 80.7% | 73.7 ± 8.1% | 1.36 | 47.4% |
| Engines, turbines and transmission equipment (3336) | 73.9% | 59.1 ± 4.0% | 1.69 | 18.2% |
| Semiconductors and related devices (334413) | 78.6% | 76.7 ± 7.1% | 1.30 | 53.4% |
| Aerospace products and parts (3364) | 58.6% | 44.0 ± 3.6% | 2.27 | 0% |
| Rail, ships, boats and other transport (3365,6,9) | 59.2% | 52.0 ± 3.8% | 1.92 | 4.0% |

Every emergency row shown carries **c**, less than 50% coverage on the survey's weighted size measure. The last row cannot tell us how many ships a yard could complete. The aerospace point estimate clears the doubling test but adding two standard errors pushes utilization to 51.2%. For 3334, subtracting two still leaves 57.5%. That sector was at 52.5% in [2025 Q3](https://www2.census.gov/programs-surveys/qpc/tables/2025/2025-qtr-table-final-q3.xlsx), so a single quarter is a poor permanent ceiling.

Of 90 published manufacturing detail lines this quarter, 2 pass at normal full capacity and 17 at emergency capacity. Only 3 of 90 still pass with two standard errors added, 44 fail even with two subtracted, and 81 have low emergency coverage. Across seven quarters from [2025 Q1](https://www2.census.gov/programs-surveys/qpc/tables/2025/2025-qtr-table-final-q1.xlsx), 12–21 of 89–90 published lines pass at the emergency point estimate. These are unweighted counts of categories. Two standard errors is a sensitivity check. It does not cover nonresponse bias, joint uncertainty or changed product mix.

The [survey definition on page 5](https://www2.census.gov/programs-surveys/qpc/technical-documentation/questionnaires/mqc2.pdf#page=5) asks about sustaining emergency production for at least a year. It allows reconditioning, near-continuous shifts, more subcontracting and a changed product mix. Both plant and suppliers get adequate labor, materials and utilities. That assumption removes precisely the shortage we want to study. Recheck a claimed ceiling with completed units of the same type, shift rosters, qualified parts and lead times.

In Table 3b of the same workbook the denominator is weighted plants checking **at least one** reason for below-full operations. In machinery (333), 70.8% checked insufficient orders, 34.7% labor, 18.0% materials and 12.9% equipment. The share naming labor or materials lies between 34.7% and 52.7% before sampling error because the answers can overlap. In transportation equipment (336) the analogous range is 32.1–55.7%. This cannot be read as a fraction of lost output.

China's [NBS release](https://www.stats.gov.cn/sj/zxfb/202610/t20261019_1965611.html) and [official English version](https://www.stats.gov.cn/english/PressRelease/202610/t20261020_1965659.html) report Q3 manufacturing utilization of 73.3%, general machinery 79.6%, specialized machinery 77.7% and electrical equipment 72.9%. The notes describe sustainable production with inputs assured, measured by value. These are reviewed [transcriptions](published-rates.json). There is no matched emergency question here. None of those percentages identifies spare export capacity in a particular part.

## What would every supplier have to deliver?

Use the [2024 accounts and assumptions](economy.md). Hold surviving foreign flows fixed, let domestic sectors expand freely and allow surplus to go unused. Keep every existing final order. In each experiment add a second copy of **one** class of domestic final orders, including its originally imported portion. Intermediate orders grow with output. No single percentage increase is imposed across sectors.

| Final order doubled | US activity of that class with trade | US after stop | China with trade | China after stop |
| --- | ---: | ---: | ---: | ---: |
| C24 basic metals | 1.062 | 1.141 | 1.014 | 0.987 |
| C27 electrical equipment | 1.719 | 1.968 | 1.296 | 1.239 |
| C28 machinery and equipment n.e.c. | 1.760 | 1.808 | 1.552 | 1.531 |
| C30 other transport equipment | 1.591 | 1.575 | 1.650 | 1.675 |

Ratios are to the original industry's gross output in the same year. Much of a basic metal producer's sales already goes to intermediate users. Doubling a small final order can cost little beside those sales. Losing export customers can also free more supply than the new order absorbs. The 0.987 entry is possible even while **15 other classes** need expansion.

In the US after the stop, preserving existing final orders requires expansion in 43 positive-output classes. Doubling C28 takes that to 50, with electrical equipment at 1.322, basic metals at 1.239 and computers, electronics and optics at 1.227. In China the corresponding counts are 13 and 57. Differences in mix, foreign commitments and statistical treatment all matter. These are same-year accounting requirements under fixed recipes. They cannot rank engineering skill or substitute for a component inventory.

There is a useful accounting failure here. In China's C28 experiment after the stop, class T (households as employers and own-use activities) needs about 0.05962 million euro-equivalents despite zero recorded domestic output. Even tiny positive needs defeat a uniform multiplier on zero. This problem also occurs with trade. Investigate the row boundary and allow a new supplier before interpreting it as a physical constraint. The table still gives the activity requirement **if** the missing level can be supplied.

## How we check the lower limits

Let `A ≥ 0` be the input recipe, `d` final orders plus surviving exports less surviving imports. Adequacy requires `x ≥ 0` and `x ≥ A x + d`. Signed net orders matter. Starting at zero and applying `max(0, A x + d)` component by component gives successive lower bounds on every adequate plan. Any vector that covers its own next step is a feasible upper plan. A fixed inverse alone can give negative activity.

- [mobilize.py](mobilize.py) iterates and checks an upper correction using the nonnegative inverse and the positive residual. [certificates.py](certificates.py) independently uses integer input tables and directed division at a scale of 10¹². It checks the upper plan directly and bounds all 20 cases. Positive-output ratios span at most seven grid units. A zero base uses thousands of current-year euros as its unit. Numerical precision says nothing about errors in the data.
- [OrderFloor](../../proofs/ResearchLab/Economics/OrderFloor.lean) proves `ordered`, `lower`, `rounded`, `grid_bound`, `correct`, `absent` and `twice`. They need nonnegative input coefficients, the stated rounding or covering inequalities and a positive capacity for division.
- [OrderLimits](../../proofs/Studies/OrderLimits.lean) applies `expansion` to the US C28 lower iterate at step 44, `no_multiplier` to China's T at step 60 and `hvac` to 737 tenths of a percentage point. [CheckTradeStop](../../proofs/CheckTradeStop.lean) checks the selected bounds, scales, steps and utilization in [market.json](market.json) and [plant.json](plant.json). The link from the raw table to those iterates remains a computational premise. Rebuild with [the study commands](README.md#replay).

A good next test would trace a second order through one matched product line, holding specification constant. Reject the fixed recipe for that line if a qualified redesign, a changed mix or measured inventories meet the order below the computed minimum. Record which supplier, if any, actually gained a second shift.
