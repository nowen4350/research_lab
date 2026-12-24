# When an update is ready for only some vehicles

The [main test](README.md) asks about a lead in reported completions. A second question matters for production models. Once software exists, what else must happen before a particular machine can use it? Ford's filings separate release, compatibility, installation and the closing of a service record.

The secondary comparisons below were fixed in the [protocol](protocol.md). Explanations from correspondence, changing populations and the overlap analysis are exploratory. The [source register](routes-files.json) keeps the dated versions separate.

## Six secondary comparisons

Cumulative software share minus cumulative physical share in percentage points at 180 days from agency receipt. The first four allow dealer service as an alternative. The last two have a software owner notice before receipt. The table uses [the same calculation](results.json) as the primary test. The links identify individual reports and service instructions. Use the [agency extract](agency.json) for the additional quarter rows, including the Kia seat count.

| Vehicle | Software campaign | Physical campaign | Range | More than ten points |
| --- | --- | --- | ---: | --- |
| Bronco | [22V825](https://static.nhtsa.gov/odi/rcl/2022/RCLQRT-22V825-3202.PDF#page=1) | [22V411 rear latch](https://static.nhtsa.gov/odi/rcl/2022/RCLQRT-22V411-8619.PDF#page=1) | −36.34 to −21.33 | Fails |
| Bronco | [23V165](https://static.nhtsa.gov/odi/rcl/2023/RCLQRT-23V165-6303.PDF#page=1) | [22V928 side sensor](https://static.nhtsa.gov/odi/rcl/2022/RCLQRT-22V928-1498.PDF#page=1) | −48.21 to −32.32 | Fails |
| F-150 Lightning | [23V801](https://static.nhtsa.gov/odi/rcl/2023/RCLQRT-23V801-8198.PDF#page=1) | [23V418 lightbar](https://static.nhtsa.gov/odi/rcl/2023/RCLQRT-23V418-4230.PDF#page=1) | −7.29 to +56.99 | Open |
| EV9 | [24V757](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V757-5541.pdf#page=1) | [24V962 seat bolts](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V962-3509.PDF#page=2) | +18.35 to +41.02 | Clears |
| Ocean | [24V865](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V865-9908.PDF#page=1) | [24V466 handles](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V466-9495.PDF#page=1) | +59.41 to +61.35 | Clears on levels |
| Ocean | [24V865](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V865-9908.PDF#page=1) | [24V499 pump](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V499-0601.pdf#page=1) | +79.47 to +88.52 | Clears on levels |

The second Bronco campaign revisits part of the first. These are two comparisons of related work. Neither is an independent replication or an observation about a software-only primary campaign. Both definite shortfalls can coexist with the primary clearances.

For the Lightning, [stability control software](https://static.nhtsa.gov/odi/rcl/2023/RCAK-23V801-3529.pdf#page=1) had two routes and [rear lighting](https://static.nhtsa.gov/odi/rcl/2023/RCAK-23V418-7223.pdf#page=1) required replacement. For the EV9, [cluster software](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V757-9102.PDF#page=3) allowed either route and [seat bolts](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V962-3509.PDF#page=2) needed verification. The [quarterly archive](https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_Qrtly_Rpts.zip) brackets seat completions between 12,109 and 16,216 of 22,883. The cluster campaign reached at least 12,636 of 14,163. This clears the ten-point hurdle on the receipt clock. On the notice clock the minimum lead is 9.77 points and the decision is open.

## The Bronco timeline

| Event | What it establishes |
| --- | --- |
| [June 2022 latch letter](https://static.nhtsa.gov/odi/rcl/2022/RCONL-22V411-0416.pdf#page=1) | The physical comparison allowed inspection and replacement only where needed. A completion can involve no new latch. |
| [November 3, 2022 filing](https://static.nhtsa.gov/odi/rcl/2022/RCLRPT-22V825-7442.PDF#page=1) and [December letter](https://static.nhtsa.gov/odi/rcl/2022/RCONL-22V825-6093.pdf#page=1) | Ford identified 47,046 model year 2021–22 Broncos. Automatic download depended on settings and connectivity. Dealers provided a fallback. |
| [March 2023 follow-up filing, page 4](https://static.nhtsa.gov/odi/rcl/2023/RCLRPT-23V165-2283.PDF#page=4) | Dealers had closed records for 1,651 vehicles with 8-inch SYNC screens. Ford said no intended remedy had been released for them, and no remote update had been applied. |
| [April 2023 interim notice](https://static.nhtsa.gov/odi/rcl/2023/RIONL-23V165-1564.pdf#page=1) and [May 9 supplement](https://static.nhtsa.gov/odi/rcl/2022/RCMN-22V825-6088.pdf#page=1) | The notice anticipated software during the second quarter. The later instructions still excluded 8-inch screens and listed 44,009 affected US vehicles. |
| [October 2023 notice](https://static.nhtsa.gov/odi/rcl/2023/RCONL-23V165-2138.pdf#page=1) | The follow-up software was now available. |
| [March 2024 owner notices](https://static.nhtsa.gov/odi/rcl/2023/RCONL-23V165-4547.pdf#page=1) and [dealer referral](https://static.nhtsa.gov/odi/rcl/2022/RCONL-22V825-8922.pdf#page=1) | One letter explains that a previous update lacked the required software. Another directs a small group to a dealer because remote installation was unavailable. |
| [May 9, 2024 supplement](https://static.nhtsa.gov/odi/rcl/2022/RCMN-22V825-1112.pdf#page=1) | Ford lists 44,234 US vehicles. It dates the initial remote launch to December 12, 2022 and the 8-inch launch to September 21, 2023 with an exception. Twenty identified 22.5 model-year vehicles required a dealer update. |

The [22V825 quarterly series](https://static.nhtsa.gov/odi/rcl/2022/RCLQRT-22V825-3202.PDF#page=1) uses 47,046 throughout. The original, interim and later populations differ. We cannot tell which vehicles changed membership. Hold the adverse 3,856 completions fixed and divide by each of 47,046, 44,009 and 44,234. Against at least [15,679 of 53,103 latch completions](https://static.nhtsa.gov/odi/rcl/2022/RCLQRT-22V411-8619.PDF#page=1), the resulting upper differences are −21.33, −20.76 and −20.81 points. The direction survives that denominator exercise. It could still reflect defect selection, availability or different inspection requirements.

The [second filing](https://static.nhtsa.gov/odi/rcl/2023/RCLRPT-23V165-2283.PDF#page=1) covers 1,651 vehicles. By the end of 2023 its [first available observation](https://static.nhtsa.gov/odi/rcl/2023/RCLQRT-23V165-6303.PDF#page=1) was one completion, bounding the earlier day 180 count from above. The [separate sensor action](https://static.nhtsa.gov/odi/rcl/2022/RCAK-22V928-1990.pdf#page=1) covered just 1,226 vehicles, with [397 reported complete](https://static.nhtsa.gov/odi/rcl/2022/RCLQRT-22V928-1498.PDF#page=1) by its day 107. Day 180 from the March 10 receipt fell on September 6, 2023, before the September 21 release for the 8-inch group described in the supplement. Starting at owner notice still leaves an upper difference of −26.10 points with the [additional quarters](agency.json). The first software series jumps by 27,765 to 39,297 in 2024 Q2. Aggregate counts cannot distinguish installations, catch-up reporting and administrative changes.

## Counting the same vehicle twice

The dealer closures are evidence about dealer records. The quarterly reports give no crosswalk showing which of those records, if any, entered **Total Remedied**. Subtracting all 1,651 automatically would assume the answer.

Suppose a fixed population of N units, C recorded completions from the original campaign, a subset of S units requiring a second check, and F successful second checks inside it. Count only original completions outside that subset plus successful rechecks. This assumes each outside completion qualifies and each inside completion needs a successful second check. Let J be the overlap of the original completed units and the entire recheck list. The effective count is C − J + F. Its exact integer range is

**max(0, C − S) + F through min(C, N − S) + F.**

For N = 47,046 and S = 1,651, taking [original](https://static.nhtsa.gov/odi/rcl/2022/RCLQRT-22V825-3202.PDF#page=1) and [second](https://static.nhtsa.gov/odi/rcl/2023/RCLQRT-23V165-6303.PDF#page=1) quarter counts as those margins gives the following hypothetical counts.

| Quarter end | Original C | Rechecked F | Possible distinct effective count |
| --- | ---: | ---: | ---: |
| December 31, 2023 | 10,104 | 1 | 8,454–10,105 |
| March 31, 2024 | 11,532 | 42 | 9,923–11,574 |

The lower endpoint results if all the second-check vehicles remain in C. The upper permits them all to have been excluded from C. These are separate cross-sections. The reports do not establish that a recorded recheck proves successful installation. Only **one extra aggregate per date**, J, is needed to collapse the range under the assumptions. For actual effectiveness, also verify version and installation by subgroup. An anonymized overlap count suffices for the first calculation.

[Rework](../../proofs/ResearchLab/Economics/Rework.lean) proves the union identity in `recover`, the full-inclusion specialization in `contained`, the finite-set inequalities in `bounds` and attainability for a four-cell table in `range`. The [applications](../../proofs/Studies/RemedyTime.lean) evaluate both ranges in `overlap`. They also prove the Bronco deficit above twenty points for every software denominator at least 44,009 in `bronco` and check the Tesla denominator below in `trim`. [Diagnostics](remedy_checks.py) check the inputs and [tests](test_remedy_time.py) enumerate small populations.

## A changed production boundary

The [June 19 Cybertruck trim filing](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V457-8511.PDF#page=1) lists 11,383 vehicles. [Tesla's later account](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V457-1465.PDF#page=3) says it confirmed on July 1 that another 767 vehicles had gone out despite the intended containment. It describes a July 3 amendment. The [July 29 version](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V457-1465.PDF#page=1) totals 12,150. Its narrative ends May 26 while the production-date field ends May 30. Keep both. In contrast the [initial](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V456-3775.PDF#page=1) and [later](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V456-1915.PDF#page=1) wiper filings both list 11,688.

Even assigning all [7,170 trim completions](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V457-7787.PDF#page=1) to the original, smaller population leaves a minimum camera advantage of 33.995 points using [26,365 of 27,185](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V718-1671.PDF#page=1). This deliberately favors physical service. It does not recover the earlier vehicles' outcomes or identify a common fleet.

## Did the same Ocean vehicles receive the whole update?

The [technical bulletin](https://static.nhtsa.gov/odi/rcl/2024/RCRIT-24V623-6104.pdf#page=1) identifies the US group of 7,745 and the braking change in OS 2.2. Its [labor entry](https://static.nhtsa.gov/odi/rcl/2024/RCRIT-24V623-6104.pdf#page=2) allots one six-minute unit to a remote software update. A billing allowance tells us little about hours spent developing, distributing and verifying the fix.

In the [June 13, 2025 status report](https://veritaglobal.net/fisker/document/2411390250613000000000004#page=4), the liquidating trustee describes a November 5 agreement to distribute OS 2.2 and a March amendment. Exhibit A (1047-1, pp. 2–3, §§1 and 5) also covers connected-car operations, maintenance systems and Azure and T-Mobile charges. Even with the software in hand somebody had to keep those services running.

Three sources use different measures.

- The [quarterly report](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V623-1218.PDF#page=1) lists 7,549 remedied entries out of 7,745 for 24V623 by March 31, 2025, or 97.47%. The other campaigns use different lists. The [handle table](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V466-9495.PDF#page=1) shows 3,074 of 8,204 by then.
- The [trustee's report, ¶21](https://veritaglobal.net/fisker/document/2411390250613000000000004#page=5) relays American Lease's estimate that roughly 86% of US Oceans had successfully received updates identified as OS 2.2.1 and 2.2.2. The passage supplies neither an exact denominator nor a vehicle crosswalk.
- The [Fisker Owners Association response of June 17, p. 3](https://www.veritaglobal.net/fisker/document/2411390250617000000000001#page=3) disputes that estimate and alleges that some partial updates counted as complete. It also questions the progress of hardware work. We have no adjudication or unit-level verification here. The allegation alone cannot correct a quarterly count. Inspections, inventory and the work covered by the successor could all matter.

**A consistency check.** Suppose the two software figures refer to the same 7,745 vehicles. Suppose every March remedy must count as successful in June. Give the approximate 86% an illustrative upper limit of 86.5%. These three premises cannot all hold. At most 6,699 vehicles fit that limit, leaving at least 850 March entries outside the June count. Keeping all 7,549 at that upper rate would require a June population of at least 8,728. Keeping the original denominator instead requires a tolerance of at least 1,147 whole basis points above 86%.

This is a test of the proposed match. The tolerance is a scenario. The description of the two later versions already gives a reason to doubt identical criteria. The number 850 does **not** estimate bad repairs. The [diagnostics](diagnostics.json) and [checks](remedy_checks.py) compute three separate bounds. [Rework.absent](../../proofs/ResearchLab/Economics/Rework.lean) bounds the difference of two finite sets. [`ocean_missing` and `ocean_nested`](../../proofs/Studies/RemedyTime.lean) establish the integer consequences under their respective hypotheses. Neither filing gives the missing February 16 count for the [primary test](README.md#which-missing-count-would-settle-a-comparison).

The [review register](review-files.json) identifies the bulletin and both court filings. The cache holds the original bulletin and two reviewed text extracts. The court PDF hosts declined direct downloads from the research server. Their digests cover the extracts available for replay. Check the linked filings for context, attribution and document versions.

## Work before the clock starts

- **Tesla.** [Camera deployment](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V718-2751.PDF#page=2) began on or shortly after September 19, 2024. The filing is dated September 26. The filing does not count installations at receipt.
- **Fisker.** The [August 8 stop-sale](https://static.nhtsa.gov/odi/rcl/2024/RCMN-24V623-1563.pdf#page=1) required an update before shipment and sale. The [August 20 report](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V623-4782.PDF#page=3) describes OS 2.2 over the air. Compare [door inspections](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V466-4451.PDF#page=3) and [pump replacement](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V499-8570.PDF#page=3). For the separate secondary campaign, [OS 2.0 with Automatic Vehicle Hold](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V865-9463.PDF#page=2) was released March 11, 2024, before the November 15 filing. Its [quarterly table](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V865-9908.PDF#page=1) lists 7,181 of 7,745 remedies through September 30. That leaves only 564 possible new completions, or 7.28% of the population. Both secondary Ocean comparisons fail the ten-point test on increments even if physical work added nothing. All three prefiling rows were submitted December 23. If dates can extend through submission, this bound disappears.
- **Rivian.** [24V827](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V827-4035.PDF#page=1) counts only 5,128 vehicles that previously installed the suspect feature. Rivian reports disabling it remotely on October 18, 2024 and describes all affected vehicles as remedied that day. Its [chronology](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V827-4035.PDF#page=3) dates the new update to October 19. Receipt was November 1 and the [notice field](https://static.nhtsa.gov/odi/rcl/2024/RCLQRT-24V827-4142.PDF#page=1) December 18. The pair meets the written eligibility rule. An installed population can be unusually easy to reach. The [headlamp campaign](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V085-6011.PDF#page=3) required replacement modules and its [interim letter](https://static.nhtsa.gov/odi/rcl/2025/RIONL-25V085-3950.pdf#page=1) deferred repairs. The other pair compares [highway assistance software](https://static.nhtsa.gov/odi/rcl/2025/RCAK-25V585-7198.pdf#page=1) with [turn signal inspection or replacement](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V387-6543.pdf#page=3). The [quarterly archive](agency.json) fills both missing physical series. Treating the October 18 disablement as complete gives zero subsequent new remedies for 24V827. The ten-point increment prediction then fails regardless of the headlamp count.

The [ceiling calculation](diagnostics.json) and [proof](../../proofs/Studies/RemedyTime.lean) in `prior_caps` require a fixed cohort. Any completion credited before the clock starts reduces the remaining possible gain, even against a comparison group that makes no progress.

For a direct test of replication cost, freeze the eligible cohort before rollout. Obtain baseline version counts, first compatible release, remote acknowledgments, dealer work, verified installations and later corrections by hardware type. Measure time and labor per accepted unit. Preserve the offer, first attempt, verified repair and rework as separate events. The [next question](../../frontier/questions.md#capacity-remedies) specifies a held-out check.
