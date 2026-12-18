# When can a tracker skip a reading?

**Ask what any answer could change.** In a simulated fork, a tracker could skip about two thirds of its follow-up measurements and still make exactly the same branch decisions. A second shortcut cut the mean wait from 1.125 to 0.416 ticks while preserving the rates of wrong and unresolved decisions in each of 32 settings.

The task is to identify which of two paths a point took. The first camera measures horizontal separation. The tracker can stop, wait one tick for another frame or wait two ticks to measure vertical separation. Either view can be blank. There is no steering, hardware or patient data. [Diagram and assumptions](fork-protocol.md) · [Scores](fork-results.json) · [Time bounds](limits.json)

## Original comparison

We [specified the test](fork-protocol.md) and then [sealed 512 plans](fork-lock.json) before scoring the eight reserved geometries. Each geometry had two possible prior probabilities and two chances of a blank side view. We gave all 32 settings equal weight. The tracker knew these values. Nothing was fitted to data.

The fixed policy picks one purchase for the setting before the first reading. The adaptive policy picks after seeing that reading. Both use all available evidence for the final label. Each minimizes expected loss at the reference rates, with 100 points for a wrong branch, 25 for leaving it unresolved and 2 per tick.

| Policy | Wrong | Unresolved | Mean ticks | Mean loss |
| --- | ---: | ---: | ---: | ---: |
| Always leave unresolved | 0% | 100% | 0 | 25.000 |
| First reading alone | 1.367% | 19.564% | 0 | 6.258 |
| Another frame | 1.235% | 7.561% | 1 | 5.125 |
| Side view | 1.340% | 12.839% | 2 | 8.550 |
| Best fixed purchase | 1.131% | 6.836% | 1.125 | 5.090 |
| Adaptive, assumes independent errors | 1.388% | 6.331% | 0.333 | 3.737 |
| Adaptive, reference model | 1.292% | 6.491% | 0.330 | 3.575 |

Rates use all trials as the denominator. These are exact model expectations displayed at reduced precision. The reference adaptive rule bought a frame 21.67% of the time and the side view 5.67%. **It chose the wrong branch more often than the fixed rule.** The shorter wait outweighed that increase at these prices.

Loss fell by 1.516 points against the fixed rule, above the 0.25 target. It fell in eight of eight geometries. With decisions frozen, we varied each follow-up's probability of reusing the first signed error from zero to one in steps of one half. The worst excess loss was −1.415, a saving even when both views had independent errors. This passed the second test, which allowed up to one extra point of loss. The [full table](fork-results.json) includes a planner told the actual rates each time.

## A camera that sees no separation can help

Try a development layout where the branches have horizontal positions −1 and +1 but the same vertical position. Both have equal prior probability. The first reading is zero.

- If the vertical camera has independent error, its output tells us nothing. Another horizontal frame costs 23.41 in expected total loss, versus 25 for leaving the branch unresolved and 29 for the vertical camera.
- If both cameras have exactly the same signed error, the vertical camera measures that error. A reading of +1 means the true horizontal position was −1. A reading of −1 means it was +1. Only a blank, with probability 1/8, leaves the decision open. Expected loss is now `4 + 25/8 = 7.125`.

All individual camera accuracies stayed the same. What changed was how one reading explains the other.

```bash
python3 research/micromachines/fork_scores.py --example 1 0 --first 0 --reuse 0.5 0
python3 research/micromachines/fork_scores.py --example 1 0 --first 0 --reuse 0.5 1
```

## Follow-up after seeing the scores

We changed the objective. How fast can we be if the rates of wrong and unresolved decisions must each stay at or below the fixed rule's rates? These are exploratory calculations on the same layouts. We compared each rule with the original fixed policy under the same error conditions.

| Protection required | Mean ticks | Rate pairs failing an overall limit (of 9) | Individual settings failing either limit, across rate pairs (of 288) |
| --- | ---: | ---: | ---: |
| Original adaptive policy with priced errors | 0.330058 | 9 | 72 |
| Both limits on average at reference rates | 0.377194 | 7 | 79 |
| Both limits on average at all rates | 0.405727 | 0 | 18 |
| Both limits in every setting at all rates | 0.415649 | 0 | 0 |

The last three rows minimize expected time under the named requirements. Equally fast policies could incur different violations outside their requirements. Protecting each setting cost less than 0.010 ticks more than protecting the average across all rates. With only the average protected, one setting's unresolved rate rose by 2.64 percentage points.

**Two shortcuts attain the last row.**

1. Inspect the fixed policy after the first reading. If every possible reply, including a blank, leads to the same decision, make that decision now. This skips 312 of 412 distinct first-reading choices. Weighted by their probabilities, it skips 66.0% of purchases, takes 0.423462 ticks per trial and captures 92.6% of the original loss improvement. Every final label stays the same.
2. After a blank first reading, the two views have identical distributions conditional on branch when the offsets and blank probabilities match. If the policy wanted the slower view, use the faster one with the same response rule. This applies in two settings. The distributions of the final labels stay the same. Mean time falls to 3405/8192 ticks, a 63.1% saving.

The same shortcuts attain the per-setting minimum in all 64 development settings. **A counterexample outside the original grid** has offsets 1 and 3, a 1/6 prior for the positive branch and a 5/8 chance of a blank side view. The shortcuts take 0.9043 ticks. Randomizing between three plans takes 0.7507 while respecting both limits at all reuse rates. We found this example by searching for a failure.

## How to check the minimum

A plan buys at most one additional reading. Its time depends on the first reading alone. Its error and unresolved rates are affine functions of the two reuse probabilities. The same holds for differences from the fixed policy, so checking the four corners of the unit square covers every pair of rates. This argument assumes that missingness is independent and the rates stay constant within each setting. For the aggregate calculation they are shared by the settings.

[The solver](limits.py) mixes deterministic plans. Each column contains one plan's time and its two rates for every required scenario. To avoid listing every plan, it assigns nonnegative prices to the limits. For each possible reply it picks the cheapest label at those prices, then chooses the cheapest purchase for each first reading. This finds the global minimum of the priced problem.

For a vector of rates $e$, limits $b$, time $T$ and nonnegative prices $p$, every feasible plan or mixture satisfies

$$T \ge T + p \cdot (e-b) \ge \min_{\pi}\big[T_\pi + p \cdot (e_\pi-b)\big].$$

The program checks that the proposed mixture meets the limits and that its time equals the lower bound using exact fractions. The per-setting calculation repeats the proof separately for each setting. No assumption about the accuracy of a numerical optimizer is needed.

Run `just verify-motion` with Python 3.12 or newer. [The tests](test_limits.py) also enumerate the two potential follow-ups together for 2,304 plan, setting and error combinations. The next question is how to tell which replies are truly impossible from a finite record. Skipping an observation based on an incomplete catalog can silently remove the answer that matters.
