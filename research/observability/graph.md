# What should we observe next?

A planner can buy one measurement or two. Should it start with the same one? The [industrial balance](../company-evidence/air.md#combining-observations) and [shipment](../../concepts/when-to-ask.md) both change their first choice. These are finite, synthetic examples with assumed probabilities and costs.

## Try it

Run from the repository root. The budget counts additional observations. A prior answer is already paid for.

```sh
python research/observability/observe.py industrial --budget 2
python research/observability/observe.py industrial --evidence '{"emissions":32}'
python research/observability/observe.py industrial --price 1
python research/observability/observe.py shipment --budget 2
python research/observability/observe.py sensors --evidence '{"first":1,"copy":1}'
just verify-observation-graph
```

The last command replays [12 decisions](decisions.json) without downloads. Each result gives the posterior over the target, the best terminal action right now, its expected utility, and the net improvement from each possible first measurement including optimal follow-ups. The branches give the probability of each answer to the chosen question and what to do next. To continue, include the answer in the evidence and reduce the budget by one. Fractions are exact.

## Industrial example

Given exports of 6 and imports of 1, 270 equally weighted states remain. Production ranges from 4 to 10. Ordering 7 minimizes mean absolute error at 4/3. Each measurement costs 1/10 in the same units.

| Starting knowledge | Checks left | First choice | Expected gain over ordering now |
|---|---:|---|---:|
| Trade | 1 | Domestic use | 17/30 |
| Trade | 2 | Grid load | 767/675 |
| Trade and emissions of 32 | 1 | Other electricity demand | 59/60 |

Grid load plus other demand determines production exactly. At load 8 or 9 only output 4 is possible. At 27 or 28 only output 10 is possible. Those four answers occur in 8 of 270 states, saving a second check. This explains the entire edge over starting with domestic use and then checking inventory change, just 2/675 of a loss unit. A small price difference could reverse it. At price 1 with one check, stop and order 7.

For shipments, with one check, call. With two, check tracking first and call only if stale. For the [two sensors](observe.py), an equal prior and 75% accurate readings give a 75% posterior after one positive. A duplicate leaves it at 75%. An independent positive conditional on the same truth raises it to 90%. Under symmetric error costs, a second reading after one positive can at best create a tie or reinforce the current decision. Its information gain has zero expected decision value before fees.

## How accurate must the meter be?

**One wrong reading in 137 erases the advantage of checking grid load first.** This threshold belongs to the synthetic industrial example. It depends on the other measurements being exact.

Keep the two-check budget, the same trade evidence and the fee of 0.1 per observation. With probability `p` the meter displays one unit too high or too low, equally often. Otherwise it is exact. Emissions depend on actual grid load. The planner knows the error rate and can choose a second check after seeing the first answer.

| Probability of a wrong reading | Best first measurement | Gain from meter first minus gain from domestic use first |
|---:|---|---:|
| 0 | Meter | +2/675 |
| 1/137 (about 0.73%) | Meter, domestic use or inventory change | 0 |
| 1% | Domestic use or inventory change | −37/33,750 |

The exact difference in expected utility is `(2/675) × (1 − 137p)` over the tested interval from 0 to 1%. A separate price test with a perfect meter finds a tie at a premium of 2/675 loss units, about 2.96% of the original fee. A premium of 0.003 makes the meter worse. The choice is fragile, but the cost of choosing wrong is small in these scenarios.

**Why three points suffice.** For a fixed plan, including what to do after every possible answer, expected utility is linear in the mixture of accurate and faulty readings. The best plan for a given first check is the maximum of these lines, hence convex. Its values at both ends bound it above by the line joining them. Equality at an interior point forces equality throughout. The [exact checks](test_observation_costs.py) verify this separately for meter, domestic use and inventory. The two other checks stay below or on the constant domestic-use value at both ends, so neither can beat it inside the interval. Stopping gains zero.

### When price and error change together

At a 0.5% error rate, the meter still wins. A 1% surcharge on an accurate meter also leaves it ahead. **Together the two changes reverse the decision**, by just 1/15,000 of a loss unit. A choice that looks sensitive can still have very little money riding on it.

Let `f` be the extra fee in loss units each time the meter is used, including as the second check. The base price remains 0.1. Over `0 ≤ p ≤ 0.01` and `f ≥ 0`, the meter is strictly better as the first check exactly when

```text
137 p + (675/2) f < 1.
```

Equality gives a tie. At `p = 1/200` the break-even premium is `7/7500` loss units, or about 0.93% of the base fee. The comparison includes every other first check and stopping. Domestic use and inventory recover output in all 270 states without the meter. This guarantees a gain of 17/15 even at high premiums. A premium can only reduce the value of other alternatives. Every meter-first plan pays it once.

[Studies.Meter.meter_first_iff](../../proofs/Studies/Meter.lean) proves the cutoff conditional on the planner's endpoint bounds, the interior tie and that fallback. [Menu.exact_line](../../proofs/ResearchLab/Information/Measurement.lean) allows a finite menu of plans whose second choices depend on the first reading. For each fixed plan the chance of paying the premium must be independent of whether the meter would err. The Python checks establish the numerical inputs separately. Lean does not certify the implementation.

Run `just verify-observation-costs` for the exact arithmetic and `just verify-proofs` for Lean. This exploratory check chooses the error law and interval for illustration. The next empirical comparison needs independent estimates of error and price for all three measurements. Using apparent consumption computed from production would give away the answer.

## How to add a model

The [graph module](observation_graph.py) compiles a directed acyclic graph into the [existing planner](../value-of-information/voi.py). In Python, define one Node per variable. Give its ordered parents, a conditional function returning possible integer or string outcomes and positive integer weights, and a source. A hidden node has no cost. An observable one has a nonnegative integer or Fraction cost, including zero. Each can be read once. Encode shared errors as common ancestors. Source text documents an assumption and has no statistical effect by itself.

Call `decide(nodes, target, evidence, budget, utility)`. The utility function maps a target value to a common set of named actions and exact payoffs. For a decision depending on multiple variables, create a joint target with distinct labels. The algorithm normalizes each conditional row, multiplies probabilities along the graph, filters observed values and normalizes surviving mass. It rejects impossible evidence. The planner maximizes expected utility less measurement fees, preferring to stop on a tie.

The [tests](test_observation_graph.py) compare every one-step industrial gain at zero cost against the separate enumeration, check the original shipment scores at budgets 0–2 and exercise noisy readings and invalid inputs. Enumeration stops above 100,000 partial states per layer. Planning can become expensive well below that limit. Use small decision-specific graphs. Estimates for new settings require separately calibrated conditional laws, observation costs and independent validation.
