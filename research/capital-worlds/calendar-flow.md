# How much can shipment timing change the 180-day answer?

**A country can keep a stable delivery schedule on each route while its national schedule changes.** Chinese soybean imports illustrate the risk. During the two months cut by our deadline the US and Brazil moved in opposite directions. Grouping the shipments changes how much variation can erase an apparent gain.

For March 10–September 5, 2025 against the same 180 dates in 2024, [the first calculation](soy-trade.md#when-the-beans-arrived) left the change in all receipts between **−12.61 and +20.67 million tonnes**. The US change alone could have either sign. No new daily Chinese records enter here. We ask how sensitive the answer is to assuming that similar shares of each month's imports cleared within those dates in both years.

* With **one national share** in each boundary month, the total change first reaches zero at 15.21 percentage points of permitted movement.
* With **three separate shares** for US, Brazilian and remaining origins, the corresponding threshold is about **2.28 points**. This is an extreme case. At five points the total can fall only if shares across the groups can differ by more than **77.19 points** within a month and year.
* Two measurements can test this explanation. Under the five-point assumption, a shortfall requires **both** unusually early US receipts in September 2024 and relatively few early Brazilian receipts in September 2025. A single contrary count would rule it out.

These are conditional thresholds, with equality at the unrounded values. We have no estimate of which schedule China followed. The [test on a dated US series](#a-check-against-recorded-service-days) shows why checking only the direction of the change would be risky.

## What each date means

The [March order](https://gss.mof.gov.cn/gzdt/zhengcefabu/202503/t20250304_3959228.htm) applied from March 10, with transit exceptions. Count all reported mainland non-seed soybean imports, HS 120190, for these dates. The comparison measures quantities under changing policy. It cannot isolate a tariff effect or establish deliveries to the same mill.

Use the [first study's sources and caveats](soy-methods.md#arrival-dates). For 2024 sum [UN monthly records](https://comtradeapi.un.org/public/v1/preview/C/M/HS?period=202403&reporterCode=156&cmdCode=120190&flowCode=M&includeDesc=true). For 2025 difference the cumulative quantities in the [February](https://delab.uibe.edu.cn/docs/2025-04/cdbd3a9454e949348a1b4e0a1419f169.pdf), [March](https://delab.uibe.edu.cn/docs/2025-04/1d54344447b440bab2f8b7342c24c19c.pdf), [August](https://delab.uibe.edu.cn/docs/2025-10/2e0b6324127b4c3baeb91d1f78b3aad6.pdf) and [September](https://delab.uibe.edu.cn/docs/2025-11/3adcdb06d53f49a98c8155f518ca1320.pdf) UIBE monitors, tables 5 and 9. September's US monthly cell is unavailable. The cumulative difference is zero. The results condition on those published quantities including their rounding and any revisions. Using UIBE for both years instead puts the two total thresholds at 15.23 and 2.32 points.

| Later minus earlier, million tonnes | US | Brazil | Other | Total |
|---|---:|---:|---:|---:|
| All of March | +0.257 | −2.071 | −0.222 | −2.037 |
| All of April through August | −0.465 | +4.392 | +0.373 | +4.300 |
| All of September | −1.712 | +2.514 | +0.695 | +1.498 |

Count March 10–31 and September 1–5. April through August always contributes +4.300 million tonnes. Define drift as the largest permitted change in a group's in-window fraction from one year to the next, by boundary month. Define spread as the largest permitted gap between groups' fractions in the same month and year. Zero spread gives a common calendar. A national calculation by itself places no restriction on US timing. Any conclusion about a US decline also requires a US timing restriction.

| Drift allowed | Spread allowed | Lowest total change in tonnes | Highest US change in tonnes |
|---:|---:|---:|---:|
| 0 points | 0 points | +2,262,777 | −208,805 |
| 0 points | unrestricted | +294,757 | −208,805 |
| 2 points | unrestricted | +36,651 | −165,215 |
| 3 points | unrestricted | −92,402 | −143,420 |
| 5 points | unrestricted | −350,509 | −99,831 |
| 5 points | 50 points | +535,100 | −99,831 |
| 5 points | 0 points | +1,519,110 | −99,831 |

The columns are separate extrema. Both signs can be tested on a single feasible schedule. At five points put 5% of the earlier March US quantity inside the window and zero of the later. For the other March groups use 100% and 95%. Count all earlier September US tonnes and assign the zero later amount a compatible share. For both other September groups use 5% then zero. Total receipts fall by 350,509 tonnes while US receipts fall. Equal fractions of 50% everywhere give a total gain alongside a US fall. These are witnesses to ambiguity. No estimate of vessel, storage or customs capacity enters them.

## Two short records worth looking for

Let u be the share of **September 2024 US** tonnes recorded on September 1–5. Let v be the same share of **September 2025 Brazilian** tonnes. With at most five points of drift per group and no spread cap, a US loss with incomplete coverage is possible **if and only if** the following expression in tonnes is negative.

    −350,509.0045 + 1,711,510 × (1 − u) + 2,514,330 × v

This is a test for whether any remaining calendar can give a deficit. Its negative sign does not establish that a deficit occurred. Holding those shares fixed, the earlier US tonnes left outside the window improve the worst case one for one. An increase in v forces at least part of Brazil's year-over-year gain inside. A negative result requires v below 14%, where the corresponding adverse earlier fraction v + 0.05 is still feasible. [Lean checks both directions](../../proofs/Studies/SoyCalendar.lean) including the simultaneous US loss.

Either of these observations would therefore rule out a total deficit under that assumption.

* At most **79.52%** of the September 2024 US tonnes cleared in the first five days.
* At least **13.95%** of the September 2025 Brazilian tonnes cleared in the first five days.

The two sufficient cutoffs round conservatively. They were selected after seeing the monthly volumes. I found only monthly or differently dated evidence in the follow-up search. Without a drift limit, use the [complete two-window test](soy-trade.md#harvest-and-stock-limits) for March 1–9 and September 1–5. Neither ship arrivals nor US inspection dates identify the Chinese clearance day.

## Why grouping changes the bound

For each boundary month write a and b for the earlier and later route volumes, A and B for their sums. P is the smaller national sum. O is the sum of the smaller quantity on each paired route. Let d and h be drift and spread in fractions, and r the smaller of h and 1 − d. The smallest possible contribution to the change is

    −A + (1 − d) P − r (P − O).

To see why, put the earlier in-window share d above the later share. Give shrinking routes the highest later share and growing routes the lowest. Separate those two calendars by r. When the country as a whole grew, start the lower one at zero. When it shrank, put the higher one at 1 − d. [The general proof](../../proofs/ResearchLab/Economics/CalendarFlow.lean) shows every allowed assignment satisfies the bound and this one attains it. Swap the years and negate for the upper bound. The two months are free to vary independently.

Pooling hides the smaller of gross gains and gross losses in each month. Here P − O is 256,510 tonnes in March and 1,711,510 in September. Across both, P sums to 14,873,349.49 tonnes. Hence the total lower bound is 2,262,777.47 − 14,873,349.49 d − 1,968,020 r tonnes. All digits describe arithmetic on reported values. Measurement error can easily exceed the displayed precision.

## A check against recorded service days

We can observe both the day and the month for [USDA soybean inspections](https://agtransport.usda.gov/api/views/sruw-w49i.json). They measure inspection service with [coverage exceptions](https://www.ams.usda.gov/services/fgis/exporting-grain). Use 114,300 inspections grouped into 21,636 date and destination rows. Remove the day, then form the bounds from months. We [committed all 12,276 calls and bounds](calendar-lock.json) before scoring them against the daily records. This is a retrospective audit. Earlier work included two episode windows, the daily file was already available, and there is no prospective forecast.

Compare every 180-day window starting March 1 through June 1 with the same dates a year earlier. The six later years are 2018, 2019 and 2023 through 2026. Each pair contributes 93 overlapping windows. There were 178 falls. Call a fall when the upper endpoint is negative, call no fall when the lower endpoint is nonnegative, and abstain otherwise.

| Rule | Signs called out of 558 | Wrong signs | Actual change outside band across all 558 |
|---|---:|---:|---:|
| Prorate each month by calendar days | 558 | 3 | Point only |
| National, no drift | 498 | 0 | 121 |
| National, 5 points | 495 | 0 | 10 |
| China and other buyers, 5 points | 324 | 0 | 3 |
| Every destination, 5 points | 262 | 0 | 0 |
| No calendar assumption | 46 | 0 | 0 |

**The national five-point rule got all 495 calls right even though its timing assumption failed in 282 of those calls.** Across all windows the premise failed 311 times. The two-group version failed 522 times. Among its 324 calls the two-group assumption failed 308 times. All ten national range misses were among called windows. The counts restricted to calls are follow-up diagnostics. Splitting by destination gave up 233 decisions and corrected no wrong national calls. This series offers no accuracy case for the finer grouping on sign alone. A purchase or stock commitment also depends on tonnes.

For March 10 specifically, the national rule made six correct calls and violated its five-point timing assumption four times. Dropping any one year pair leaves 402–432 national calls, no wrong signs and 6–9 range misses at five points. Four of the six pairs show the same direction on all 93 windows. These overlapping cases do not establish an independent error rate. Service dates for US outbound grain cannot calibrate timing for Chinese receipts.

## Checks

[Design](calendar-protocol.md) · [Code](calendar_flow.py) · [Tests](test_calendar_flow.py) · [Aggregate ledger](calendar-flow.json) · [Evidence graph](../../frontier/lineage/calendar-flow.json)

Run `just verify-calendar-flow` for the public checks and 2,025 small timing comparisons. Run `just verify-calendar-flow-data .local` to rebuild the two source comparisons and the locked 12,276 bounds and calls before checking actual dates. It requires seven UN months, eight UIBE monitors from the [arrival ledger](soy-arrival-inputs.json) and four [inspection files](soy-shipping-inputs.json) under `.local/soy-trade/v1/inputs/`. The [first release](../../releases/soy-trade-v1.json) holds all 19. The two adverse-schedule claims use the published monthly levels as hypotheses.

Use the [frozen version](../../releases/calendar-flow-v1.json) with `just replay calendar-flow-v1 calendar-flow`, `just replay calendar-flow-v1 calendar-flow-data` and `just replay calendar-flow-v1 knowledge`. Only the middle command needs the original files.

Run `just verify-proofs` for `ResearchLab.CalendarFlow.lower`, `attained`, `Studies.SoyCalendar.us_fall`, `conditioned` and `shortfall_iff`. [The reader](../../proofs/CheckSoyCalendar.lean) compares the 18 quantities used in the application with the public ledger. Python checks the original records, the alternative vintage, the rolling dates and the audit counts.

The local literature search used `lab-papers --json search QUERY --scope abstract --limit 5` with both sources, all years, newest first, snapshots `full-pubmed26n1767-e21942ab6af869c6` and `reading-04566c8439fd6f69`. The queries `"temporal aggregation" "trade flows"`, `"temporal disaggregation" "imports"`, `"partial identification" "shipments"` and `"aggregation bias" "trade flows"` returned no hits. `"soybean" "inspections" "trade"` returned [a genotyping paper](https://pubmed.ncbi.nlm.nih.gov/42372688/), unrelated to delivery timing. These indexes have limited coverage of customs research. Searches in Chinese and English for first-week origin-specific clearance totals for the two Septembers found no matched observation. No prior of calendar stability was imported.
