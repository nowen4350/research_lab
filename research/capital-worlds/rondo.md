# Does faster AI serving count as another chip order?

**With eight Huawei Ascend 910C processors, changing scheduling software raised the largest tested fleet meeting one customer rule from 24 to 32 robots. Under another rule it stayed at 24.** The comparison covers two of the four simulated workloads, with the other two missing both thresholds. Four of my five predictions failed. No new hardware was added. The task simulations do not measure accepted factory units per hour.

[Five calls](rondo-plan.md) · [Prediction digest](rondo-lock.json) · [Reported data checks](rondo-margins.json) · [Results](rondo.json) · [Implications for China and the US](execution.md)

## What was frozen

Commit `59f54b5` fixed the predictions, paper hash and score before reading the individual seed tables and extracting the figure. This is **partially sighted**. I had read the headline, parts of the paper and some higher-load averages. The text and diagrams were already downloaded. The transfer to the lighter load of 16 was the cleanest part of this test. I knew its table existed. Even there I had seen the broader claims.

[RONDO, sections 5.1–5.3](https://arxiv.org/pdf/2612.00673#page=7) tests the π0.5 robot policy on LIBERO simulations using eight Huawei Ascend 910C processors. Compare six serving methods, three fixed step schedules among them. Processing requests in segments lets a server reuse capacity when one request finishes early. A scheduling change can matter even with the same model, processor count and tasks. This study says nothing about what it cost to design the new software.

Each task reports a goal outcome and a timing outcome. The timing test requires an initial response in budget and an action at every required control tick. Count only episodes meeting **both**. A buyer who can pause the process can instead pay for completion alone. A buyer who cannot pause may reject a successful late task.

## Decision and denominator

The [appendix tables](https://arxiv.org/pdf/2612.00673#page=15) give the two percentages per seed, separately. For a common population the overlap is at least max(0, goal + on time − 100%) and at most the smaller percentage. Both endpoints can be attained when nothing else about the joint distribution is known. A per-request deadline rate cannot be substituted for an episode rate.

The tables give whole percentages, so widen by half a point, the display rule specified in advance. Clip to 0–100%. Average the five seed bounds, each seed receiving weight 1/5, then compare schedules. This gives a conservative envelope over possible reported rates. It does not address sampling error or transfer to production. An advertised lead is secure only if its lower endpoint exceeds the competitor's upper endpoint. A load qualifies if its lower endpoint meets the customer's minimum. Count only the tested loads 16, 24, 32 and 48.

| Prediction | Required out of four | Observed | Passed |
|---|---:|---:|---|
| RONDO securely beats Round-5 at 16 | At most 1 | 2 | No |
| Round-5 clears 60% at 16 | At least 3 | 2 | No |
| RONDO securely beats all fixed schedules at 24 | At least 2 | 1 | No |
| RONDO doubles a positive Round-5 load at 60% | At least 2 | 0 | No |
| RONDO's best guaranteed volume uses fewer than 48 | At least 3 | 4 | Yes |

I expected extra scheduling work to matter less at low load and to permit a large expansion at higher loads. At 16, RONDO's lower endpoint beat Round-5's upper endpoint by 5.1 and 2.3 percentage points in the two slower conditions. At 24, only the 4.5 Hz comparison clears all fixed schedules, by 1.3 points. At 7.5 Hz, RONDO's lower endpoint is 70.2%, versus Round-5's upper 75.1%. The ordering is open.

### What the buyer can order

Largest tested load meeting the rule, Round-5 → RONDO. A dash means no tested size passed. These are four different workloads. The two step distributions change computation per request, and Hz denotes the action clock.

| Step range | Hz | 50% timely success | 60% | 70% |
|---|---:|---:|---:|---:|
| 4–32 | 4.5 | 24 → 32 | 24 → 24 | — → 24 |
| 4–32 | 6.5 | — → — | — → — | — → — |
| 2–16 | 7.5 | 24 → 32 | 24 → 24 | — → 24 |
| 2–16 | 10.0 | — → — | — → — | — → — |

The 60% floor was the primary decision. The 50% and 70% checks were specified sensitivities. These are illustrative tolerances for a simulated benchmark. They are unsuitable as safety or reliability standards. Materially higher reliability on the real task may be required. The two faster conditions admit no positive credit here, leaving open a smaller fleet, a different computer or a change in the task.

## Counting output changes the purchase

Send one trial to each robot. Multiply load by its timely-success fraction. This is a batch of work under common episode rates. Elapsed time, interventions and restart losses are unknown. The lower endpoint is a maximin criterion. The upper endpoint is optimistic. Either can be wrong for actual operation.

| Hz | Best guaranteed batch with a fixed schedule | RONDO guaranteed at 24 | Gain in the guarantee | Best possible fixed batch |
|---|---:|---:|---:|---:|
| 4.5 | 16.416 | 18.528 | 12.9% | 21.744 |
| 6.5 | 6.944 | 8.016 | 15.4% | 13.752 |
| 7.5 | 15.552 | 16.848 | 8.3% | 22.416 |
| 10.0 | 6.848 | 8.496 | 24.1% | 15.696 |

Across all four conditions, Round-5 maximizes the fixed schedules' lower endpoints. RONDO improves every one. Its lower endpoint also falls below the best fixed schedule's upper endpoint in all four. This is a gain in a **guarantee** with incomplete information. It does not identify the true volume ranking. At 4.5 Hz the guaranteed RONDO comparison between 24 and 32 is particularly fragile, 18.528 versus 18.432. A modest change in cycle time could readily dominate the difference.

RONDO's guaranteed batch rule selects 24 in all four settings. Maximizing the optimistic bound or counting only goal completions selects 48 in all four. When an operator or supplier can choose the dashboard, record both metrics on the same ordered trials. The reason to request this information is the change in the decision itself.

## Source checks and two ways of weighting

[The parser](rondo_source.py) recovered 96 schedule conditions × five seeds and 50,728 completed episodes across the four appendix tables. Repeated seeds and similar workloads are dependent. The 96 comparisons are not independent replications. The reported per-seed episode average is consistent with each total. The two percentage means and mean delay agree with the displayed seeds within joint rounding. Keeping seeds separate tightens at least one endpoint in 10 of 96 conditions. Pooling first leaves the five call counts unchanged.

The program separately reads [Figure 6](https://arxiv.org/pdf/2612.00673#page=9) from its vector bars, color legend and axes. It checks all 144 bars covering loads of 24, 32 and 48. **Nineteen exceed the prespecified tolerance of 0.2 percentage points** against the average of the rounded seed values, with a maximum gap of 0.357 points. All 144 round to the displayed table means. At 48 robots and 10 Hz the prose gives Round-1 a 32.8% goal rate. The bar reads about 33.60%, the rounded seed mean is 33.6% and the displayed average is 34%. The bar implies a RONDO lead close to 4.8 points, against the text's 5.6. The [flag list](rondo-margins.json) preserves every exception. Keep the seed tables primary.

As a further check after scoring, give each completed episode equal weight. Their distribution across seeds is missing. For each possible positive seed count, convert each rounded percentage into a range of integer numerators. Use the overlap formula on those counts. Across seeds, track the minimum and maximum joint counts at each feasible cumulative denominator. Require the total reported by the paper. This is exact for the selected information set, which excludes the rounded aggregate means and plot values as extra constraints.

For 24 at 4.5 Hz, RONDO permits **311–325 out of 407** versus **266–309 out of 399** on Round-5. Even the guaranteed count exceeds the comparison's upper count. As rates, 311/407 is lower than 309/399. The secure percentage lead disappears. The first two calls now have counts one and two, the third zero, the last two unchanged. No wall-clock throughput comparison follows from unequal denominators alone. Conditioning on completed episodes might hide work still running at the end.

## What the simulation can miss

[Kairos](https://arxiv.org/pdf/2605.11381#page=9) replays task traces. In its [separate physical test](https://arxiv.org/pdf/2605.11381#page=12) of a two-arm handoff, adding recorded delays yielded 13–14 successes out of 20 per arrival rate against 13/20 on the original trace. This is one reason a requirement of zero late actions could be too strict for some tasks. The scheduler labeled Kairos in the RONDO comparison uses its own implementation and backend. Avoid treating that comparison as a reproduction of the original study. [A separate hardware study](https://arxiv.org/pdf/2610.05062#page=11) reports that the accuracy penalty from overlapping inference varies by architecture and the energy tradeoff by platform. The [industrial picking study](../productive-capacity/robotics.md) also shows that the cost of two different errors can reverse a choice.

The next test should record the joint outcome, wall-clock time, all initiated episodes, pauses and interventions on identical hardware, model and task under both schedulers. Identify which tasks can safely wait before measuring the effect of delay. Include a non-AI controller where applicable. A benchmark win without a gain in accepted work per scheduled hour would reject a direct factory multiplier.

## Proofs and checks

[JointService.lean](../../proofs/ResearchLab/Economics/JointService.lean) builds on [the existing integer overlap argument](../../proofs/ResearchLab/Economics/Exposure.lean). Theorems `ordered`, `band`, `order` and `sharp` characterize every attainable joint total on the chosen tick grid over strata with interval marginals. `robust` and `guarantee` prove the strict comparison and threshold rules. `blur` shows why pooling can lose information. `scale` preserves endpoints at finer common scales. The integer episode allocation is checked separately in Python.

[RobotDeadline.lean](../../proofs/Studies/RobotDeadline.lean) verifies the load choice in `chosen`, service comparisons in `certified` and `decision`, the denominator example in `weighting` and the selected equal-weight envelope in `accepted`. [The scorer](rondo.py) checks the lock and rebuilds [the results](rondo.json) from the aggregates. [Tests](test_rondo.py) compare integer bounds with exhaustive tables and all two-seed splits in a small domain. See [commands and archived input requirements](execution.md#checks).
