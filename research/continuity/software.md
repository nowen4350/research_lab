# When does cheaper coding buy more output?

**A small gain can survive, then become hard to distinguish from uncounted work.** In our reanalysis of the later METR sample, the median developer’s rate ratio was 1.121 for initial implementation and 1.011 including recorded changes after review on the same 773 tasks. The pooled ratio was 1.052 before and 1.012 after. These numbers concern a particularly selected sample and value a task at its own original time estimate. They are not the authors’ regression coefficients.

## Unit of account

What is the cost of getting a comparable issue to review? An issue count gives the same credit to a typo and a migration. For each developer we instead sum **pre-assignment estimates of minutes without AI** for completed tasks, then divide by actual implementation minutes. Take the ratio under access to AI over no access. This fixes a measure of task size before assignment, while leaving estimation errors, quality, review queues and customer value outside. Use access as assigned, even when developers may not have used the tool.

[The registered comparison](coding-protocol.md) knew the [early study](https://metr.org/Early_2025_AI_Experienced_OS_Devs_Study-paper.pdf) and [authors’ warning about the later data](https://metr.org/blog/2026-02-24-uplift-update/?trk=public_post_comment-text). It fixed the metric before viewing the rows. The early file covers only completed work. The later file includes new tasks by returning and new participants. We neither link their identifiers nor interpret the difference as a time trend. See the authors’ [early](https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs/tree/7ff2d7670235f531dff77eff58355bd77392f396) and [later](https://github.com/METR/Measuring-Late-2025-AI-on-OSS-Devs/tree/55f007216a26493f0a9b7650ab3191cad7fb9e7f) data descriptions.

| Sample | Eligible tasks, no access / access | ≥2 per arm, developers | Tasks retained | Median rate ratio | Pooled | Individuals above 1 / at least 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Early 2025 | 110 / 136 | 15 of 16 | 244 | 0.754 | 0.825 | 4 / 0 |
| Late 2025 | 365 / 459 | 34 of 57 | 773 | 1.121 | 1.052 | 20 / 4 |

Both directions passed the stated test. Rates for all eligible tasks pooled before the minimum-per-person filter were 0.831 and 1.084. By comparison, ratios of summed expected unaided time to expected aided time for the same all-eligible populations were 1.311 and 1.421. Forecasts were more optimistic. Requiring five tasks per arm instead of two changes the two medians to 0.843 and 1.014. The late subset of 29 new entrants eligible under the primary rule gives 1.011. Only five returning developers qualified. Self-selection and different work mixes make any participant contrast exploratory.

## Follow the same tasks

Add only developer minutes spent responding to review. No missing review time is filled with zero. In the early sample 230 issues had reported revision time and 228 qualified within developers. The median on those pairs moved from 0.718 to 0.686. In the late sample all 824 eligible issues had a review entry. The same 34 developers and same 773 tasks support the main and revision comparisons.

| Late sample | No access | Access |
| --- | ---: | ---: |
| Retained tasks | 348 | 425 |
| Estimated unaided minutes | 61,300 | 72,174 |
| Initial minutes | 60,129 | 67,306 |
| Recorded revision minutes | 4,872 | 8,349 |
| Tasks with positive revisions | 120 | 149 |
| Total counted minutes | 65,001 | 75,655 |

A difference of medians can be misleading. The ratio declined for 16 developers, increased for 13 and stayed the same for five. The median **within-person change** was zero. Different people can occupy the middle before and after. In contrast, deleting any single task while retaining the initial set of developers leaves the cross-sectional median shift between −0.143 and −0.037. Capping every task's revision time at 60 minutes lifts the later adjusted median from 1.011 to 1.095. That is a sensitivity check that discards real recorded effort. Counting tasks equally instead of using their estimates gives 1.049 pooled including revisions.

## What would erase the gain?

Let `a` and `b` denote **extra unrecorded person-minutes per issue** with and without access. They could include reviewer or integration work. At equal cost per minute and fixed credited output, the pooled late result still favors access exactly when

`a < 2.0624 + 0.96407 b`, rounded.

The threshold with `b = 0` was 8.21 minutes before adding the reported revisions. The unrecorded minutes are unknown on **both** sides. Two minutes on both sides would still leave a gain. This is a requirement for a future measurement, not a claim that reviewers actually spent the difference.

[EffectiveCapital.revisions and hidden_time](../../proofs/Studies/EffectiveCapital.lean) prove the exact boundary with nonnegative additions. [Serving.review](../../proofs/ResearchLab/Economics/Serving.lean) proves the general comparison for positive adjusted times. They apply only to the pooled rows in this table. [The replay](coding.py) checks [all counts and exact fractions](coding.json) and the Lean input check binds these totals to those literals.

## Selection can dominate

The late release contains 1,134 rows. Of 523 no-access assignments, 368 were complete. Of 611 access assignments, 460 were complete. Four completed tasks lacked positive implementation time. In addition to 244 incomplete and 57 ditched tasks, five rows had status labels outside the three in the README. The status column and completed subset were usable. We excluded all five with the other non-completions and report the discrepancy in [the status counts](coding.json). Missing time and task selection are separate problems.

For a different accounting question, fix all eligible completions and charge the **recorded** initial time on the incomplete and ditched tasks without giving them output credit. This adds 7,529 and 4,736 minutes to the two arms. The resulting pooled ratio is 1.138. Another 108 and 111 incomplete or ditched tasks respectively lack times. With unlimited missing minutes either ranking is possible. Neither that exercise nor the primary test captures future completions, parallel work, review waiting time or developer choice of what to submit. METR explicitly cautions against using the second sample as a current productivity estimate.

## What this says about capital

A tool can expand effective capacity at a stage and leave another stage in control of shipments. A [matched study of developer telemetry](https://www.nber.org/papers/w35275) reports a large difference between activity and releases, about +240% cumulative for commits versus about +30% for releases. The design, work unit and participants differ. Do not combine those estimates with the ratios above. The [earlier lab model](../productive-capacity/production.md) and [delivery study](../delivery-frontier/) make the same distinction about bottlenecks. [The service model](science.md) adds yield, review and shared capacity. [The serving audit](serving.md) looks at how much inference prices could matter.

For the next test randomize access over staffed work periods, track comparable accepted work through release and a fixed defect follow-up, record all human time including review and non-completion, and report queue wait separately. Use the break-even calculation to decide what measurement precision is worth paying for. An owner who holds the customer relationship or scarce complementary equipment can capture gains even when the software supplier loses pricing power.
