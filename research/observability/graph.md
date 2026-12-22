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

## How to add a model

The [graph module](observation_graph.py) compiles a directed acyclic graph into the [existing planner](../value-of-information/voi.py). In Python, define one Node per variable. Give its ordered parents, a conditional function returning possible integer or string outcomes and positive integer weights, and a source. A hidden node has no cost. An observable one has a nonnegative integer or Fraction cost, including zero. Each can be read once. Encode shared errors as common ancestors. Source text documents an assumption and has no statistical effect by itself.

Call `decide(nodes, target, evidence, budget, utility)`. The utility function maps a target value to a common set of named actions and exact payoffs. For a decision depending on multiple variables, create a joint target with distinct labels. The algorithm normalizes each conditional row, multiplies probabilities along the graph, filters observed values and normalizes surviving mass. It rejects impossible evidence. The planner maximizes expected utility less measurement fees, preferring to stop on a tie.

The [tests](test_observation_graph.py) compare every one-step industrial gain at zero cost against the separate enumeration, check the original shipment scores at budgets 0–2 and exercise noisy readings and invalid inputs. Enumeration stops above 100,000 partial states per layer. Planning can become expensive well below that limit. Use small decision-specific graphs. Estimates for new settings require separately calibrated conditional laws, observation costs and independent validation.
