# Can a data center sell reliable work on an interruptible connection?

27 December 2026 UTC. A fixed site wants to make firm one-hour promises one day ahead. Start with a deliberately hard physical contract. Give existing customers priority up to the highest hourly draw delivered anywhere in the **same balancing authority** during 2024. In 2025 allow new computing only below that fixed threshold. Keep the prevailing generation mix, response of old customers and network outside the model. This is a test of fitting under a load ceiling. The previous peak tells us neither what a grid can supply today nor which customers can connect.

## What I have seen

The lab previously extracted hourly solar and wind from these [EIA archives](../data-centers/hourly.md). I know of new peak records and warm-weather load concerns, the file formats, the first row in July 2025, and the broad US construction scenarios. I inspected missingness and reporting authority identifiers in 2023. I have not computed or read 2024–25 hourly forecast errors, the curtailment counts, the scores below or a ranking of the regions. This test is retrospective. Original release-time vintages of the day-ahead forecasts are unavailable. Assume the archived forecasts were known at decision time and test that assumption separately.

In China I have read 2024 annual electricity and peak information, a general description of the national peak duration, the workbook structure and the paper's method. I have not examined the load values or a computed peak in that workbook. This is a separate check on the adequacy of a reconstruction.

## Fixed US test

Use all of CISO, ERCO, ISNE, MISO, NYIS, PJM, SWPP and TVA in [EIA-930](https://www.eia.gov/electricity/930-content/about.html). These eight include the regional system operators plus TVA. Use the prior study's Pacific standard clock with hour endings. Test all 8,760 hours of 2025. Use adjusted demand D, the day-ahead forecast F, 2024 peak P and computational load P/20. A one-hour job either gets all that power or fails. No storage, preemption, backup or relocation. Every hour has a new request. Observe D even when declining. A missing F means decline, a missing D cannot count as completed and counts as a miss if accepted. Reject duplicate or absent rows. Require 99% complete pairs in both years for a region to qualify. Keep failed regions in eight-way denominators as no successes.

* Perfect information accepts exactly when D plus the job fits under P.
* The simple advance rule substitutes F for D. The buffered rule adds the positive part of the empirical 99th percentile (nearest rank) of D minus F across paired 2024 hours. Use the one-sided error in MW.
* A useful and reliable advance service delivers at least 95% of all 8,760 requests and fails at most eight accepted jobs. Score every authority equally. These thresholds are my choices, with no claim that an operator would agree to this contract.

## Five calls

1. With perfect foresight at least six authorities deliver 95% of requests.
2. Even with perfect foresight at most three deliver all but eight.
3. The simple advance rule is useful and reliable in at most four.
4. The buffered rule is useful and reliable in at least five.
5. At least six authorities have an uninterrupted stretch of more than four hours when the job would not fit even with perfect foresight. Require observed D throughout the stretch.

After scoring, vary the buffer, admission and backup, break down misses by date and compare with limits from other years. Report additional tests as exploratory. Deliverable capacity, generation availability and the speed of a turbine order remain separate questions.

## Two checks for China

Use the [31-region reconstruction](https://doi.org/10.6084/m9.figshare.29832701), calendar 2024. Aggregate aligned hours first. Normalize by the annual mean, then apply the [official annual energy](https://www.nea.gov.cn/20250120/4f7f249bac714e7693adecac996d742f/c.html) of 9,852.1 TWh across 8,784 hours to compare with 1,451 GW inferred from the [next year's press conference](https://www.nea.gov.cn/20250731/83ffa46373ec42dd99e0e3271028c151/c.html). Call a pass if the absolute difference is at most 3% of the published peak. Separately call a pass if 10 through 99 hours exceed 95% of the reconstructed maximum. This interprets a general [press description](https://finance.sina.com.cn/wm/2025-08-30/doc-infntvsn0219515.shtml) of dozens of hours. It is a loose plausibility test, with no annual count observed. Predict that the peak passes and the duration fails. Even two passes would leave subnational peaks, coincidence, the load boundary and hourly availability unverified.

The [lock](power-lock.json) records input and protocol digests and all seven calls before scoring. Retain misses. Do not fit either country's parameters to the other.
