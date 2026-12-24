# Does an over-the-air recall reach vehicles sooner?

**Five clear leads, one unresolved.** We predicted a lead of more than ten percentage points in all six comparisons by day 180. The universal prediction remains open. When we ask how much work had to occur *after* the filing, none of the six establishes that large a lead. If we credit Rivian's prefiling remedy, one pair definitely fails that second test. Two Ford campaigns with a dealer option also trail on the original cumulative measure in the [secondary set](field.md#six-secondary-comparisons).

This is a test of a proposed advantage of software capital. Distributing one change to many existing machines could save a physical visit. Manufacturer reports measure progress through a campaign. A visit, a verified installation and the cost of producing the change require other evidence. The [companion investigation](field.md) shows why even a closed service record can be misleading.

## The test we committed to

We [committed the protocol and predictions](https://github.com/nowen4350/research_lab/commit/12dfe51debb3707473effea9e25bd0c4200c7673) before consulting the selected completion tables. The outcomes are historical. We already knew the campaigns, routes, populations and notice dates. A later extract can incorporate revisions. The [protocol](protocol.md) fixes the comparison, 180-day clock, strict hurdle, handling of missing data and stress tests. The [lock](pairs-lock.json) preserves all 15 pairs. Neither a weak comparison nor a missing table can trigger a replacement.

The [December 24, 2026 US recall file](https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_POST_2010.zip) has 250,320 rows. [Selection](frame.py) yielded 5,438 vehicle campaigns received in 2020–25, including 124 with an over-the-air mention in the [corrective action field](https://static.nhtsa.gov/odi/ffdd/rcl/RCL.txt). Matching required the same manufacturer and set of make, model and year labels, receipt within 182 days, at least 1,000 units each and at most a fourfold difference in population. We hand-classified the 24 surviving campaigns from their summaries. The [frame](frame.json) retains the odd labels and a hash of each summary. Three pairs involving combined work or a superseded update were excluded. Six other pairs are secondary.

A primary software summary lists an over-the-air remedy alone and has an owner notice date on or after receipt. Its comparator lists physical service or inspection. A route in a summary describes an **offer**. The method used by each owner remains unknown. The four software campaigns and six physical ones can cover different vehicles. They differ in urgency, access, production dates, lead time and the need for parts.

## Six results on the receipt clock

Each cell gives software minus physical in percentage points, rounded for display. Clear means the whole interval exceeds 10. Open includes both a pass and a failure. The endpoints are compatible extremes under the stated assumptions. They carry no sampling probabilities. The [agency extract](agency.json) supplies quarterly data on all 19 campaigns. Links in the table point to individual reports or remedy filings for context. See the [source comparison](#what-the-records-support) for the later rows.

| Manufacturer | Software campaign | Physical campaign | Day 180 range | Decision | Errors per side to erase a lead |
| --- | --- | --- | ---: | --- | ---: |
| Tesla | [24V718 camera](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V718-1671.PDF#page=1) | [24V456 wiper](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V456-6459.PDF#page=1) | +38.86 to +98.37 | Clear | 2,360 |
| Tesla | [24V718 camera](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V718-1671.PDF#page=1) | [24V457 trim](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V457-7787.PDF#page=1) | +37.97 to +78.25 | Clear | 2,349 |
| Fisker | [24V623 OS](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V623-1218.PDF#page=1) | [24V499 pump](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V499-0601.pdf#page=1) | +27.83 to +88.32 | Clear | 682 |
| Fisker | [24V623 OS](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V623-1218.PDF#page=1) | [24V466 handles](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V466-9495.PDF#page=1) | +7.76 to +61.16 | Open | — |
| Rivian | [24V827](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V827-4142.PDF#page=1) | [25V085 headlamp](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V085-6011.PDF#page=1) | +95.44 to +100.00 | Clear | 3,378 |
| Rivian | [25V585](https://static.nhtsa.gov/odi/rcl/2025/RCLQRT-25V585-8261.pdf#page=1) | [25V387 turn signals](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V387-6543.pdf#page=1) | +49.52 to +96.87 | Clear | 5,122 |

For example, Tesla reported 26,365 of 27,185 camera remedies by day 96. Even if it finished no more by day 180 and **all** 6,793 of 11,688 wiper remedies through day 195 were already done by day 180, the difference is 38.86 points. Different denominators matter. With fixed populations it takes permission to overstate the first count and understate the second by up to 2,360 **each** to erase the strict ten-point lead. The tolerance tells us how much error would matter. The actual error rate is unknown.

[All six specifications for all twelve scored pairs](results.json) use exact fractions for decisions. On the receipt clock, two of six clear at 90 days and **all six clear at 365 days**. The registered target was day 180. Starting from the owner notice field, widening observation dates through submission or using only the frame populations leaves the same five day 180 clearances. The physical comparison of wipers minus trim, both filed June 19, 2024, ranges from −59.01 to +38.00 points at 180 days. That control cannot rule out a large gap between two physical remedies at the primary deadline.

## A deadline can change the answer twice

**Exploratory.** We checked every integer deadline from 0 through 730 using the [quarterly series](agency.json). The table gives all inclusive ranges. Unlisted days remain open. The test is the conjunction for the same six pairs.

| Clock | At least one pair definitely fails | All six definitely clear |
| --- | --- | --- |
| Receipt, quarter end | 102–133 | 223–476 |
| Receipt, allow observations through submission | 111–133 | 252–476 |
| Owner notice, quarter end | 42–96 and 637–730 | 186–373 |

The reversal is visible without interpolation. By its day 102 the door-handle campaign had recorded 2,979 of 8,204, while OS 2.2 had only 3,503 of 7,745 even at day 133. The best possible comparison over those 32 days is +8.92 points. At day 180 the interval straddles ten. By day 223 the OS count reached 7,549. Even against the handle upper bound of 4,289 through day 476, the gap exceeds 45 points.

For all six pairs take the software lower count at day 223 and the physical upper at day 476. The narrowest of those conservative gaps is 26,742/27,185 minus 10,264/11,688 for camera versus wiper, or +10.55 points. That suffices throughout the interval even if the two deadlines vary independently within it. On day 477 the turn signal series loses its last dated upper bound. The return to uncertainty does not establish convergence. The survey of deadlines does not replace the original score.

## How much changed after filing?

**Exploratory.** Ask for the count newly recorded between receipt and day 180, still divided by the full campaign population. No selected primary table observes day zero. If its first entry is 26,365 then anywhere from zero to 26,365 could already have been complete at receipt. The [camera filing](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V718-2751.PDF#page=2) describes deployment around a week before filing. The [Rivian filing](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V827-4035.PDF#page=1) explicitly describes completion before filing. Their high eventual shares alone say little about work after receipt.

For a fixed denominator let [L, U] bound cumulative completions at the deadline and let C be the smallest reported count, or the population when reports are absent. When all observations start strictly after receipt, the exact interval for new completions using those tables alone is **[max(0, L − C), U]**. Any larger claim needs information about the baseline. The [calculation](remedy_checks.py) checks dates, ordering and populations before applying it.

| Same six pairs in table order | Minimum new share difference | Maximum |
| --- | ---: | ---: |
| Camera minus wiper | −58.12 | +98.37 |
| Camera minus trim | −59.01 | +98.37 |
| Ocean OS minus pump | +5.84 | +97.47 |
| Ocean OS minus handles | −14.23 | +97.47 |
| Rivian minus headlamp | −4.56 | +100.00 |
| Rivian minus turn signals | −50.04 | +99.73 |

The [Ocean OS table](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V623-1218.PDF#page=1) moves from 1,703 at day 41 to 3,503 at day 133. At least 1,800 of 7,745 count as new. The [pump record](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V499-0601.pdf#page=1) caps new work at 1,313 of 7,545 by day 182. The lower difference is 5.8385 points. This one comparison establishes a positive difference in new reported work. It still allows a difference below ten. These bounds deliberately use the tables alone. At one year the two Ocean pairs clear even for increments, with floors of +30.18 against pumps and +34.23 against handles. The other four remain open for new work.

**Add the manufacturer's account.** If disabling the feature remedied all 5,128 Rivians by receipt, the most that campaign could add is zero. Even a headlamp campaign with no new work would then tie it. That pair, and therefore any claim that all six earn a ten-point lead in new work, fails under this extra premise. The *cumulative* prediction stays open. A [separate Fisker campaign](field.md#work-before-the-clock-starts) gives two more failures on increments using quarter-end dates alone.

## What averaging hides

**Exploratory.** The six equal-weight differences average somewhere between +42.90 and +87.16 points at day 180. Reusing a software campaign gives it the same outcome both times. Giving each of the four software campaigns equal weight raises the floor to +50.29. The least favorable choice of one pair per maker among eight possibilities gives +31.75. Removing Tesla gives a floor of +45.14, removing Fisker +55.45 and removing Rivian +28.11. Starting at notice gives +24.13 across the original six. Removing just [24V827](field.md#work-before-the-clock-starts), which Rivian says was remedied before filing, leaves four clearances in five pairs and a +32.39 floor on the receipt clock.

The [diagnostics](diagnostics.json) also bound the mean difference for **new** work since receipt at −30.02 to +98.57 points. Even its sign is unresolved. There is no random sample, independent replication count or estimate of an AI productivity effect.

## Which missing count would settle a comparison?

**Exploratory.** Request one cumulative count on the indicated deadline, leaving all remaining uncertainty on the opposite side. The first row is still open. The next two are [targets identified from the PDF-only score](https://github.com/nowen4350/research_lab/blob/8910a229c5a02ca19d07d1541fbefa868004f759/research/remedy-time/diagnostics.json) and subsequently settled by upper bounds from the agency file.

| Requested count | Clears if | Fails if |
| --- | ---: | ---: |
| 24V623 on February 16, 2025 against 24V466 | ≥3,677 | ≤3,586 |
| 25V085 on August 12, 2025 against 24V827 | ≤15,533 | ≥15,534 |
| 25V387 on December 8, 2025 against 25V585 | ≤24,970 | ≥25,019 |

For the first pair 3,503 to 7,549 OS completions are still consistent with the data. Handles are bounded much more tightly at 2,979 to 3,074 on December 17, 2024. An exact handles count within those bounds cannot alone settle the prediction. An OS count between 3,587 and 3,676 would leave the result open.

For the other two comparisons the [quarterly file](https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_Qrtly_Rpts.zip) limits the headlamp count to **787** by September 30, 2025 and the turn signal count to **13,951** by December 31. Each upper bound falls below its threshold even though the measurement comes later. The headlamp owner notice began September 22, **after** the 180-day deadline. On the notice clock that minimum lead falls from 95.44 to 35.27 points.

## What the records support

The [search register](search.json) records 18 local abstract queries across PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, newest first, at most eight results each, no year limit. Fourteen queries returned nothing. Nine hits across the others supplied no campaign outcomes. Two [methodological](https://arxiv.org/abs/1802.10490) [leads](https://arxiv.org/abs/2210.13863) on interval data are background only. We derived and checked the bounds independently.

First we searched for manufacturer reports by campaign number, manufacturer code, remedy terms and quarterly or annual document type. The [register](reports-files.json) pins 27 PDFs. [Parsing](quarter_tables.py) yielded 90 rows and 59 distinct campaign-quarters. The [PDF-only score](pdf-results.json) covered 16 of 19 campaigns. Both Rivian physical series and the Kia seat series were absent. That left three primary comparisons unsettled. Our first portal requests failed and the older archive host was unavailable. [The first pass](https://github.com/nowen4350/research_lab/tree/8910a229c5a02ca19d07d1541fbefa868004f759/research/remedy-time) preserves this limitation.

A broader search, including a [secondhand report on the turn signals](https://eletric-vehicles.com/rivian/rivian-says-it-remedied-1842-more-r1s-in-turn-signal-recall-in-third-quarter/), led us to the quarterly archive in [NHTSA's download catalog](https://www.nhtsa.gov/nhtsa-datasets-and-apis). Only agency tables enter the scores. The [archive](https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_Qrtly_Rpts.zip) and its [field definitions](https://static.nhtsa.gov/odi/ffdd/rcl/RCL_Qtrly_Rpts.txt) were listed at 03:04:06 Eastern on December 24. We checked all 13 fields, filtered 77,455 rows on the complete campaign numbers in the original lock and found **143 rows covering all 19**. [File sizes and digests](agency-files.json) pin the extract. The agency file agrees with all 90 [PDF rows](reports.json) on campaign, notice date, report number, quarter, submission date and all four counts. It adds 84 distinct observations.

We apply the [version rule](protocol.md#observing-a-deadline-between-reports) to each source. The tabular archive has no separate document update field. Use each campaign's latest submission, independent of the download date. Two PDFs, 22V411 and 24V827, have later printed updates but identical rows. The archive wins on the remaining 17. All selected populations and notice dates agree with the frame. [Tests](test_remedy_time.py) check the full overlap and deliberately alter a report to verify detection. The [final score](results.json) preserves the decision for each version choice and every prespecified stress test. No annual total, secondary article or missing observation is used as a quarterly count.

[49 CFR §573.7](https://www.law.cornell.edu/cfr/text/49/573.7) describes reporting periods and inspections. We read **Total Remedied** as defined on the [quarterly form](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V718-1671.PDF#page=1). It can include inspections requiring no remedy and returns to inventory. We keep removed and unreachable units in the population. We assume a fixed cohort with valid nondecreasing cumulative counts and use elapsed days from agency receipt. For each observation we use quarter end, widening back to submission when filed early. The late variant widens either way through submission. The quarter number alone is an unreliable measure of campaign age.

Take the largest count definitely on or before the deadline and the smallest definitely on or after it. Missing limits are zero and the population. For the lower difference subtract the physical upper share from the software lower share. Reverse the endpoints for the upper difference. [Bounds](bounds.py) also handles population uncertainty specified in the protocol. In the selected tables the denominators match. Changed membership, revisions to earlier counts or a different meaning of completion would require rechecking these assumptions. The [Ford and Tesla filings](field.md) show where to look. A [disputed version count](field.md#did-the-same-ocean-vehicles-receive-the-whole-update) illustrates why the definition of success matters.

## What Lean proves

[Completion](../../proofs/ResearchLab/Economics/Completion.lean) treats time as integer days and counts as integers in a fixed population. `necessary` bounds any nondecreasing history. If windows for strictly different counts are ordered and disjoint, `attain` constructs a history for every intermediate integer. It dates lower observations early and higher ones late. `feasible_iff`, `endpoints` and `sharp` make those limits exact. `every` and `possible` test the adverse and favorable corners when the two histories may be combined freely and both intervals are feasible. The share interpretation of `Leads` requires positive populations and a positive threshold denominator. `error_budget` accounts for clipping at zero and at the population. `growth_iff` and `growth_sharp` lift an admissible history to any feasible baseline when the clock starts strictly before the reports.

[Applications](../../proofs/Studies/RemedyTime.lean) check `camera`, `against_wipers` and `wiper_errors` using the counts above and a day 96–125 camera window. `camera_growth` permits zero new work. `ocean_growth` proves the five-point lower comparison and checks the adverse endpoint against ten. `prior_limit` and `prior_caps` rule out an increment lead given a sufficiently high baseline. `doors` and `lamps` certify the additional-count thresholds. `mean_floor` and `notice_floor` cover the earlier PDF-only calculation. `archive_mean` and `archive_notice` use the expanded quarterly records. `during` and `nowhere` compare endpoints on monotone paths. `early_failure` and `all_six` cover the two receipt-clock windows. [CheckRemedy](../../proofs/CheckRemedy.lean) reads six sets of integer bounds from the public diagnostics and checks the day 180 verdicts and interval applications. The [companion](field.md#counting-the-same-vehicle-twice) explains `trim`, `bronco`, `overlap` and the distinct-unit proof. Lean cannot establish the reporting dates, the meaning of a field or the truth of a manufacturer's account. The data checks and the study's assumptions supply those links.

## Reproduction

Replay the [full release](../../releases/remedy-time-v1.json) with `just replay remedy-time-v1 remedy-time` using Git alone, or `just replay remedy-time-v1 remedy-time-data` with saved data. For the [earlier PDF-only calculation](../../releases/remedy-pdfs-v1.json), use `just replay remedy-pdfs-v1 remedy-time`. The [release guide](../../releases/#factories-and-suppliers) includes the corresponding Lean and graph commands.

From the repository root use the [locked environment](../../README.md). None of these checks downloads evidence.

| Check | What runs |
| --- | --- |
| `just verify-remedy-time` | Git only with cached Python. Rebuild the comparison lock, scores and diagnostics from saved aggregates. Run 16 tests. |
| `just verify-remedy-time-data .local` | Check the 65 private files under `.local/remedy-time/`. Rebuild the frame and quarterly rows and check counts and page anchors. Cache `cryptography==51.0.1` for encrypted PDFs. |
| `just verify-proofs` | Build the Lean library and applications and check compiled dependencies with the [pinned project](../../proofs/). |
| `just verify-knowledge` | Check the graph and verify the scope of evidence corrections. |

The [three frame inputs](frame-files.json) sit under `.local/remedy-time/v1/`. [Quarterly documents](reports-files.json) and [manufacturer documents](routes-files.json) use register keys plus `.pdf` under `reports/` and `routes/`. Place [the quarterly archive and dictionary](agency-files.json) in `.local/remedy-time/quarterly-v1/`. The [service bulletin and court extracts](review-files.json) sit in `.local/remedy-time/review-v1/`. The registers supply file sizes, source URLs and SHA-256 values. Text anchors cannot replace reading the documents. No vehicle identifiers are needed.

[Rule tests](test_bounds.py) include 5,929 exact error allowances. [Data tests](test_remedy_time.py) compare against 220 exhaustive timing cases each for levels and increments, 3,025 pairs of disclosure intervals and 55,987 configurations of overlapping records. A second implementation uses only the agency rows and integer products to verify 13,158 individual comparisons across 731 days and three timing conventions. Inspect `just knowledge why claim:remedy-growth` and `just knowledge impact research/remedy-time/routes-files.json#/documents/revisit --kind claim` for the distinction between the time series and evidence about duplicate work.
