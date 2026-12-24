# When a better queue forecast buys the wrong capacity

**The proposed forecast failed its primary test.** At 1.25 times the training work rate and four hours of storage, simulating each training day before averaging predicted daily unfinished work better than simulating averaged inputs. A simple historical constant beat both in all five areas. The constant made the costliest decisions of the three under the specified penalty.

[Protocol](daily-protocol.md) and [digest of all 420 predictions](daily-lock.json) were committed at [c744b45](https://github.com/nowen4350/research_lab/commit/c744b456069628d206bbb67dfb8b6dc988be0f1e) before scoring. [Aggregate scores](daily-results.json) and [input register](daily-files.json) cover an internal historical holdout. The two underlying systems never operated together.

## What was held out

The [Philly job trace](https://github.com/msr-fiddle/philly-traces/tree/29a1b87fa2d9ed80b83c9e3a37f3a88d382b031d) comes from a GPU cluster studied by [Jeon et al., ATC 2019](https://www.usenix.org/conference/atc19/presentation/jeon). We use successful final-attempt GPU-seconds as divisible work available in the submission hour. We kept 52,336 of 67,781 training submissions (1,632,791,263 GPU-seconds) and 19,731 of 30,603 test submissions (836,487,646). The two submission windows cover 98,384 of 117,325 rows. Non-passing jobs account for 15,350 and 10,855 exclusions. The scores give separate counts for the time cutoff, missing fields and invalid timestamps. The realized duration is an ex post proxy. There is no forecast of an individual job's duration.

Take eleven training weeks from August 14, 2017, leave a week for observation and test four weeks beginning November 6. Pair these separately with four weeks each March from [EIA-930](https://www.eia.gov/electricity/gridmonitor/about) in 2023–25 for training and 2026 for testing. The [EIA register](../delivery-frontier/grid-files.json) pins the bulk files. CISO, ERCO, MISO, PJM and SWPP have complete hours. CISO solar had 647 negative training hours out of 2,016 and 307 of 672 test hours, clipped at zero. No other negatives or blanks were counted. Use a fixed clock and separately rescale each area's wind and solar to 55% each of training mean workload. Each area and weekday has 132 training pairs. The 28 held-out days are paired once in order per area.

Each day starts empty. Service uses the [physical queue](power.md) with one deadline at midnight and zero carry. One work unit is the training mean submitted GPU-seconds in an hour. This assumes perfect conversion and a divisible shared queue. It excludes job placement, memory, failed work, competing grid users, conversion losses and siting. It gives no estimate of actual service at a data center.

## Scores under the protocol

Lower is better on all three losses. Signed errors are forecast minus actual. MSE is in squared work units. The last two columns use work units, with pinball loss at 0.90 on the daily peak and excess cost over choosing the best speed with hindsight.

| Rule | Mean forecast | Signed error | Terminal MSE | Peak loss | Mean regret |
| --- | ---: | ---: | ---: | ---: | ---: |
| Run weekday mean inputs | 2.907 | −11.486 | 490.337 | 11.673 | **2.078** |
| Replay weekday pairs | 12.510 | −1.883 | 390.502 | **4.668** | 2.321 |
| Pool pairs across weekdays by area | 12.510 | −1.883 | **352.558** | 4.690 | 2.399 |

The mean test day had 33.81 work units, 40.04 supply units, 14.39 unfinished and a peak backlog of 17.44. Of 140 area-days, 31 cleared. Replay beat averaged inputs on 74, lost on 66 and had to beat both competitors on MSE to succeed. The constant won weeks 1 and 3, averaged inputs won week 2, replay won week 4. The constant also won all three supply week rotations, both supply shifts and a 50% workload increase. Halving workload reversed the ranking, with averaged inputs at 62.75 against 137.60 pooled and 179.75 replayed. Reused job days and only four test weeks preclude treating 140 scores as independent replications.

Cost is unfinished work plus six times the increase in rate above one. The three rules picked rates 1, 1.25, 1.5 and 2 respectively on (112, 20, 8, 0), (136, 0, 4, 0) and (140, 0, 0, 0) days. No predicted ties. The oracle chose (55, 19, 18, 48), breaking one tie toward the lower rate. The rules attained the optimum 55, 57 and 55 times. The independent charge and spill calculation matched all 4,480 main and perturbed physical paths.

## Explanations added after scoring

[Diagnostics](daily-diagnostics.json) keep all trained forecasts fixed. These are exploratory.

- **Timing.** On 84 days supply covered total work. Of those, **53 missed**. At the tested rate, removing the store limit cut mean unfinished work from 14.39 to 13.61. Removing the processing limit alone cut it to 9.07. Removing both left 7.41, exactly the mean positive daily energy deficit. On average the joint reduction of 6.988 exceeded the sum of separate reductions, 6.106. The two changes reinforced each other on 38 area-days, partly substituted for each other on 37 and were additive on 65. We checked all 420 relaxed paths against independent service and spill accounting.
- **Weekdays.** Write b for the constant, d for the weekday deviation and y for actual backlog. Extra squared error is d² − 2d(y−b). The mean deviation is zero. Its mean square adds 29.20. Alignment with the observed residual is negative, adding another 8.74. Week 3 alone adds 177.33 on its own mean scale. Omitting it would reverse the replay versus constant ordering. This is weak evidence for transferring any calendar effect to a new month.
- **Decisions.** Averaged inputs spent 0.386 on extra processing and left 15.809 unfinished at the chosen speeds. Replay spent 0.086 and left 16.353. The extra throughput paid for itself, including when the comparison omits any one week. A common level error across rates cancels when comparing them.
- **Penalty.** The replay rule wins at 3, the averaged rule at 6, replay and the constant tie at 12. The averaged rule wins outright only from 1,646,379/343,750 inclusive to 55,635,027/5,000,000 exclusive (about 4.79 to 11.13). At the upper edge all tie. At 18 and above all three have equal realized cost. This describes a constructed cost schedule. No market price is inferred.

The [sweep](daily_diagnostics.py) uses exact rational intersections of rates within each of 35 cells and three rules. Between changes of choice, each rule's realized cost is affine in the penalty. Compare these lines and their crossings, including the lower-rate tie convention and isolated points. Regret subtracts a common oracle. There are 158 intervals of fixed choices and 14 merged bands including points.

## Mathematical scope

[QueueDecision](../../proofs/ResearchLab/Economics/QueueDecision.lean) and [DailyQueue](../../proofs/Studies/DailyQueue.lean) use the same units. The proofs cover the following steps.

- `training_bound` and `six` use `JobQueue.average_le` for nonnegative inputs, an empty initial store and a shared weighted sample. The excess training cost of the choice made on mean profiles is at most its gap between mean simulated and simulated mean backlog. Over 35 cells the observed average regret on training pairs is 0.098 and the mean bound is 10.151. It says nothing about a shift in population.
- `added_loss` and `switch_iff` isolate the forecast change and the relative error needed to overturn a predicted lead. `reversal` gives a one-slot example with equipment priced at 0.75 per additional unit. Train on loads zero and four with supply four, test on four. Replay wins on squared error at speed one and chooses one. The mean path chooses two, saving 0.25 on test cost.
- `interaction` gives opposite signs with the same two units of energy and work. Supply both energy units at the start. With a rate of one per slot and no storage, release both jobs in the second slot. Raising the rate to two saves nothing alone, storing two saves one, and doing both saves two. Release both jobs in the first slot instead and either change alone can recover the same missed unit.
- `price_order` shows that a higher linear penalty cannot increase the chosen speed. `rate_bound` and `full_day` limit the change in backlog to 24 times the speed change. At a penalty of 24, speed one is optimal even with hindsight. `relaxed` and `totals` prove the daily deficit identity with both caps set to the respective totals. The [scorer](daily_score.py) and diagnostics check the numerical inputs and identities. Lean does not certify extraction or predictive accuracy.

The next test needs a second workload with timestamps, deployment-specific deadlines and contemporaneous supply. Freeze both a loss and a defensible marginal capacity cost before inspecting its outcomes. [Reproduction](README.md#reproduction).
