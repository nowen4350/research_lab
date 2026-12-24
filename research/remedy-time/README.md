# Does an over-the-air recall reach vehicles sooner?

**Three clear leads, three unresolved, no decisive losses in the primary set.** We predicted a lead of more than ten percentage points in all six comparisons by day 180. The universal prediction remains open. When we ask how much work had to occur *after* the filing, none of the six establishes that large a lead. If we credit Rivian's prefiling remedy, one pair definitely fails that second test. Two Ford campaigns with a dealer option also trail on the original cumulative measure in the [secondary set](field.md#six-secondary-comparisons).

This is a test of a proposed advantage of software capital. Distributing one change to many existing machines could save a physical visit. Manufacturer reports measure progress through a campaign. A visit, a verified installation and the cost of producing the change require other evidence. The [companion investigation](field.md) shows why even a closed service record can be misleading.

## The test we committed to

We [committed the protocol and predictions](https://github.com/nowen4350/research_lab/commit/12dfe51debb3707473effea9e25bd0c4200c7673) before consulting the selected completion tables. The outcomes are historical. We already knew the campaigns, routes, populations and notice dates. A later extract can incorporate revisions. The [protocol](protocol.md) fixes the comparison, 180-day clock, strict hurdle, handling of missing data and stress tests. The [lock](pairs-lock.json) preserves all 15 pairs. Neither a weak comparison nor a missing table can trigger a replacement.

The [December 24, 2026 US recall file](https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_POST_2010.zip) has 250,320 rows. [Selection](frame.py) yielded 5,438 vehicle campaigns received in 2020–25, including 124 with an over-the-air mention in the [corrective action field](https://static.nhtsa.gov/odi/ffdd/rcl/RCL.txt). Matching required the same manufacturer and set of make, model and year labels, receipt within 182 days, at least 1,000 units each and at most a fourfold difference in population. We hand-classified the 24 surviving campaigns from their summaries. The [frame](frame.json) retains the odd labels and a hash of each summary. Three pairs involving combined work or a superseded update were excluded. Six other pairs are secondary.

A primary software summary lists an over-the-air remedy alone and has an owner notice date on or after receipt. Its comparator lists physical service or inspection. A route in a summary describes an **offer**. The method used by each owner remains unknown. The four software campaigns and six physical ones can cover different vehicles. They differ in urgency, access, production dates, lead time and the need for parts.

## Six results on the receipt clock

Each cell gives software minus physical in percentage points, rounded for display. Clear means the whole interval exceeds 10. Open includes both a pass and a failure. The endpoints are compatible extremes under the stated assumptions. They carry no sampling probabilities. The campaign links open the selected quarterly tables. A missing table links to the remedy filing instead.

| Manufacturer | Software campaign | Physical campaign | Day 180 range | Decision | Errors per side to erase a lead |
| --- | --- | --- | ---: | --- | ---: |
| Tesla | [24V718 camera](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V718-1671.PDF#page=1) | [24V456 wiper](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V456-6459.PDF#page=1) | +38.86 to +100.00 | Clear | 2,360 |
| Tesla | [24V718 camera](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V718-1671.PDF#page=1) | [24V457 trim](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V457-7787.PDF#page=1) | +37.97 to +79.88 | Clear | 2,349 |
| Fisker | [24V623 OS](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V623-1218.PDF#page=1) | [24V499 pump](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V499-0601.pdf#page=1) | +27.83 to +88.32 | Clear | 682 |
| Fisker | [24V623 OS](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V623-1218.PDF#page=1) | [24V466 handles](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V466-9495.PDF#page=1) | +7.76 to +61.16 | Open | — |
| Rivian | [24V827](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V827-4142.PDF#page=1) | [25V085 headlamp, table missing](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V085-6011.PDF#page=1) | 0.00 to +100.00 | Open | — |
| Rivian | [25V585](https://static.nhtsa.gov/odi/rcl/2025/RCLQRT-25V585-8261.pdf#page=1) | [25V387 turn signals, table missing](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V387-6543.pdf#page=1) | −0.44 to +99.73 | Open | — |

For example, Tesla reported 26,365 of 27,185 camera remedies by day 96. Even if it finished no more by day 180 and **all** 6,793 of 11,688 wiper remedies through day 195 were already done by day 180, the difference is 38.86 points. Different denominators matter. With fixed populations it takes permission to overstate the first count and understate the second by up to 2,360 **each** to erase the strict ten-point lead. The tolerance tells us how much error would matter. The actual error rate is unknown.

[All six specifications for all twelve scored pairs](results.json) use exact fractions for decisions. At 90 and 365 days only the Fisker pump comparison clears. At 180 days from the owner notice field, Tesla versus wipers and Fisker versus pumps clear. The other four are open. Allowing observation dates through submission or using only the frame populations leaves the original three clearances intact. No primary variant yields a definite failure. The physical comparison of wipers minus trim, both filed June 19, 2024, ranges from −59.01 to +38.00 points at 180 days. That control cannot rule out a large gap between two physical remedies.

## How much changed after filing?

**Exploratory.** Ask for the count newly recorded between receipt and day 180, still divided by the full campaign population. No selected primary table observes day zero. If its first entry is 26,365 then anywhere from zero to 26,365 could already have been complete at receipt. The [camera filing](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V718-2751.PDF#page=2) describes deployment around a week before filing. The [Rivian filing](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V827-4035.PDF#page=1) explicitly describes completion before filing. Their high eventual shares alone say little about work after receipt.

For a fixed denominator let [L, U] bound cumulative completions at the deadline and let C be the smallest reported count, or the population when reports are absent. When all observations start strictly after receipt, the exact interval for new completions using those tables alone is **[max(0, L − C), U]**. Any larger claim needs information about the baseline. The [calculation](remedy_checks.py) checks dates, ordering and populations before applying it.

| Same six pairs in table order | Minimum new share difference | Maximum |
| --- | ---: | ---: |
| Camera minus wiper | −58.12 | +100.00 |
| Camera minus trim | −59.01 | +100.00 |
| Ocean OS minus pump | +5.84 | +97.47 |
| Ocean OS minus handles | −14.23 | +97.47 |
| Rivian minus headlamp | −100.00 | +100.00 |
| Rivian minus turn signals | −100.00 | +99.73 |

The [Ocean OS table](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V623-1218.PDF#page=1) moves from 1,703 at day 41 to 3,503 at day 133. At least 1,800 of 7,745 count as new. The [pump record](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V499-0601.pdf#page=1) caps new work at 1,313 of 7,545 by day 182. The lower difference is 5.8385 points. This one comparison establishes a positive difference in new reported work. It still allows a difference below ten. These bounds deliberately use the tables alone.

**Add the manufacturer's account.** If disabling the feature remedied all 5,128 Rivians by receipt, the most that campaign could add is zero. Even a headlamp campaign with no new work would then tie it. That pair, and therefore any claim that all six earn a ten-point lead in new work, fails under this extra premise. The *cumulative* prediction stays open. A [separate Fisker campaign](field.md#work-before-the-clock-starts) gives two more failures on increments using quarter-end dates alone.

## What averaging hides

**Exploratory.** The six equal-weight differences average somewhere between +18.66 and +88.18 points at day 180. Reusing a software campaign gives it the same outcome both times. Giving each of the four software campaigns equal weight lowers the floor to +13.94. Even the least favorable choice of one pair per maker among eight possibilities gives +15.10. Removing Tesla lowers the floor to +8.79. Starting at notice gives +8.61 across the original six. Removing just the [pretreated Rivian campaign](field.md#work-before-the-clock-starts) leaves three clearances in five pairs and a +22.40 floor on the receipt clock. A strong average can coexist with an unresolved universal prediction. The [diagnostics](diagnostics.json) keep those questions separate. There is no random sample, independent replication count or estimate of an AI productivity effect.

## Which missing count would settle a comparison?

**Exploratory.** Obtain one cumulative report exactly at the indicated deadline and keep all remaining uncertainty on the opposite side. Thresholds use the frozen populations. Counts in between leave the comparison open.

| Requested count | Clears if | Fails if |
| --- | ---: | ---: |
| 24V623 on February 16, 2025 against 24V466 | ≥3,677 | ≤3,586 |
| 25V085 on August 12, 2025 against 24V827 | ≤15,533 | ≥15,534 |
| 25V387 on December 8, 2025 against 25V585 | ≤24,970 | ≥25,019 |

For the first pair 3,503 to 7,549 OS completions are still consistent with the data. Handles are bounded much more tightly at 2,979 to 3,074 on December 17, 2024. An exact handles count within those bounds cannot alone settle the prediction. The headlamp count would always settle its pair. If all that is available is a quarterly report, use its date to bound the requested count before comparing. A current completion total can be too late.

## What the records support

The [search register](search.json) records 18 local abstract queries across PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, newest first, at most eight results each, no year limit. Fourteen queries returned nothing. Nine hits across the others supplied no campaign outcomes. Two [methodological](https://arxiv.org/abs/1802.10490) [leads](https://arxiv.org/abs/2210.13863) on interval data are background only. We derived and checked the bounds independently.

We searched for manufacturer reports on NHTSA by campaign number, manufacturer code, remedy terms and quarterly or annual document type. The [report register](reports-files.json) pins 27 PDFs. [Parsing](quarter_tables.py) read 90 rows, including 31 repeats with no changed numerical fields. We selected the latest accessible table by printed date for 16 of 19 scored campaigns. Its 59 rows agree with the frame's populations and corresponding notice dates. The [selected versions](results.json) and [quarter rows](reports.json) preserve the choice. A report can arrive long after the period it describes.

For 25V085, 25V387 and the secondary Kia 24V962 we found remedy records but no usable completion tables. The portal denied access in this environment and a legacy archive host failed to resolve. Index searches, including alternate number formats, did not close the gaps. Each missing series keeps its full zero-to-one support. Coverage is conditional on retrieval. A blank does not imply zero completions or failure to report.

[49 CFR §573.7](https://www.law.cornell.edu/cfr/text/49/573.7) describes reporting periods and inspections. We read **Total Remedied** as defined on the [quarterly form](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V718-1671.PDF#page=1). It can include inspections requiring no remedy and returns to inventory. We keep removed and unreachable units in the population. We assume a fixed cohort with valid nondecreasing cumulative counts and use elapsed days from agency receipt. For each observation we use quarter end, widening back to submission when filed early. The late variant widens either way through submission. The quarter number alone is an unreliable measure of campaign age.

Take the largest count definitely on or before the deadline and the smallest definitely on or after it. Missing limits are zero and the population. For the lower difference subtract the physical upper share from the software lower share. Reverse the endpoints for the upper difference. [Bounds](bounds.py) also handles population uncertainty specified in the protocol. In the selected tables the denominators match. Changed membership, revisions to earlier counts or a different meaning of completion would require rechecking these assumptions. The [Ford and Tesla filings](field.md) show where to look.

## What Lean proves

[Completion](../../proofs/ResearchLab/Economics/Completion.lean) treats time as integer days and counts as integers in a fixed population. `necessary` bounds any nondecreasing history. If windows for strictly different counts are ordered and disjoint, `attain` constructs a history for every intermediate integer. It dates lower observations early and higher ones late. `feasible_iff`, `endpoints` and `sharp` make those limits exact. `every` and `possible` test the adverse and favorable corners when the two histories may be combined freely and both intervals are feasible. The share interpretation of `Leads` requires positive populations and a positive threshold denominator. `error_budget` accounts for clipping at zero and at the population. `growth_iff` and `growth_sharp` lift an admissible history to any feasible baseline when the clock starts strictly before the reports.

[Applications](../../proofs/Studies/RemedyTime.lean) check `camera`, `against_wipers` and `wiper_errors` using the counts above and a day 96–125 camera window. `camera_growth` permits zero new work. `ocean_growth` proves the five-point lower comparison and checks the adverse endpoint against ten. `prior_limit` and `prior_caps` rule out an increment lead given a sufficiently high baseline. `doors` and `lamps` certify the additional-count thresholds. `mean_floor` and `notice_floor` compare the arithmetic under the two clocks. The [companion](field.md#counting-the-same-vehicle-twice) explains `trim`, `bronco`, `overlap` and the distinct-unit proof. Lean cannot establish the reporting dates, the meaning of a field or the truth of a manufacturer's account. The data checks and the study's assumptions supply those links.

## Reproduction

From the repository root use the [locked environment](../../README.md). None of these checks downloads evidence.

| Check | What runs |
| --- | --- |
| `just verify-remedy-time` | Git only with cached Python. Rebuild the comparison lock, scores and diagnostics from saved aggregates. Run 12 tests. |
| `just verify-remedy-time-data .local` | Check the 60 private files under `.local/remedy-time/v1`. Rebuild the frame and quarterly rows and check counts and page anchors. Cache `cryptography==51.0.1` for encrypted PDFs. |
| `just verify-proofs` | Build the Lean library and applications and check compiled dependencies with the [pinned project](../../proofs/). |
| `just verify-knowledge` | Check the graph and verify the scope of evidence corrections. |

The [three frame inputs](frame-files.json) sit at the root of the private cache. [Quarterly documents](reports-files.json) and [manufacturer documents](routes-files.json) use register keys plus `.pdf` under `reports/` and `routes/`. The registers supply file sizes, source URLs and SHA-256 values. Text anchors cannot replace reading the documents. No vehicle identifiers are needed.

[Rule tests](test_bounds.py) include 5,929 exact error allowances. [Data tests](test_remedy_time.py) compare against 220 exhaustive timing cases each for levels and increments, 3,025 pairs of disclosure intervals and 55,987 configurations of overlapping records. Inspect `just knowledge why claim:remedy-growth` and `just knowledge impact research/remedy-time/routes-files.json#/documents/revisit --kind claim` for the distinction between the time series and evidence about duplicate work.
