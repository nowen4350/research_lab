# How much US data center capacity will open in 2027?

**Our estimate is 23.5 GW of whole-facility power.** We get 21.8 GW if the recent slowdown in completions persists and 28.9 GW if the earlier pace returns in January. A 30 GW year is within reach if work speeds up. The forecast turns mainly on buildings already underway.

These are models of **newly operating buildings**. They cover conventional and AI data centers together. Each building contributes its full facility rating, including cooling, once. The [tracker's definition](https://www.cleanview.co/data-dictionary/cleanview-data-dictionary.pdf#page=1) requires power and installed equipment. An energized shell can precede that point. Neither operating status nor facility rating tells us how many GPUs are serving work.

[Calculation](construction.py) · [Results](construction-results.json) · [How we will score it](construction-protocol.md) · [Replay](README.md#construction-replay)

## What the stock of unfinished buildings tells us

[Cleanview's satellite review](https://newsletter.cleanview.co/p/data-center-construction-just-slowed) dates the start of vertical construction for individual buildings. We reconstructed its monthly starts through October 2026 and checked them against a separate quarterly chart. Our forecasts use no analyst estimate of 2027 openings.

| Whole-facility capacity | GW |
|---|---:|
| Under construction in October 2025 | 30.60 |
| Began construction over the next 12 months | +38.34 |
| Under construction at the later snapshot | −58.00 |
| **Implied exits from construction** | **10.94** |

That last line is a balance. Cancellations, reclassifications, revisions and changing coverage can all affect it. The later stock is labelled “today” on a November 13 chart. We align it to October month-end because the last start month is October. Moving it to November month-end with one modeled month of starts changes our main estimate to **24.7 GW**. Neither date is certain.

### The calculation

Let $s_t$ be GW starting in month $t$, and $p_d$ the fraction of starting GW that takes $d$ months to enter service. A building started in January with a 12-month delay opens the following January. With the same mix of delays for each start month,

$$
B_t = \sum_d p_d \sum_{a=0}^{d-1}s_{t-a}, \qquad
O_t = \sum_d p_d s_{t-d}.
$$

$B_t$ is unfinished GW at month-end. $O_t$ is GW opening that month. For example, a fixed 24-month delay leaves 56.5 GW unfinished at the cutoff and puts the 20.3 GW started in 2025 into service in 2027. Longer delays leave more of the recent surge unfinished.

1. Start with a lognormal distribution of months, rounded to the nearest month and clipped to 6–48 months. We use relative spread $9.78/19.77$ from 48 larger projects with completion records in [Brandsaas et al., Table 1B](https://www.federalreserve.gov/econres/feds/files/2025109pap.pdf#page=13). The log-scale standard deviation is $\sqrt{\log(1+(9.78/19.77)^2)}$. Transferring that spread from project counts to MW, across differing definitions of start and completion, is an assumption.
2. Solve for the location that gives 58 GW unfinished. The mean delay after clipping is 26.0 months. Extend starts at their trailing 12-month average of 3.19 GW per month.
3. Sum monthly openings in 2027. The four quarters contribute **4.69, 5.46, 6.27 and 7.05 GW**. We get 22.42 GW from starts through October and 1.05 GW from subsequent starts. At the strongest recent monthly pace for every subsequent month, the total only rises to 23.95 GW.

Halving or doubling the assumed relative spread gives 22.06 and 23.24 GW. A wider 1–60 month window gives 23.64 GW. These checks change one assumption at a time. They cannot measure error from missing facilities or from using forecasts to assign building ratings.

### How strong is the timing assumption?

**It fails an important check.** Fit only the October 2025 stock, then give the model the actual subsequent starts. It would leave 54.46 GW unfinished a year later, 3.54 GW below the published 58. Even the most favorable fixed mix in the 6–48 month range reaches just 56.93 GW. This is a retrospective check of stock consistency. One month's timing or coverage differences could explain part or all of the mismatch.

We therefore keep the simple forecast as a benchmark and fit a [second model](completion_rate.py) to both stocks. Start with the earlier distribution. For each age, let $q$ be the conditional fraction still building a month later. Replace $q$ by $q^k$ from November 2025. A smaller $k$ leaves more MW unfinished. Solve for the multiplier that fits 58 GW, then keep it through December 2026. Vary only the multiplier from January 2027.

| Assumption from January | Multiplier on monthly cumulative hazard | 2027 operating additions |
|---|---:|---:|
| Recent slowdown persists | 0.667 | 21.81 GW |
| Return to earlier pace | 1.000 | 28.87 GW |
| Solve for the 30 GW target | 1.061 | 30.00 GW |

In this model the target requires a roughly **59% increase** in the hazard relative to the recent fit, about 6% above the earlier one. For example, where the old monthly completion chance was 10%, the recent fit gives 6.8% and the target calls for 10.6%. This is a change in the conditional chance of finishing at a given age. It does not require 59% more workers. The model still forces completion by month 48. Moving the second observation to November changes the first two scenarios to 24.05 and 27.45 GW.

Another way to reach 30 GW is to bring forward 6.54 GW. The simple model assigns 19.71 GW of today's backlog to 2028. Bringing the first three months of those openings into 2027 would get us to 29.39 GW. Four months would give 31.22 GW. This assumes no other job slips and counts the accelerated buildings only once.

## What is mathematically bounded?

Hold the October placement, start series, future start rate and 58 GW stock fixed. **Every common mix of integer delays from 6 to 48 months gives 18.29–27.30 GW.** This range allows arbitrary delay distributions, including two separate peaks. It is conditional on a stable mix. It gives no probability of success, and the second model deliberately relaxes that condition.

For each of 43 delays, calculate its backlog $B_d$ and calendar openings $Y_d$. A mixture traces the convex hull of those points. At backlog 58, test each pair straddling 58. The extreme values are attainable, and the code checks that each supporting line also bounds every other point. The upper pair uses delays of 13 and 39 months. Widening the window to 1–60 gives 17.18–28.07 GW.

A [Lean proof](../../proofs/Studies/Construction.lean) verifies a simpler bound. Python checks $72B_d + 100Y_d \le 6925$ on every permitted delay using rational arithmetic. Nonnegative weights summing to one preserve that inequality. At 58 GW it gives $Y \le 27.49$ GW. The sharper 27.30 result comes from the pair calculation. Neither bound survives arbitrary changes in the pace of construction.

## Can the electricity system keep up?

Assume openings spread uniformly inside each month, then a linear rise from zero to 80% of facility rating over 12 months. Count the **change** in annual use from 2026 to 2027, including buildings that opened earlier. The simple forecast gives the following breakdown.

| Buildings opened in | Additional 2027 electricity |
|---|---:|
| 2025 | 12.88 TWh |
| 2026 | 67.03 TWh |
| 2027 | 23.76 TWh |
| **Total** | **103.67 TWh** |

The ramp and draw are scenarios. With a year-long ramp to 50%, growth falls to 64.80 TWh. With immediate 80% draw it rises to 128.43 TWh. The 2027 openings by themselves would use about 164 TWh in a full mature year at 80%.

The separate [fleet model](next-supply.md) gives 91.88 TWh extra net generation, or **87.29 TWh** after 5% losses. Taking all scheduled dates literally gives 109.78 TWh delivered. Those two assumptions put the same 103.67 TWh demand estimate on opposite sides of the comparison. The adjusted model missed year-to-year generation changes by 64.9 TWh on average over five tests. It tracked changes in the fleet more closely than actual dispatch.

For a stress test, assume all the extra load buys from the grid, no changes in other consumption or imports, no closures and no replacement of older computing. The simple scenario uses the entire adjusted increment at a mature draw of **67.4%**. In the two-snapshot model hitting 30 GW, the corresponding threshold is 69.6%. That model has fewer earlier openings, so a larger 2027 build can still add less electricity. These thresholds cannot establish a shortage or firm service. Extra dispatch at existing plants, onsite generation, transmission limits and local peak hours could change the result.

The most useful next observation is a dated list of buildings that moved from construction to operation with their original GW, including cancellations and revisions. Meter readings by building age would independently test the load calculation. The [Northern Virginia comparison](meter.md) illustrates why a count of buildings leaves material uncertainty about peak demand.
