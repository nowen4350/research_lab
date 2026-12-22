# How much calibration is enough to skip a reply?

**A rare reply can overturn the shortcut.** In the simulated tracker, a short calibration record made skipping look useful. A larger record gave a defensible bound under stationary errors. The same bound failed when interruptions became more frequent.

[Protocol](rare-protocol.md) · [Sealed decisions](https://github.com/nowen4350/research_lab/commit/5702ed5) · [Aggregate results](rare-results.json)

## Decision

A tracker can wait for another reading or use the label it would assign to a blank reply. Each of 32 settings from the [earlier fork](fork.md) has 10–15 contexts that request another measurement. In the new channel an interrupt either reports the branch exactly or explicitly leaves it unresolved, with equal probability. A **failure** means that at least one skipped context had over a 1% chance of a different final action. A failure need not cause a wrong label. Time is measured in simulated ticks. No physical system was tested.

The table uses a 0.1% interrupt rate. Time and rate changes average all settings equally relative to keeping every measurement. Full follow-up saves zero ticks and never violates the agreement requirement. Percentages in the final column are the largest analytical failure probabilities across settings.

| Calibration per context | Rule | Ticks saved per trial | Wrong labels per 10,000, change | Unresolved per 10,000, change | Worst failure |
| ---: | --- | ---: | ---: | ---: | ---: |
| 64 | Skip after zero changes | 0.700 | +2.98 | −5.51 | 57.67% |
| 64 or 512 | Bounded | 0 | 0 | 0 | 0 |
| 640 | Bounded | 0.509 | 0 observed | −2.40 | 0.0449% |
| 2,048 | Bounded | 0.252 | 0 observed | −1.18 | <0.0001% |

At 640 calibration trials per context the total calibration cost was 6,400–9,600 follow-ups per setting. More calibration can *reduce* time saved because the rule requires zero changes. Once it sees a single difference, it stops skipping in that context.

## Why the bound held and broke

If the probability of changing the fallback label is p, the chance of observing no changes in n independent trials is (1 − p)ⁿ. With K contexts, requiring K × 0.99ⁿ ≤ 0.05 limits the chance of incorrectly skipping any context with p > 0.01 to 5% by the union bound. It is simultaneous within a setting. The fallback was chosen before sampling. This argument requires calibration and future observations to follow the same conditional law.

Across all stationary settings and budgets, the bounded rule's worst analytical failure probability was 0.0882%. After increasing interruptions from 0.1% to 5%, the worst reached effectively 100% at 640 and 99.8% even at 2,048. A longer record from the previous regime cannot certify the current one.

## Replay

```sh
python research/micromachines/rare.py | diff - research/micromachines/rare-lock.json
python research/micromachines/rare_score.py | diff - research/micromachines/rare-results.json
python -m pytest -q research/micromachines/test_rare.py
```

For each setting, budget and calibration rate, 2,000 independent panels were simulated via the exact zero-count probability. The same masks apply to both future laws. Future replies are integrated over their full distribution. The analytical failure probability is one minus the product of no-failure probabilities over independent calibration strata with future mismatch above 1%.

In the results, keys give calibration interrupts per thousand, budget, future interrupts per thousand and rule. Summary entries give maximum analytical failure probability, maximum observed frequency, mean ticks saved, wrong-label change and unresolved change. Failure rows follow the settings array and contain analytical probability and observed failure count for empirical skipping. The bounded row is identical when the setting's upper bound is at most 0.01 and zero otherwise. Both shorter budgets disable all bounded skips. Both longer budgets allow them.

## Could an ongoing audit catch the shift?

**The timing mattered as much as the sampling rate.** This secondary calculation uses one skipped context for 10,000 opportunities. A conditional disagreement rate of 0.05% rises to 2.5%. These rates occur in the example where a branch is already certain, only an unresolved interrupt changes the action, and interruptions rise from 0.1% to 5%. The audit measures every fifth, twentieth or hundredth opportunity until an alarm, then measures all remaining opportunities. A missed disagreement is a skipped measurement that would change the action. It need not produce a wrong label.

| Change after opportunity 5,000 | Alarm by 10,000 | Expected measurements | Expected missed disagreements |
| --- | ---: | ---: | ---: |
| Every fifth, no restart | 2.97% | 2,015 | 101.6 |
| Every fifth, restart at 5,000 | 89.71% | 4,167 | 47.8 |
| Every twentieth, restart at 5,000 | 30.23% | 998 | 108.7 |
| Every hundredth, restart at 5,000 | 0.81% | 107 | 126.0 |

With no restart, auditing every fifth opportunity caught an immediate change 99.38% of the time. A long quiet period built evidence against a change that persisted after it happened. Restarting at the midpoint was especially favorable because it coincided with the change. After looking at that comparison we moved the onset to opportunities 2,500 and 7,500. With a midpoint restart and every fifth audit, detection was 89.99% and 2.72% respectively. A fixed schedule cannot assume good alignment.

**False alarms.** At each audit multiply the likelihood ratio by 0.025/0.01 on disagreement and 0.975/0.99 otherwise. If conditional disagreement is at most 1%, the expected multiplier is at most one. Within each of B fixed blocks, start at one and alarm at 20B. Stopping at the threshold or block end gives probability at most 1/(20B) of reaching the threshold under that null. Summing over blocks gives at most 5% for this stream. This covers scheduled audits with a valid conditional null. It does not cover tuning restarts after seeing the stream. Over the nine schedules the largest calculated false alarm chance at exactly 1% was 3.65% (rounded).

[The recursion](watch.py) propagates surviving probability by number of disagreements under independent observations, resets only the surviving paths and charges subsequent measurements on alarm paths. [All results](watch.json) include alarms before the change. Keys give scenario, audit interval and number of blocks. Check with `python research/micromachines/watch.py | diff - research/micromachines/watch.json` and `python -m pytest -q research/micromachines/test_watch.py`. The test enumerates all 256 reply strings in a shorter example. Next compare a mixture over possible change times with scheduled restarts, giving both the same false alarm budget.
