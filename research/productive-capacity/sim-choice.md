# Can free simulation choose the right robot controller?

**Sometimes. On the same four jobs, the answer changed sign when we changed simulators.** A buyer can create custom software instantly. Grant free evaluation of every candidate in a simulated environment. Deployment uses one controller at a time. Can the buyer improve physical success by choosing separately for each job?

## A retrospective test

The [protocol](sim-choice-protocol.md), [decision rule](sim_choice.py) and [digest](sim-choice-lock.json) were committed in `a759c25` before lab scoring. The paper was public, including all physical results. I already knew the reported direction of an aggregate comparison, the simulation rows and one of three WidowX hardware rows. I had not reviewed Google Robot hardware rates. Simulator authors could tune against physical observations. Treat this as an in-paper decision comparison.

[SIMPLER, PDF p. 19, Tables IV and V](https://arxiv.org/pdf/2405.05941#page=19) supplies simulated and physical success rates at printed precision. Choose the best simulated controller for each of four task families or choose one by its mean simulated performance across all four. Equal weights, ties to the earlier printed row, one fixed choice **per robot**, no charge for changing policies. Each reported result below is a mean of physical success percentages. It gives the same weight to each task regardless of its trial count.

| Robot and simulation score | One fixed | By task | Gain, points | Matches a physical maximum | Perfect check of top two | Best available per task |
|---|---:|---:|---:|---:|---:|---:|
| Google Robot, Visual Matching, primary | 63.525 | 71.575 | +8.050 | 3/4 | 72.925 | 73.250 |
| Google Robot, Variant Aggregation | 54.875 | 53.525 | −1.350 | 1/4 | 72.925 | 73.250 |
| WidowX, Visual Matching | 26.450 | 26.450 | 0 | 3/4 | 30.625 | 30.625 |
| WidowX, simulated grasp only | 26.450 | 30.625 | +4.175 | 4/4 | 30.625 | 30.625 |
| Both robots, Visual Matching | 44.988 | 49.013 | +4.025 | 6/8 | 51.775 | 51.938 |

Uniform choice averaged 44.138% on Google Robot and 15.617% on WidowX. All four specialized rules beat that weak alternative. The primary rule passed its harder fixed-policy comparison even after deleting any single task and keeping the remaining choices unchanged. Gains ranged from 3.33 to 10.73 points. On WidowX, the grasp score happened to select physical winners while overstating their final mean success by 33.975 points. An accurate ordering can coexist with a bad estimate of output.

## Can additional options hurt?

Average over all equally likely menus of each size, always selecting by simulated score for each job. Six Google Robot controllers give 63 nonempty subsets per screen. Three WidowX controllers give seven. The 140 menus reuse the same observations.

| Available controllers, Google Robot | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| Physical success after Visual Matching, % | 44.14 | 58.93 | 64.97 | 67.56 | 69.46 | 71.58 |
| Physical success after Variant Aggregation, % | 44.14 | 55.77 | 59.32 | 58.33 | 56.34 | 53.53 |

The second rule did worse with six than with three. Both screens put strong choices in the top two. Perfectly distinguishing between those two would have recovered 19.4 points for the second screen at full size. That calculation consults the published physical rates. Real validation costs time, has noise and can change the equipment. A buyer can also stick with the old policy. See [the exact search example](simulation.md) for the assumption that makes more search safe.

## Checks after scoring

A superscript stuck to a zero in the reader. The [footnote on p. 18](https://arxiv.org/pdf/2405.05941#page=18) describes stopping after two real trials because of possible robot damage. The scorer requires the note and verifies that the digit is raised and smaller before removing it. Excluding the whole early checkpoint leaves the primary gain unchanged. It changes the uniform benchmark to 52.215%.

No full-menu simulated winner was tied. The primary gain came from moving near a target (+10 points) and placement (+22.2). The other two choices stayed fixed. If every true success rate is within `e` points of the printed rate and choices stay fixed, a four-task difference moves by at most `2 × e × changed choices / 4`. Thus errors strictly below 8.05 points per cell preserve the primary sign. The negative comparison hinges on one task, can picking (−5.4), with a sufficient tolerance of only 2.7. These are sensitivity thresholds. Sampling error and deployment drift are unknown.

## Newer hardware evidence

* [YUBI-Real2Sim, pp. 5–9](https://arxiv.org/pdf/2610.17521#page=8) used two task-specific policies, 20 real and 80 simulated trials per policy and scene–task pair. The clean simulation picked the physical winner in eight of nine pairs. Central pinhole views also gave eight. Removing 30% of the source frames at random from that setup left six agreements, against seven after contiguous removal ([Table I](https://arxiv.org/pdf/2610.17521#page=9)). One realization per condition cannot establish a general cost of losing data. Task-specific pairs preclude the same fixed-controller comparison.
* [LoopROS, §4.4 and Fig. 7](https://arxiv.org/html/2612.16642v1) reports 50% rising to 90% after five adaptation rounds in a target-switching test with six objects and 20 episodes per round on custom hardware. It uses physical demonstrations. The three separate ten-trial tasks and the 420 simulated episodes answer different questions. No full-line recovery time or independent replication is given.
* [RoboDojo](https://arxiv.org/html/2607.04434v1) explicitly uses different distributions for simulated and physical tasks. Comparing its aggregate ranks as matched decisions would confound a change in tasks with a change in simulator.

These recent preprints provide evidence about adaptation and evaluation. For a production test, fix candidates and job weights before observing a new site. Include the current controller, record intervention and queue time, and score [accepted output per scheduled hour](robotics.md) and all execution costs. A gain in mean trial success need not survive those measures.

## Replay

`just verify-autonomy` checks the [summary](sim-choice-results.json), reader hashes and [tests](test_sim_replay.py). `just verify-autonomy-data .local` reopens the four frozen documents, regenerates all predictions, requires their digest before reading physical scores and [recomputes the comparison](sim_replay.py). See the [15 local searches, scope and source hashes](sim-choice-files.json) and [dependency links](../../frontier/lineage/sim-choice.json).
