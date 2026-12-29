# What steel will enter the US from China in January 2027?

**The six-month median calls for 5,170 metric tons of alloy steel, 2,248 of stainless and 28,240 of carbon.** The strongest simple historical forecast used exponential smoothing. A pooled model adding prices and other suppliers beat a seasonal repeat but lost to smoothing. Its nominal 80% intervals covered 70% of the primary cases. In 11 months when total imports held up as China fell, other suppliers' net gains matched only 48.5% of gross Chinese losses [within the same type and product group](#what-the-imports-can-tell-us).

[Protocol](trade_forecast_protocol.md) · [Forecast lock](trade_forecast_lock.json) · [Original scores](trade_forecast_results.json) · [Inputs](trade_forecast_inputs.json) · [Replay](#replay)

[Earlier releases and joint coverage](#what-if-we-had-a-fresher-report) · [Second protocol](trade_forecast_challenge_protocol.md) · [Additional predictions](trade_forecast_challenge_lock.json) · [Late scores](trade_forecast_challenge_results.json)

[Three specific products](#do-class-forecasts-transfer-to-products) · [Product protocol](trade_forecast_forms_protocol.md) · [Product lock](trade_forecast_forms_lock.json) · [Product scores and matching](trade_forecast_forms_results.json)

## A live test

“Official” in this study means the lab’s preselected forecast. Census publishes the observations used for scoring.

Use the [Census final steel supplement](https://www.census.gov/foreign-trade/Press-Release/steel_index.html), imports for consumption on a Census basis, unadjusted. Take China, first monthly Quantity column, metric tons. The official point and intervals were fixed by rule before scoring. The last three columns are competing point calls. [All seven methods' quantiles](trade_forecast_lock.json) are locked.

| January 2027 | Official | Middle 50% | Middle 80% | Seasonal repeat | Smoothing | Pooled |
|---|---:|---:|---:|---:|---:|---:|
| 2a Alloy | 5,170 | 3,760–6,148 | 3,041–7,424 | 3,831 | 6,106 | 4,853 |
| 2b Stainless | 2,248 | 1,595–2,643 | 1,336–2,990 | 2,353 | 2,374 | 2,124 |
| 2c Carbon (non-alloy) | 28,240 | 22,630–45,070 | 20,138–57,496 | 19,571 | 29,479 | 28,353 |

These intervals describe historical forecast errors, with no promise of nominal coverage. Summing the three points gives 35,658 tons against a 25,755-ton seasonal repeat. The sum of three medians need not be the median total. Do not add the endpoints.

**What would beat the strongest simple rule?** For the full weighted interval score in each class, the official call beats smoothing exactly when alloy is **at most 5,734**, stainless **at most 2,354**, or carbon **at least 40,615** tons, respectively. Carbon illustrates why a closer point can still lose. The official point is lower, but its upper interval reaches considerably higher. These [tested boundaries](trade_forecast_test.py) compare each pair of distributions separately. Score the three together by mean scaled loss, with no majority vote.

**Deadline and resolution.** Use information through December 27 Eastern, final data through October 2026 released December 8. Commit before the start of January Eastern. The [first lock](trade_forecast_lock.json) was committed December 29 at 05:19 UTC. The [Census calendar](https://www.census.gov/foreign-trade/schedule.html) lists January preliminary steel for **February 24, 2027 at 10 a.m. Eastern**. Record availability only. At the scheduled January FT900 release **March 9, 2027 at 8:30 a.m. Eastern**, capture the first available January *final* FT900A PDF. If late, stay pending. With a changed definition, stop and record the break. Keep the original capture and report corrections separately. [Resolution code](trade_forecast.py) reads the release date, checks the statistical month, country, classes, units, column order and rounding, hashes the PDF and scores the lock.

## What beat what

The [protocol](trade_forecast_protocol.md) was committed at `743d368`, the forecast hashes and January numbers at `15c0a7f`, in that order before scoring. This is a retrospective replay of public documents. Their general history and some examples were known. There are **60 primary origins**, January 2020 through December 2024, with three classes each. Treat classes and consecutive months as dependent. The [rolling fits](trade_forecast_model.py) use only the released prefix at the start of the 28th of the preceding month. At most t−3 is available. Inputs, training targets and calibration outcomes obey the same cutoff. Refit the direct regression for that gap. The latest 36 resolved forecasts per method and class supply multiplicative error quantiles.

Lower weighted interval score (WIS) rewards narrower intervals but charges for misses and median error. Scale each score by that class's last available 12-month mean, then give equal weight to each class and month. Absolute errors and 80% widths below are unscaled mean tons. Coverage counts include endpoints.

| Method | Scaled WIS | Mean absolute error | Inside 50% | Inside 80% | Width 80% |
|---|---:|---:|---:|---:|---:|
| Same month last year | 0.4303 | 7,026 | 75 | 123 | 23,093 |
| Last observation | 0.2969 | 5,651 | 76 | 126 | 16,460 |
| Damped trend | 0.3037 | 5,767 | 71 | 127 | 16,226 |
| Exponential smoothing | **0.2740** | 4,763 | 85 | 125 | 12,830 |
| Official six-month median | 0.2861 | 4,786 | 80 | 130 | 15,102 |
| Pooled regression | 0.2838 | 4,804 | 73 | 126 | 14,499 |
| Pooled without economic signals | 0.2994 | **4,725** | 76 | 123 | 16,050 |

The pooled model won 32 of 60 months against smoothing on scaled WIS but lost **3.57%** on the mean. Its gain ranged from −19.06% to +6.13% in the central 95% of 5,000 paired circular block resamples, drawing 12 consecutive months and selecting the best simple rule anew in each sample. The preset minimum gain was +5% with a positive lower endpoint. Coverage also failed the 72–88% gate. All five simple methods undercovered at 80%. The development result had been a 2.81% gain against persistence in 2017–19, 108 cases.

The three extra signals were other-origin class volume, total imported steel volume and the relative China unit value, measured over three months against the same months a year earlier. Adding them improved scaled WIS over the restricted model while raising mean absolute error in tons. Unit values change with product mix. The ablation cannot identify a price effect.

**Where it broke.** In 2021 only 19 of 36 official 80% bands covered. Pooling beat smoothing that year (0.4112 versus 0.4600) and lost badly in 2022 (0.3688 versus 0.2555). The largest official absolute miss was 44,126 tons in June 2023 carbon steel. Across the primary period 21 outcomes fell below the official 80% bands and 29 above.

**One year reverses the ranking.** In an exploratory check, omit each year in turn from the [primary scores](trade_forecast_results.json) without refitting or changing later training histories. Average the four remaining equal-sized yearly `scaled_wis` entries. Leaving out 2022 turns pooling's loss into a **5.78% gain** (0.2626 versus 0.2787 for smoothing). Omitting 2020, 2021, 2023 or 2024 leaves pooling behind by 3.70%, 10.74%, 5.93% or 4.48%, respectively. Dropping any one class also leaves pooling behind. All months and all classes count in the frozen test.

## What if we had a fresher report?

**A smaller gain survived.** After seeing 2020–24, we committed the [second protocol](trade_forecast_challenge_protocol.md) at `bdd6cc2` and [new predictions](trade_forecast_challenge_lock.json) at `602c5b6`. Then we scored January 2025 through October 2026 for the first time. The 22 late origins include four gaps of four months. Every forecast stayed in the sample.

Append the preliminary quantity for t−2 to the exponential smoother when timely, adjusting by the median final/preliminary ratio on 24 already resolved releases. This improved scaled WIS by 7.68% in the exploratory block but **2.47%** in the late block, short of the preset 5%. The late block range was +0.66% to +5.13% against fixed smoothing and −1.03% to +4.94% when reselecting the strongest simple rule. Twenty-two months contain few distinct 12-month blocks. These are descriptive ranges.

| Method, 66 late class-months | Scaled WIS | Mean absolute error | Inside 50% | Inside 80% | Width 80% |
|---|---:|---:|---:|---:|---:|
| Seasonal repeat | 0.2983 | 4,816 | 28 | 49 | 18,010 |
| Damped trend | 0.2576 | 6,103 | 31 | 51 | 16,856 |
| Official median | 0.2200 | 4,487 | 25 | 50 | 12,776 |
| Smoothing, one final withheld | 0.2205 | **4,189** | 28 | 46 | 11,846 |
| Smoothing | 0.2186 | 4,284 | 26 | 49 | 12,395 |
| Smoothing with early release | **0.2132** | 4,255 | 30 | 48 | 12,365 |
| Same point with ranked errors | 0.2140 | 4,255 | 32 | 50 | 14,916 |
| Pooled | 0.2515 | 4,505 | 29 | 39 | 13,580 |
| Without economic signals | 0.2229 | 4,383 | 29 | 51 | 16,088 |

The pooled model lost 15.04% against smoothing. Its gain range was −28.25% to −6.48%. **The economic signals reversed direction** on scaled WIS, now hurting against the restricted model. Only eight of 22 stainless outcomes fell inside the pooled 80% range.

**Earlier observations helped more than the correction.** For the 17 timely months the adjusted method scored 0.2270 against 0.2345 for ordinary smoothing. The raw and adjusted preliminary forecasts gave identical points on all 51 timely cases, and identical intervals on 47. On the five fallback months the early policy scored 0.1661 against 0.1644 for ordinary smoothing. Their point forecasts match there, but each policy carries its own interval history.

**All three together.** The official 80% intervals caught all three outcomes in only 28 of 60 primary months and 7 of 22 late months. Taking the 30th smallest of 36 past *maximum* absolute log errors on the early method raised joint hits to 47 and 19. Compared with separate ranked bands around the same points, late joint hits rose from 8 to 19 while average width rose from 14,916 to 17,042 tons. The January simultaneous 80% check is alloy **3,384–11,760**, stainless **1,255–4,361**, carbon **17,950–62,388**. Its competing points are 6,308, 2,339 and 33,464 tons. Keep the original call for scoring.

## Do class forecasts transfer to products?

**There was a cost to assuming a fixed product mix.** In each class, take the heaviest China-origin product group in 2019 with positive reported tons every month. There were 10 eligible alloy groups, 11 stainless and 16 carbon. Fit from March 2020 after all of 2019 was available. We knew the class results when committing the [product test](trade_forecast_forms_protocol.md) at `a06f2c4` and [predictions](trade_forecast_forms_lock.json) at `b50dc27`. These are 58 overlapping January 2022–October 2026 origins. All 174 outcomes were positive.

| Method | Scaled WIS | Mean absolute error in tons | Inside 50% | Inside 80% | Width 80% in tons |
|---|---:|---:|---:|---:|---:|
| Same month last year | 0.3577 | 894 | 78 | 123 | 3,141 |
| Damped trend | 0.2959 | 842 | 89 | 130 | 2,973 |
| Direct product smoothing | 0.2605 | 703 | 77 | 125 | 2,273 |
| Allocate smoothed class | 0.2737 | 743 | 77 | 122 | 2,366 |
| Allocate pooled class | 0.3304 | 902 | 81 | 121 | 3,004 |
| Direct with preliminary | **0.2480** | **673** | 89 | 124 | 2,171 |

[Allocating](trade_forecast_forms.py) the pooled forecast by the product's share of the last 12 available months lost **26.83%** against direct smoothing. The paired 12-month block gain range was −43.31% to −12.93%. Even the smoothed class allocation lost 5.07%, though it beat direct smoothing for stainless pipe. Appending the raw preliminary quantity when timely (49 of 58 months) improved direct smoothing by 4.79%, range +2.18% to +7.93%. Its narrower 80% bands covered one fewer outcome. See [all eight comparisons and product splits](trade_forecast_forms_results.json).

**Supplementary January 2027 calls.** Use final imports for consumption from China, country 5700. The table gives metric tons to 0.001, with integer kilograms in the lock. Use direct smoothing and the same release deadline as the class calls. The two sets of calls are scored separately.

| Census type and group | Direct | Middle 80% | Seasonal repeat | With preliminary |
|---|---:|---:|---:|---:|
| A 14 Hot-rolled alloy bars | 927.778 | 353.277–1,598.133 | 81.721 | 843.513 |
| S 21C&D Stainless pipe and tubing | 1,539.134 | 783.989–2,525.705 | 1,719.979 | 1,438.304 |
| C 23 Drawn carbon wire | 5,298.801 | 3,458.314–6,910.639 | 5,031.328 | 5,736.850 |

**The sharpest product test is alloy bars.** The seasonal 80% band of 18.223–197.093 tons is entirely below the direct one. Seasonal gets the lower interval score at or below 393.096 tons. Direct wins from 393.097 tons. For all four breakpoints in this note, the difference in scores is linear between adjacent locked quantiles. The tests check every endpoint and both sides of the switch.

The [detail reader](trade_forecast_forms_data.py) checks the reference month, member date, labels, [fixed-width fields](https://www.census.gov/foreign-trade/structures/stlstruc.txt) and agreement with the PDF to within half a reported unit. It reconciled 94,878 rows in 94 final ZIPs and 78,301 rows in 78 preliminary ZIPs. The [ledger](trade_forecast_forms_inputs.json) compares six [published HTS crosswalks](https://www.census.gov/foreign-trade/reference/steelprodcodes.html). The 2018 and 2022 files agree on 15 alloy and 25 stainless lines. Drawn wire goes from 47 to 48 lines with 7217901000 added. The posted 2024 and 2025 files have identical hashes. These files do not date each change precisely. We forecast the reported groups, including scope changes.

## What the imports can tell us

Ask whether China falls from a year ago and all origins combined still reach last year's tons. Sum the three classes before comparing. January requires China **below 25,755 tons** and all origins **at least 1,498,912 tons**. The lock puts **4 of 36** joint error paths on a China decline and **2 of 36** on this joint offset event. The respective trailing frequencies were 21 and 7 of 36. These counts are probabilities from replaying resolved shocks on current levels. They are neither independent trials nor confidence limits.

Across the primary period, China fell in 32 of 60 months and the joint event occurred in 10. The paired paths beat trailing frequency on Brier loss for the decline (0.1630 against 0.2885) and offset (0.1151 against 0.1445). This tests a joint event. It does not predict a causal response conditional on a forced loss.

**That apparent edge failed a stronger comparison.** The earlier-release smoother scored 0.1122 on the primary offset event. In the late block China fell 11 times and the offset occurred only once. Ordinary smoothing scored 0.0352 against 0.0379 for the original paired forecast, 0.0455 for always predicting no offset and 0.0651 for trailing frequency. Breaking the cross-origin dependence improved the original primary result to 0.1132 but worsened the late one to 0.0421. Pairing the errors has no stable advantage here. In 9 of 10 primary offsets and the sole late one, every declining class was also covered by other origins within that class.

The paired block ranges for the best alternative's Brier loss minus the paired forecast's loss were −0.0168 to +0.0021 in the primary period and −0.0423 to +0.0033 in the late period. Positive would favor pairing. One late offset gives particularly little information about dependence.

**Matching the goods changes the picture.** All 11 aggregate offsets survive measuring to the kilogram. Across all type × commodity groups in those months, gross declines from China totaled 223,299 tons. Taking the smaller of each decline and the same cell's net increase from other origins accounts for just **108,248 tons (48.48%)**. No month covered every falling cell. Excluding used rails gives 48.92%. Pooling all *positive* gains within a type before matching covers 100%. That looser calculation ignores declines in other-origin supply in other groups, unlike the preceding net class test. The [matching calculation](trade_forecast_forms_score.py) neither carries surpluses across months nor credits a gain above its corresponding loss.

[Imports for consumption](https://www.census.gov/foreign-trade/guide/sec2.html#con_imports) include goods cleared after withdrawal from storage. Buyers know needs and can accelerate clearance, use inventory or switch grades. Producers can change price, destination and timing. We observe neither orders nor rejected alternatives. The 48.48% is an upper bound on matching the recorded net changes within these groups. It cannot bound actual replacement when demand, stocks or delivery dates change. Even a full tonnage offset can coincide with a missing qualified grade. Conversely a fall in all imports could reflect lower demand or more US production. To establish resilience one needs dated demand, grade-matched receipts, inventory draws, domestic deliveries and accepted substitutions by the service deadline.

## Evidence and timing

The [input ledger](trade_forecast_inputs.json) pins 190 separate January 2011–October 2026 final PDFs, four companion FT900 covers and four Census reference pages. The [archive](https://www.census.gov/foreign-trade/Press-Release/steel_hist.html) was retrieved December 29 UTC. We verified every internal month. Link captions can be wrong. The ZIP file for April 2013, for example, carries March detail. The study uses the exhaustive monthly country exhibits. No selection by trade errors or surviving tariff codes. Product scope follows each release. Products and grades may change inside a class.

The [reader](trade_forecast_data.py) reconciles 3,040 current quantity and value cells for China and the world against the type totals. Lag from month-end to release was 32–80 days with median 36. The [protocol](trade_forecast_protocol.md#clock-and-quantity) specifies four cover exceptions. Two PDFs have internal modification dates after the stated issue date but before their first eligible origin. Metadata cannot establish that today's archive equals its first public bytes. Treat the stored monthly final as the outcome. Exclude later columns from the fits. Comparing China and world across the three classes, 6 of 1,134 repeated prior-month tonnages changed, all for July 2020. So did 105 of 1,068 year-ago cells, by up to 232,997 tons. The [Census revision guide](https://www.census.gov/foreign-trade/guide/sec2.html#revisions) describes changes to goods data. These discrepancies alone do not identify their cause.

**Would a different vintage reverse the result?** An [exploratory audit](trade_forecast_vintage.py) changed the outcome only, leaving all forecasts, scales and calibration fixed. The [reprinted totals](trade_forecast_vintage_results.json) one month later differed for 3 of 180 primary China quantities. A year later 38 differed, by up to 1,464 tons. Smoothing still led pooling, 0.2746 to 0.2849. The latter lost one 80% hit. Only 21 late months had a next-month comparison and 10 had a year-later one. None of their China quantities changed. Separately, taking the year-ago reference from the outcome report instead of the original lock would change one of 82 decline flags and no offset flags.

The [early ledger](trade_forecast_early_inputs.json) adds 181 reports through November 2026 and three calendars. Check [five cancellations](https://www.census.gov/newsroom/press-releases/2019/revised-indicator-calendar.html) and [three](https://www.census.gov/economic-indicators/calendar-listview-2025.html) plus [two suspensions](https://www.census.gov/economic-indicators/calendar-listview-2026.html). The [early reader](trade_forecast_early.py) also handles the [March 2026 change in columns](https://www.census.gov/foreign-trade/Press-Release/steel/steelp_2602.pdf#page=1). Require both the cover and file date before the cutoff. The [challengers](trade_forecast_challenge.py) keep separate calibrations and share a [scoring function](trade_forecast_score.py).

Preliminary reports arrived 21–31 days after month-end, median 25. Two had later internal file dates. Across the 180 months with both releases, the preliminary series was usable a median 11 days before the final. Of 540 paired China class quantities, 279 were unchanged. Absolute revisions averaged 1.01% of final tons and reached 27.83%. November 2026 had no final in the snapshot, so it informs the early January forecast and contributes no revision observation.

Local search used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` without date filters. Abstract queries `"imports" "forecast*"`, `"steel imports"` and `"weighted interval score"` returned 54, 2 and 69 matches. The steel hits concerned emissions. The title query `"Evaluating epidemic forecasts"` returned five, including [arXiv 2005.12881](https://arxiv.org/abs/2005.12881) and [PMID 33577550](https://pubmed.ncbi.nlm.nih.gov/33577550/). We checked [Bracher et al., Eqs. 1–2](https://doi.org/10.1371/journal.pcbi.1008618) for the scoring rule. The local indexes do not cover all trade research and supply no official monthly vintages.

## Replay

The [release](../../releases/trade-forecast-v1.json) records the exact code and input digests. Run `just replay trade-forecast-v1 trade-forecast` for the public checks, `just replay trade-forecast-v1 trade-forecast-data` with a restored archive, and `just replay trade-forecast-v1 knowledge` for the graph.

Run `just verify-trade-forecast` for the public results and 48 tests. Use `just verify-trade-forecast-data .local` to rebuild every panel and check all 261 cutoffs. The individual commands below start with the public checks. They verify the January locks, published arithmetic and [tests](trade_forecast_test.py). Raw replay needs 563 files under `.local/trade-forecast/`. Place each ledger's `documents` entries under `v1/input/` (198), `preliminary/input/` (184) and `forms/input/` (181) respectively. There are 562 distinct SHA-256 objects and 224,438,191 bytes across the named paths. Regenerate panels, predictions and losses in each sibling `work/` folder. Replay is offline.

```sh
D=research/capital-worlds
.venv/bin/python "$D/trade_forecast.py" check
.venv/bin/python -m pytest -q "$D/trade_forecast_test.py"
.venv/bin/python "$D/trade_forecast.py" replay --rebuild
.venv/bin/python "$D/trade_forecast.py" replay
.venv/bin/python "$D/trade_forecast.py" replay --cutoffs
```

The cached replay checks the panel digests, rereads the product archives and regenerates every forecast. It reopens the January 2023 final PDF and ZIP for a resolution rehearsal. The optional `--cutoffs` check removes every unavailable observation before each separate refit. All 119 class, 83 early and 59 product calls matched, including the January locks. Both options can be combined. The January 2027 check after publication requires only Git, the locked environment and the new official files.

```sh
.venv/bin/python research/capital-worlds/trade_forecast.py resolve --fetch
.venv/bin/python research/capital-worlds/trade_forecast.py resolve-products --fetch
```

For saved files replace `--fetch` with `--pdf PATH` and `--zip PATH` respectively. The resolver expects `steelf_2701.pdf` and `steelf-excel_2701.zip` by the archive's naming convention. The default Python client received HTTP 403 during rehearsal. The resolver now identifies the study. It downloaded both January 2023 and October 2026 PDF and ZIP pairs with all four locked hashes intact. If links move, use the official [Census archive](https://www.census.gov/foreign-trade/Press-Release/steel_hist.html).

Resolve the PDF first. A missing ZIP leaves products pending. A quantity shown as `(-)` counts as zero only with the Census rounding definition. Keep the first captures and receipts in `.local/trade-forecast/v1/resolution/` separately from regenerable files. Use `--correction` only for a changed later release. To check a ZIP with a captured PDF correction, also specify `--pdf-sha256 HASH` from that correction's receipt.
