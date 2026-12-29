# What steel will enter the US from China in January 2027?

**The six-month median calls for 5,170 metric tons of alloy steel, 2,248 of stainless and 28,240 of carbon.** The strongest simple historical forecast used exponential smoothing. A pooled model adding prices and other suppliers beat a seasonal repeat but lost to smoothing. Its nominal 80% intervals covered 70% of the primary cases.

[Protocol](trade_forecast_protocol.md) · [Forecast lock](trade_forecast_lock.json) · [Original scores](trade_forecast_results.json) · [Inputs](trade_forecast_inputs.json) · [Replay](#replay)

## A live test

Use the [Census final steel supplement](https://www.census.gov/foreign-trade/Press-Release/steel_index.html), imports for consumption on a Census basis, unadjusted. Take China, first monthly Quantity column, metric tons. The official point and intervals were fixed by rule before scoring. The last three columns are competing point calls. [All seven methods' quantiles](trade_forecast_lock.json) are locked.

| January 2027 | Official | Middle 50% | Middle 80% | Seasonal repeat | Smoothing | Pooled |
|---|---:|---:|---:|---:|---:|---:|
| 2a Alloy | 5,170 | 3,760–6,148 | 3,041–7,424 | 3,831 | 6,106 | 4,853 |
| 2b Stainless | 2,248 | 1,595–2,643 | 1,336–2,990 | 2,353 | 2,374 | 2,124 |
| 2c Carbon (non-alloy) | 28,240 | 22,630–45,070 | 20,138–57,496 | 19,571 | 29,479 | 28,353 |

These intervals describe historical forecast errors, with no promise of nominal coverage. Summing the three points gives 35,658 tons against a 25,755-ton seasonal repeat. The sum of three medians need not be the median total. Do not add the endpoints.

**Resolution.** Information through December 27 Eastern, final data through October 2026 released December 8. The lock was committed December 29 UTC. The [Census calendar](https://www.census.gov/foreign-trade/schedule.html) lists January preliminary steel for **February 24, 2027 at 10 a.m. Eastern**. Record availability only. At the scheduled January FT900 release **March 9, 2027 at 8:30 a.m. Eastern**, capture the first available January *final* FT900A PDF. If late, stay pending. With a changed definition, stop and record the break. Keep the original capture and report corrections separately. [Resolution code](trade_forecast.py) reads the release date, checks the statistical month, country, classes, units, column order and rounding, hashes the PDF and scores the lock.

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

**Where it broke.** In 2021 only 19 of 36 official 80% bands covered. Even though the pooled model beat smoothing that year (0.411 versus 0.460), it lost badly in 2022 (0.369 versus 0.256). The largest official absolute miss was 44,126 tons in June 2023 carbon steel. The [scores](trade_forecast_results.json) preserve both tails and the class and year breakdowns. One pooled mean conceals loss reversals.

## What the imports can tell us

Ask whether China falls from a year ago and all origins combined still reach last year's tons. Sum the three classes before comparing. The January lock puts **4 of 36** joint error paths on a China decline and **2 of 36** on this joint offset event. The respective trailing frequencies were 21 and 7 of 36. These counts are probabilities from replaying resolved shocks on current levels. They are neither independent trials nor confidence limits.

Across the primary period, China fell in 32 of 60 months and the joint event occurred in 10. The paired paths beat trailing frequency on Brier loss for the decline (0.1630 against 0.2885) and offset (0.1151 against 0.1445). This tests a joint event. It does not predict a causal response conditional on a forced loss.

[Imports for consumption](https://www.census.gov/foreign-trade/guide/sec2.html#con_imports) include goods cleared after withdrawal from storage. Buyers know needs and can accelerate clearance, use inventory or switch grades. Producers can change price, destination and timing. We observe neither orders nor rejected alternatives. Even a full tonnage offset can coincide with a missing qualified grade. Conversely a fall in all imports could reflect lower demand or more US production. To establish resilience one needs dated demand, grade-matched receipts, inventory draws, domestic deliveries and accepted substitutions by the service deadline.

## Evidence and timing

The [input ledger](trade_forecast_inputs.json) pins 190 separate January 2011–October 2026 final PDFs, four companion FT900 covers and four Census reference pages. The [archive](https://www.census.gov/foreign-trade/Press-Release/steel_hist.html) was retrieved December 29 UTC. We verified every internal month. Link captions can be wrong. The ZIP file for April 2013, for example, carries March detail. The study uses the exhaustive monthly country exhibits. No selection by trade errors or surviving tariff codes. Product scope follows each release. Products and grades may change inside a class.

The [reader](trade_forecast_data.py) reconciles 3,040 current quantity and value cells for China and the world against the type totals. Lag from month-end to release was 32–80 days with median 36. The [protocol](trade_forecast_protocol.md#clock-and-quantity) specifies four cover exceptions. Two PDFs have internal modification dates after the stated issue date but before their first eligible origin. Metadata cannot establish that today's archive equals its first public bytes. Treat the stored monthly final as the outcome. Exclude later columns from the fits. Comparing China and world across the three classes, 6 of 1,134 repeated prior-month tonnages changed, all for July 2020. So did 105 of 1,068 year-ago cells, by up to 232,997 tons. The [Census revision guide](https://www.census.gov/foreign-trade/guide/sec2.html#revisions) describes changes to goods data. These discrepancies alone do not identify their cause.

Local search used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69` without date filters. Abstract queries `"imports" "forecast*"`, `"steel imports"` and `"weighted interval score"` returned 54, 2 and 69 matches. The steel hits concerned emissions. The title query `"Evaluating epidemic forecasts"` returned five, including [arXiv 2005.12881](https://arxiv.org/abs/2005.12881) and [PMID 33577550](https://pubmed.ncbi.nlm.nih.gov/33577550/). We checked [Bracher et al., Eqs. 1–2](https://doi.org/10.1371/journal.pcbi.1008618) for the scoring rule. The local indexes do not cover all trade research and supply no official monthly vintages.

## Replay

From the repository root with the locked environment, run the public checks first. They verify the January lock, published arithmetic and [tests](trade_forecast_test.py). Raw replay reads the pinned files in `.local/trade-forecast/v1/input/`. The panel, predictions and losses in `work/` alongside it can be regenerated. No network calls during replay.

```sh
D=research/capital-worlds
.venv/bin/python "$D/trade_forecast.py" check
.venv/bin/python -m pytest -q "$D/trade_forecast_test.py"
.venv/bin/python "$D/trade_forecast.py" replay --rebuild
.venv/bin/python "$D/trade_forecast.py" replay
```

The last command checks the panel digest and regenerates every forecast. It reopens the archived January 2023 final for a resolution rehearsal. Repeating the January 2027 check after publication requires only Git, the locked environment and that official report.

```sh
.venv/bin/python research/capital-worlds/trade_forecast.py resolve --fetch
```

For an existing capture replace `--fetch` with `--pdf PATH`. Use `--correction` only for a changed later PDF. The receipt and original PDF stay in `.local/trade-forecast/v1/resolution/`. Preserve those separately from regenerable files.
